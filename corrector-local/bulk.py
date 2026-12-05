"""Local-only bulk import. No file execution, no archive extraction to supplied paths."""
import csv, io, json, zipfile, stat, tempfile
from pathlib import Path, PurePosixPath
from local import CODES, state_clean, evidence_hash, score, grade_clean
import evaluacion as ev
import identity
MAX_TOTAL=250_000_000
MAX_FILES=3000
DOCS={'.pdf','.docx','.xlsx','.zip'}

def roster(store, rows):
    seen=set(); cleaned=[]
    for r in rows:
        p=str(r.get('Proyecto','')).strip().upper(); name=str(r.get('Nombre','')).strip()
        if p not in CODES or p in seen or len(name)>200:raise ValueError('Código duplicado/no válido o nombre demasiado largo: '+p)
        seen.add(p)
        if name:cleaned.append((p,name))
    if not cleaned:raise ValueError('Censo vacío.')
    with store.c:
        store.c.executemany('INSERT INTO roster(project,name) VALUES(?,?) ON CONFLICT(project) DO UPDATE SET name=excluded.name',cleaned)
    return len(cleaned)

def _name_key(value):
    import unicodedata
    return ' '.join(unicodedata.normalize('NFKC',value).casefold().split())

def _header(value):
    import unicodedata
    return ''.join(c for c in unicodedata.normalize('NFKD',_name_key(value)) if not unicodedata.combining(c))

def read_roster_csv(path):
    raw=Path(path).read_bytes()
    if len(raw)>100000:raise ValueError('CSV demasiado grande.')
    try: content=raw.decode('utf-8-sig')
    except UnicodeDecodeError: content=raw.decode('cp1252')
    if not content.strip():raise ValueError('CSV vacío.')
    first=content.splitlines()[0]
    sep=max((';',',','\t'),key=first.count)
    reader=csv.DictReader(io.StringIO(content),delimiter=sep)
    headers={}
    for h in reader.fieldnames or []:
        k=_header(h)
        if k in headers:raise ValueError('Encabezados duplicados en el CSV.')
        headers[k]=h
    rows=list(reader)
    if any(None in r for r in rows):raise ValueError('CSV con columnas inconsistentes.')
    def col(*options):
        return next((headers[k] for k in options if k in headers),None)
    if col('proyecto'):
        if not col('nombre'):raise ValueError('La plantilla por código requiere Proyecto y Nombre.')
        return 'explicit',[{'Proyecto':r.get(col('proyecto')) or '', 'Nombre':r.get(col('nombre')) or ''} for r in rows]
    full=col('nombre y apellidos','nombre completo','nombre(s) y apellido(s)','full name','fullname','participante','apellidos y nombre')
    given=col('nombre','nombres','nombre(s)','first name','firstname')
    family=col('apellidos','apellido','apellido(s)','last name','lastname','surname')
    if not (full or given):raise ValueError('No se encuentra una columna de nombre. Usa Nombre y apellidos, o Nombre y Apellidos en dos columnas.')
    names=[]
    for r in rows:
        if not any((v or '').strip() for v in r.values()):continue
        name=(r.get(full) or '') if full else ' '.join((r.get(k) or '').strip() for k in (given,family) if k)
        name=' '.join(name.split())
        if not name or len(name)>200:raise ValueError('Hay un nombre vacío o demasiado largo.')
        names.append(name)
    return 'auto',names

def plan_roster(store,names):
    if not names:raise ValueError('Censo vacío.')
    names=[' '.join(str(n).split()) for n in names]
    keys=[_name_key(n) for n in names]
    if any(not n or len(n)>200 for n in names) or len(set(keys))!=len(keys):raise ValueError('Nombres vacíos, demasiado largos o duplicados. Resuelve los homónimos mediante la plantilla por código.')
    existing={}
    used=set()
    for r in store.c.execute('SELECT project,name FROM roster'):
        used.add(r['project'])
        k=_name_key(r['name'])
        if k in existing:raise ValueError('Existen homónimos en el censo anterior. Usa la plantilla por código para evitar confusiones.')
        existing[k]=(r['project'],r['name'])
    # An unassigned code with submissions cannot be automatically attributed.
    used.update(r[0] for r in store.c.execute('SELECT DISTINCT project FROM versions'))
    available=iter(p for p in CODES if p not in used)
    plan=[]
    for name,k in sorted(zip(names,keys),key=lambda pair:pair[1]):
        if k in existing:
            p,old=existing[k];plan.append((p,old,False))
        else:
            p=next(available,None)
            if p is None:raise ValueError('No hay códigos libres suficientes (máximo 60). No se ha modificado el censo.')
            plan.append((p,name,True))
    return sorted(plan,key=lambda r:r[0])

