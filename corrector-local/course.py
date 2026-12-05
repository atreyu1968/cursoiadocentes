"""Local course records. Official dates and grades must come from AulaTIC, not import time."""
import csv,datetime as dt,io,math,unicodedata
from pathlib import Path
import identity
import dashboard

def install(store):
    store.c.executescript("""
    CREATE TABLE IF NOT EXISTS quiz_marks(project TEXT NOT NULL,unit INTEGER NOT NULL,mark REAL NOT NULL,updated TEXT NOT NULL,PRIMARY KEY(project,unit));
    CREATE TABLE IF NOT EXISTS deadlines(unit INTEGER PRIMARY KEY,due TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS submission_dates(vid INTEGER PRIMARY KEY,submitted TEXT NOT NULL,FOREIGN KEY(vid) REFERENCES versions(id));
    CREATE TABLE IF NOT EXISTS recovery_dates(project TEXT NOT NULL,unit INTEGER NOT NULL,due TEXT NOT NULL,PRIMARY KEY(project,unit));
    CREATE TABLE IF NOT EXISTS attendance(project TEXT PRIMARY KEY,checked INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS course_settings(key TEXT PRIMARY KEY,value TEXT NOT NULL);
    """)
def timestamp():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')
def read_csv(path):
    raw=Path(path).read_bytes()
    if not raw or len(raw)>2_000_000:raise ValueError('CSV vacío o superior a 2 MB.')
    try:txt=raw.decode('utf-8-sig')
    except UnicodeDecodeError:txt=raw.decode('cp1252')
    sep=max((';',',','\t'),key=txt.splitlines()[0].count)
    rd=csv.DictReader(io.StringIO(txt),delimiter=sep)
    headers=rd.fieldnames or []
    if not headers or any(not h.strip() for h in headers) or len(set(headers))!=len(headers):raise ValueError('Encabezados vacíos o duplicados.')
    rows=list(rd)
    if any(None in r for r in rows):raise ValueError('Columnas inconsistentes en el CSV.')
    return headers,rows
def project_of(store,value,mode):
    value=value.strip()
    if not value:raise ValueError('Identificación vacía.')
    if mode=='Proyecto':
        p=value.upper()
        if not store.name(p):raise ValueError('Código no asignado en el censo.')
        return p
    if mode=='Nombre':
        matches=[r['project'] for r in store.c.execute('SELECT project,name FROM roster') if identity.name_keys(value)&identity.name_keys(r['name'])]
        if len(matches)!=1:raise ValueError('Nombre sin coincidencia única en el censo.')
        return matches[0]
    raise ValueError('Modo de identificación no válido.')
def grade_number(text,scale):
    if scale not in (10,100):raise ValueError('Selecciona escala 0–10 o 0–100.')
    if text.strip() in ('','-','—'):return None
    try:v=float(text.strip().replace(',','.'))
    except ValueError:raise ValueError('Calificación no numérica.')
    if not math.isfinite(v) or not 0<=v<=scale:raise ValueError('Calificación fuera de escala.')
    return round(v*100/scale,6)
def quiz_plan(store,rows,id_col,mode,columns,scale,second=''):
    if len(columns)!=6 or not any(columns):raise ValueError('Selecciona al menos una columna de cuestionario.')
    used=[c for c in columns if c]
    if id_col in used or second in used or len(set(used))!=len(used):raise ValueError('No puedes repetir columnas.')
    plan=[];seen=set();errors=[]
    for i,r in enumerate(rows,2):
        if not any((v or '').strip() for v in r.values()):continue
        try:
            p=project_of(store,identity_value(r,id_col,second),mode)
            if p in seen:raise ValueError('Participante repetido; usa una fila por matriculado.')
            seen.add(p)
            items=[]
            for u,col in enumerate(columns,1):
                if not col:continue
                val=grade_number(r.get(col) or '',scale)
                if val is not None:items.append((p,u,val))
            plan.extend(items)
        except ValueError as e:errors.append(f'Fila {i}: {e}')
    if errors:raise ValueError('Importación no realizada:\n'+'\n'.join(errors[:12]))
    if not plan:raise ValueError('No se han encontrado calificaciones.')
    return plan
def apply_quizzes(store,plan):
    with store.c:
        store.c.executemany('INSERT INTO quiz_marks VALUES(?,?,?,?) ON CONFLICT(project,unit) DO UPDATE SET mark=excluded.mark,updated=excluded.updated',[(p,u,m,timestamp()) for p,u,m in plan])
    return len(plan)