def apply_roster_plan(store,names,preview):
    # Recheck the complete mapping under a write transaction; never overwrite existing names.
    with store.c:
        store.c.execute('BEGIN IMMEDIATE')
        if plan_roster(store,names)!=preview:raise ValueError('El censo cambió desde la vista previa. Vuelve a importarlo.')
        store.c.executemany('INSERT INTO roster(project,name) VALUES(?,?)',[(p,n) for p,n,new in preview if new])
    return sum(new for _,_,new in preview)

def export_roster(store,path):
    def safe(v):return "'"+v if v.startswith(('=','+','-','@','\t','\r','\n')) else v
    dest=Path(path)
    if dest.resolve()==store.path.resolve():raise ValueError('El destino no puede ser la base de datos.')
    with dest.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';');w.writerow(['Proyecto','Nombre'])
        w.writerows((r['project'],safe(r['name'])) for r in store.c.execute('SELECT project,name FROM roster ORDER BY project'))

def roster_csv(store,path):
    mode,rows=read_roster_csv(path)
    if mode=='explicit':return roster(store,rows)
    plan=plan_roster(store,rows)
    return apply_roster_plan(store,rows,plan)

def scan(source):
    """Return groups in memory, without trusting Moodle folder names as identity."""
    source=Path(source);entries=[];errors=[];total=0;blocked=set()
    def add(name,read,size):
        nonlocal total
        if len(entries)>=MAX_FILES:raise ValueError('Demasiados archivos.')
        suffix=PurePosixPath(name).suffix.lower()
        if suffix not in DOCS|{'.json'}:return
        total+=size
        if total>MAX_TOTAL:raise ValueError('Límite total de 250 MB superado; divide el lote.')
        if size>2_000_000 or size<=0:errors.append(name+': archivo vacío o superior a 2 MB');blocked.add(str(PurePosixPath(name).parent));return
        entries.append((name,read()))
    if source.is_dir():
        for p in sorted(source.rglob('*')):
            if p.is_symlink() or not p.is_file():continue
            add(p.relative_to(source).as_posix(),p.read_bytes,p.stat().st_size)
    else:
        with zipfile.ZipFile(source) as z:
            if len(z.infolist())>MAX_FILES:raise ValueError('Demasiadas entradas ZIP.')
            seen=set()
            for i in z.infolist():
                n=i.filename.replace('\\','/');p=PurePosixPath(n)
                if i.is_dir():continue
                if p.is_absolute() or '..' in p.parts or ':' in n or n in seen or stat.S_ISLNK(i.external_attr>>16) or i.flag_bits&1:raise ValueError('ZIP con rutas, duplicados, enlaces o cifrado no admitidos.')
                seen.add(n);add(n,lambda i=i:z.read(i),i.file_size)
    dirs={}
    for name,raw in entries:dirs.setdefault(str(PurePosixPath(name).parent),[]).append((name,raw))
    groups=[]
    for folder,files in dirs.items():
        states=[];docs=[]
        for name,raw in files:
            if name.lower().endswith('.json'):
                try:states.append((name,state_clean(json.loads(raw.decode('utf-8-sig')))))
                except Exception as e:errors.append(name+': '+str(e))
            else:docs.append((name,raw))
        if not states:
            if docs:errors.append(folder+': anexos sin JSON finalizado; no asociados.')
            continue
        # Any additional JSON, even invalid, makes automatic attachment ambiguous.
        ambiguous=folder in blocked or sum(n.lower().endswith('.json') for n,_ in files)!=1 or len(docs)>3
        if docs and ambiguous:errors.append(folder+': anexos no asociados (varios JSON, archivo rechazado o más de tres anexos).')
        for name,s in states:groups.append(dict(name=name,state=s,docs=[] if ambiguous else docs))
    return groups,errors