def iso_date(value):
    value=value.strip()
    if not value:return ''
    try:return dt.date.fromisoformat(value).isoformat()
    except ValueError:raise ValueError('Introduce la fecha en formato AAAA-MM-DD.')
def set_dates(store,values):
    if len(values)!=6:raise ValueError('Se requieren seis fechas de referencia.')
    vals=[iso_date(v) for v in values]
    with store.c:
        for i,v in enumerate(vals,1):
            if v:store.c.execute('INSERT INTO deadlines VALUES(?,?) ON CONFLICT(unit) DO UPDATE SET due=excluded.due',(i,v))
            else:store.c.execute('DELETE FROM deadlines WHERE unit=?',(i,))
def deadlines(store):
    saved=dict(store.c.execute('SELECT unit,due FROM deadlines'))
    return [saved.get(u,'') for u in range(1,7)]
def dates_for(store,p,u,vid):
    due=store.c.execute('SELECT due FROM deadlines WHERE unit=?',(u,)).fetchone()
    recovery=store.c.execute('SELECT due FROM recovery_dates WHERE project=? AND unit=?',(p,u)).fetchone()
    date=store.c.execute('SELECT submitted FROM submission_dates WHERE vid=?',(vid,)).fetchone() if vid else None
    return (due[0] if due else '',recovery[0] if recovery else '',date[0] if date else '')
def save_dates(store,p,u,vid,recovery,submitted):
    recovery,submitted=iso_date(recovery),iso_date(submitted)
    if not store.name(p):raise ValueError('Selecciona un participante censado.')
    if submitted and not vid:raise ValueError('No existe una entrega que pueda fecharse.')
    if vid:store.ensure_current(vid)
    with store.c:
        if recovery:store.c.execute('INSERT INTO recovery_dates VALUES(?,?,?) ON CONFLICT(project,unit) DO UPDATE SET due=excluded.due',(p,u,recovery))
        else:store.c.execute('DELETE FROM recovery_dates WHERE project=? AND unit=?',(p,u))
        if vid:
            if submitted:store.c.execute('INSERT INTO submission_dates VALUES(?,?) ON CONFLICT(vid) DO UPDATE SET submitted=excluded.submitted',(vid,submitted))
            else:store.c.execute('DELETE FROM submission_dates WHERE vid=?',(vid,))
def timing(cell,due,recovery,submitted,today):
    # A recovery deadline is explicitly supplied by the instructor for the current follow-up.
    effective=recovery or due
    if not effective:return 'Sin plazo'
    if cell['vid'] and not submitted:return 'Fecha no verificada'
    if cell['vid']:return 'En plazo' if submitted<=effective else 'Fuera de plazo'
    return 'Vencido' if today>effective else 'Pendiente'
def rule(store):
    r=store.c.execute("SELECT value FROM course_settings WHERE key='quiz_threshold'").fetchone()
    return float(r[0]) if r else None
def save_rule(store,value):
    raw=value.strip()
    threshold=grade_number(raw,100) if raw else None
    if raw and threshold is None:raise ValueError('Introduce un umbral numérico o deja el campo vacío.')
    with store.c:
        if threshold is None:store.c.execute("DELETE FROM course_settings WHERE key='quiz_threshold'")
        else:store.c.execute("INSERT INTO course_settings VALUES('quiz_threshold',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",(str(threshold),))
def set_attendance(store,p,checked):
    if not store.name(p):raise ValueError('Participante no censado.')
    with store.c:store.c.execute('INSERT INTO attendance VALUES(?,?) ON CONFLICT(project) DO UPDATE SET checked=excluded.checked',(p,int(checked)))
def records(store,today=None):
    today=today or dt.date.today().isoformat()
    marks={(r['project'],r['unit']):r['mark'] for r in store.c.execute('SELECT * FROM quiz_marks')}
    attendance=dict(store.c.execute('SELECT project,checked FROM attendance'))
    limit=rule(store)
    out=[]
    for row in dashboard.snapshot(store):
        if not row['name'] and not any(c['vid'] for c in row['cells']):continue
        p=row['project'];cells=[]
        for c in row['cells']:
            due,recovery,submitted=dates_for(store,p,c['unit'],c['vid'])
            cells.append(dict(c,quiz=marks.get((p,c['unit'])),due=due,recovery=recovery,submitted=submitted,timing=timing(c,due,recovery,submitted,today)))
        ready=bool(row['name']) and limit is not None and bool(attendance.get(p)) and all(c['status']=='Validada' and c['quiz'] is not None and c['quiz']>=limit for c in cells)
        out.append(dict(project=p,name=row['name'],cells=cells,attendance=bool(attendance.get(p)),proposal='Revisar propuesta' if ready else 'Pendiente de comprobaciones'))
    return out