def import_groups(store,groups,identity_plan=None):
    log=[];counts=dict(new=0,duplicate=0,conflict=0,error=0)
    # Never infer chronology when multiple differing submissions target same project/retake.
    hashes={}
    if identity_plan is not None:
        allowed,issues=identity.confirm(store,groups,identity_plan)
        indexes={i for i,_,_,_ in allowed}
        for i,issue in issues:
            counts['conflict']+=1;log.append(groups[i]['name']+': '+issue)
    else:indexes=set(range(len(groups)))
    for i,g in enumerate(groups):
        if i not in indexes:continue
        s=g['state']
        try:p,_=identity.resolve(store,s)
        except ValueError as exc:counts['conflict']+=1;log.append(g['name']+': '+str(exc));continue
        key=(p,ev.unit_of(s['v']));hashes.setdefault(key,[]).append(g)
    for key,gs in hashes.items():
        if len(gs)>1:
            counts['conflict']+=len(gs);log.append(f'{key}: varias entregas en el lote; importa individualmente en orden oficial.');continue
        g=gs[0];s=g['state'];cur=store.current(*key)
        if cur and cur['hash']!=evidence_hash(s):
            counts['conflict']+=1;log.append(g['name']+': ya existe otra versión vigente; revisar cronología e importar individualmente.');continue
        try:
            vid,new=store.import_state(s)
            if cur:vid=cur['id']
            counts['new' if new else 'duplicate']+=1
            if g['docs']:
                if not new:
                    log.append(g['name']+': JSON ya registrado; los anexos no se cambian automáticamente.');continue
                with tempfile.TemporaryDirectory() as td:
                    paths=[]
                    for i,(name,raw) in enumerate(g['docs']):
                        p=Path(td)/str(i)/PurePosixPath(name).name;p.parent.mkdir();p.write_bytes(raw);paths.append(p)
                    store.annex(vid,paths)
            log.append(g['name']+': '+('importado' if new else 'duplicado'))
        except Exception as e:counts['error']+=1;log.append(g['name']+': '+str(e)+' (si se importó el JSON, permanece guardado).')
    return counts,log

def candidates(store,mode):
    out=[]
    for p in CODES:
        for u in range(1,7):
            r=store.current(p,u)
            if not r:continue
            a=store.decision(r['id'],'ai');g=store.decision(r['id'],'grade')
            if not g and ((mode=='ai' and not a) or (mode=='grade' and a and ev.valid_result(a))):out.append(r)
    return out

def proposed_grade(store,vid):
    store.ensure_current(vid)
    if store.decision(vid,'grade'):raise ValueError('Ya existe una valoración docente.')
    a=store.decision(vid,'ai')
    if not ev.valid_result(a):raise ValueError('No existe una propuesta válida.')
    levels=[d['level'] for d in a['dimensions']]
    note=a['summary']+'\n\n'+'\n'.join(f'{i+1}. {d["evidence"]} | Mejora: {d["improvement"]}' for i,d in enumerate(a['dimensions']))
    pending=store.product_pending(vid)+a['pending']
    note+='\nPendientes: '+('; '.join(pending) or 'Ninguno indicado por IA.')
    return grade_clean(dict(levels=levels,status='validada' if sum(x*y for x,y in zip(levels,[10,10,5]))>=70 and not pending else 'subsanar',note=note[:6000]))

def export_feedback(store,path):
    count=0
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
        for p in CODES:
            for u in range(1,7):
                r=store.current(p,u)
                if r and store.decision(r['id'],'grade'):
                    z.writestr(f'{p}/R{u}_v{r["revision"]}_retroalimentacion.json',json.dumps(store.feedback(r['id']),ensure_ascii=False,indent=2));count+=1
    return count

def export_reports(store,path,received_only=True):
    """Private ZIP with individual PDFs and a summary CSV, atomic replacement."""
    import os
    dest=Path(path)
    if dest.resolve()==store.path.resolve():raise ValueError('El destino no puede ser la base de datos.')
    codes=[p for p in CODES if not received_only or any(store.current(p,u) for u in range(1,7))]
    if not codes:raise ValueError('No hay entregas registradas para generar informes.')
    with tempfile.TemporaryDirectory(dir=dest.parent) as td:
        root=Path(td); archive=root/'informes.zip'; summary=root/'seguimiento.csv'
        store.export_csv(summary)
        with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED) as z:
            for p in codes:
                f=root/f'Informe_{p}.pdf';store.report(p,f);z.write(f,f'{p}/{f.name}')
            z.write(summary,'seguimiento_privado.csv')
            z.writestr('LEEME.txt','DOCUMENTACIÓN PRIVADA DEL PONENTE. No publicar. Distribuir exclusivamente el PDF correspondiente a cada participante. El CSV general es de uso interno.\n')
        with zipfile.ZipFile(archive) as z:
            if z.testzip():raise ValueError('Error de integridad del ZIP.')
        os.replace(archive,dest)
    return len(codes)