def safe(v):
    v=str(v) if v is not None else ''
    return "'"+v if v.startswith(('=','+','-','@','\t','\r','\n')) else v
def export(store,path):
    dest=Path(path)
    if dest.resolve()==store.path.resolve():raise ValueError('El destino no puede ser la base de datos.')
    rows=records(store)
    fields=('status','grade','quiz','due','recovery','submitted','timing')
    with dest.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';')
        w.writerow(['Proyecto','Nombre privado','Asistencia comprobada','Propuesta orientativa']+[f'R{u} {k}' for u in range(1,7) for k in fields])
        for r in rows:w.writerow([r['project'],safe(r['name']),'Sí' if r['attendance'] else 'No',r['proposal']]+[safe(c[k]) for c in r['cells'] for k in fields])

def identity_value(row,first,second=''):
    return ' '.join((row.get(k) or '').strip() for k in (first,second) if k).strip()
def date_plan(store,rows,id_col,mode,columns,second=''):
    if len(columns)!=6 or not any(columns):raise ValueError('Selecciona al menos una columna de fecha.')
    used=[c for c in columns if c]
    if id_col in used or second in used or len(set(used))!=len(used):raise ValueError('Columnas repetidas.')
    out=[];seen=set();errors=[]
    for i,r in enumerate(rows,2):
        if not any((v or '').strip() for v in r.values()):continue
        try:
            p=project_of(store,identity_value(r,id_col,second),mode)
            if p in seen:raise ValueError('Participante repetido.')
            seen.add(p)
            for u,col in enumerate(columns,1):
                if not col:continue
                value=iso_date(r.get(col) or '')
                if not value:continue
                version=store.current(p,u)
                if not version:raise ValueError(f'R{u} no tiene una entrega importada.')
                out.append((version['id'],value))
        except ValueError as e:errors.append(f'Fila {i}: {e}')
    if errors:raise ValueError('Importación no realizada:\n'+'\n'.join(errors[:12]))
    if not out:raise ValueError('No hay fechas de entrega.')
    return out
def apply_submission_dates(store,plan):
    with store.c:
        store.c.execute('BEGIN IMMEDIATE')
        for vid,value in plan:store.ensure_current(vid)
        store.c.executemany('INSERT INTO submission_dates VALUES(?,?) ON CONFLICT(vid) DO UPDATE SET submitted=excluded.submitted',plan)
    return len(plan)
def transfer_plan(store,rows,id_col,mode,platform_id,unit,scale,second=''):
    if not 1<=unit<=6 or scale not in (10,100):raise ValueError('Unidad o escala no válida.')
    if not platform_id:raise ValueError('Selecciona un identificador de usuario oficial.')
    out=[];seen=set();official=set();errors=[]
    for i,r in enumerate(rows,2):
        if not any((v or '').strip() for v in r.values()):continue
        try:
            p=project_of(store,identity_value(r,id_col,second),mode)
            identifier=(r.get(platform_id) or '').strip()
            if p in seen or identifier in official or not identifier or identifier.startswith(('=','+','-','@','\t','\r','\n')):raise ValueError('Identificador vacío, duplicado o no seguro.')
            seen.add(p);official.add(identifier)
            current=store.current(p,unit);g=store.decision(current['id'],'grade') if current else None
            if g and g['status']=='validada':out.append((identifier,dashboard.score(g)*scale/100))
        except ValueError as e:errors.append(f'Fila {i}: {e}')
    if errors:raise ValueError('Exportación no realizada:\n'+'\n'.join(errors[:12]))
    if not out:raise ValueError('No hay calificaciones docentes validadas para esta unidad.')
    return out
def write_transfer(store,path,platform_header,grade_header,plan):
    if not grade_header.strip() or grade_header==platform_header:raise ValueError('Selecciona un encabezado de calificación diferente.')
    if any(v.startswith(('=','+','-','@','\t','\r','\n')) for v in (platform_header,grade_header)):raise ValueError('Encabezado no seguro.')
    dest=Path(path)
    if dest.resolve()==store.path.resolve():raise ValueError('El destino no puede ser la base de datos.')
    with dest.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';');w.writerow([platform_header,grade_header])
        w.writerows((identifier,f'{grade:g}') for identifier,grade in plan)
