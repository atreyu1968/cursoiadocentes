import json, hashlib, sqlite3, datetime, re, csv, io, subprocess, sys, os
from pathlib import Path
from xml.sax.saxutils import escape
import evaluacion as ev
import identity
import budget
import product
ROOT=Path(__file__).parent
CODES=[f'P{i:02}' for i in range(1,61)]
LABELS=['Adecuación curricular','Calidad y aplicabilidad','Verificación y uso responsable']
def now(): return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def digest(s):return hashlib.sha256(s.encode() if isinstance(s,str) else s).hexdigest()
def evidence_hash(s):return digest(canon([s['v'],s['data'],[[r[k] for k in ('task','prompt','output','note')] for r in s['p']]]))
def state_clean(s):
    if not isinstance(s,dict) or s.get('final') is not True:raise ValueError('Entrega no finalizada.')
    d=s.get('data');p=d.get('project','').strip().upper() if isinstance(d,dict) and isinstance(d.get('project'),str) else ''
    raw=d.get('project','').strip() if isinstance(d,dict) and isinstance(d.get('project'),str) else ''
    if identity.is_token(raw) and (not isinstance(s.get('lms_name',''),str) or len(s.get('lms_name',''))>200):raise ValueError('Nombre de AulaTIC no válido.')
    if (p not in CODES and not identity.is_token(raw)) or not ev.valid_input(dict(version=s.get('v'),consent=True,privacy=s.get('privacy'),safe=s.get('safe'),data={k:v for k,v in d.items() if k!='project'},prompts=s.get('p'))):raise ValueError('Formato de entrega no válido o evidencias incompletas.')
    # Preserve exact raw evidence for compatibility with the SCORM hash.
    clean={k:s[k] for k in ('v','data','p','privacy','safe','final')}
    if identity.is_token(raw):clean['lms_name']=s.get('lms_name','').strip()
    return clean
def score(g):return sum(a*b for a,b in zip(g['levels'],[10,10,5]))
def grade_clean(g):
    if not isinstance(g,dict) or not isinstance(g.get('levels'),list) or len(g['levels'])!=3 or any(type(a)!=int or not 0<=a<=4 for a in g['levels']) or g.get('status') not in ('validada','subsanar') or not isinstance(g.get('note'),str) or not 1<=len(g['note'].strip())<=6000:raise ValueError('Selecciona los tres niveles y escribe retroalimentación (hasta 6.000 caracteres).')
    return {k:g[k] for k in ('levels','status','note')}
class Store:
    def __init__(self,path):
        self.path=Path(path);self.path.parent.mkdir(parents=True,exist_ok=True)
        self.c=sqlite3.connect(self.path); self.c.row_factory=sqlite3.Row; self.c.execute('PRAGMA foreign_keys=ON')
        self.c.executescript('''CREATE TABLE IF NOT EXISTS roster(project TEXT PRIMARY KEY,name TEXT NOT NULL); CREATE TABLE IF NOT EXISTS versions(id INTEGER PRIMARY KEY,project TEXT,unit INTEGER,revision INTEGER,hash TEXT,state TEXT,created TEXT, UNIQUE(project,unit,revision)); CREATE TABLE IF NOT EXISTS docs(vid INTEGER,idx INTEGER,name TEXT,sha TEXT,raw BLOB,extracted TEXT,PRIMARY KEY(vid,idx),FOREIGN KEY(vid) REFERENCES versions(id)); CREATE TABLE IF NOT EXISTS decisions(vid INTEGER,kind TEXT,seq INTEGER,payload TEXT,created TEXT,PRIMARY KEY(vid,kind,seq),FOREIGN KEY(vid) REFERENCES versions(id)); CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY,created TEXT,action TEXT,vid INTEGER);''')
        identity.install(self)
        budget.install(self)
        self.c.execute('CREATE TABLE IF NOT EXISTS api_usage(id INTEGER PRIMARY KEY, vid INTEGER NOT NULL, model TEXT NOT NULL, input_tokens INTEGER NOT NULL, output_tokens INTEGER NOT NULL, cached_tokens INTEGER NOT NULL, created TEXT NOT NULL, FOREIGN KEY(vid) REFERENCES versions(id))')
        self.c.commit()
    def name(self,p):
        r=self.c.execute("SELECT name FROM roster WHERE project=?",(p,)).fetchone();return r[0] if r else ""
    def audit(self,action,vid):self.c.execute('INSERT INTO audit(created,action,vid) VALUES(?,?,?)',(now(),action,vid))
    def current(self,p,u):return self.c.execute('SELECT * FROM versions WHERE project=? AND unit=? ORDER BY revision DESC LIMIT 1',(p,u)).fetchone()
    def row(self,vid):
        r=self.c.execute('SELECT * FROM versions WHERE id=?',(vid,)).fetchone()
        if r is None:raise ValueError('Entrega inexistente.')
        return r
    def history(self,p,u):return self.c.execute('SELECT * FROM versions WHERE project=? AND unit=? ORDER BY revision DESC',(p,u)).fetchall()
    def decision(self,vid,kind):
        r=self.c.execute('SELECT payload FROM decisions WHERE vid=? AND kind=? ORDER BY seq DESC LIMIT 1',(vid,kind)).fetchone();return json.loads(r[0]) if r else None
    def add_decision(self,vid,kind,payload):
        seq=self.c.execute('SELECT COALESCE(MAX(seq),0)+1 FROM decisions WHERE vid=? AND kind=?',(vid,kind)).fetchone()[0];self.c.execute('INSERT INTO decisions VALUES(?,?,?,?,?)',(vid,kind,seq,canon(payload),now()));self.audit(kind,vid)
    def import_state(self,s):
        s=state_clean(s);p,_=identity.resolve(self,s);u=ev.unit_of(s['v']);h=evidence_hash(s)
        # Never replace current work or create a new revision on identical import.
        with self.c:
            old=self.c.execute('SELECT id FROM versions WHERE project=? AND unit=? AND hash=? ORDER BY revision DESC LIMIT 1',(p,u,h)).fetchone()
            if old:return old[0],False
            prev=self.current(p,u);v=prev['revision']+1 if prev else 1
            vid=self.c.execute('INSERT INTO versions(project,unit,revision,hash,state,created) VALUES(?,?,?,?,?,?)',(p,u,v,h,canon(s),now())).lastrowid;self.audit('import',vid);return vid,True
    def documents(self,vid):return self.c.execute('SELECT idx,name,sha,extracted FROM docs WHERE vid=? ORDER BY idx',(vid,)).fetchall()
    def annex(self,vid,paths):
        row=self.row(vid);self.ensure_current(vid);items=[]
        for path in paths:
            path=Path(path);ext=path.suffix.lower()
            if ext not in ('.pdf','.docx','.xlsx','.zip') or not 0<path.stat().st_size<=2_000_000:raise ValueError('Solo PDF, DOCX, XLSX y ZIP de producto de hasta 2 MB por archivo.')
            raw=path.read_bytes();cmd=[str(Path(sys.executable).parent/'extract_worker.exe'),ext] if getattr(sys,'frozen',False) else [sys.executable,str(ROOT/'extract.py'),ext];p=subprocess.run(cmd,input=raw,capture_output=True,timeout=35,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            if p.returncode:raise ValueError('No se pudo extraer '+path.name+'; revisa el formato o el cifrado.')
            items.append((path.name,digest(raw),raw,p.stdout.decode('utf-8')))
        if not 1<=len(items)<=3:raise ValueError('Selecciona entre uno y tres anexos (conjunto completo).')
        prior=[(r['name'],r['sha']) for r in self.documents(vid)]
        if prior==[(a,b) for a,b,_,_ in items]:return vid,False
        with self.c:
            self.ensure_current(vid);n=self.c.execute('INSERT INTO versions(project,unit,revision,hash,state,created) VALUES(?,?,?,?,?,?)',(row['project'],row['unit'],row['revision']+1,row['hash'],row['state'],now())).lastrowid
            self.c.executemany('INSERT INTO docs VALUES(?,?,?,?,?,?)',[(n,i,*it) for i,it in enumerate(items)]);self.audit('annex',n);return n,True
    def ensure_current(self,vid):
        r=self.row(vid)
        if self.current(r['project'],r['unit'])['id']!=vid:raise ValueError('Solo se puede corregir la versión vigente.')
    def product_pending(self,vid):
        r=self.row(vid);state=json.loads(r['state']);need=product.REQUIRED.get(r['unit'],set()) if state['v'].endswith('-2') else set()
        if not need:return []
        products=[];issues=[]
        for doc in self.documents(vid):
            info=json.loads(doc['extracted'])
            if 'product_files' in info:products.append(info)
        if len(products)>1:return ['Adjunta un único ZIP de producto completo; no se aceptan componentes repartidos entre varios ZIP.']
        found=set(products[0]['product_files']) if products else set()
        if products:issues.extend(products[0].get('product_issues',[]))
        missing=sorted(need-found)
        return (['Faltan archivos obligatorios: '+', '.join(missing)] if missing else [])+issues
    def grade(self,vid,g):
        g=grade_clean(g);self.ensure_current(vid)
        if g['status']=='validada' and self.product_pending(vid):raise ValueError('Producto pendiente de subsanación: '+'; '.join(self.product_pending(vid)))
        with self.c:self.add_decision(vid,'grade',g)
    def record_usage(self,vid,model,usage):
        if not isinstance(usage,dict):return
        inp=usage.get('input_tokens');out=usage.get('output_tokens');details=usage.get('input_tokens_details') or {};cached=details.get('cached_tokens',0) if isinstance(details,dict) else 0
        if any(type(n) is not int or n<0 or n>1000000000 for n in (inp,out,cached)) or cached>inp:return
        with self.c:self.c.execute('INSERT INTO api_usage(vid,model,input_tokens,output_tokens,cached_tokens,created) VALUES(?,?,?,?,?,?)',(vid,model,inp,out,cached,now()))
    def ai(self,vid,key,model):
        self.ensure_current(vid);r=self.row(vid);s=json.loads(r['state']);old=self.decision(vid,'ai')
        if old:return old
        if not key.strip() or not model.strip():raise ValueError('Configura el modelo y la clave.')
        d=[{'name':x['name'],**json.loads(x['extracted'])} for x in self.documents(vid)]
        budget.before_request(self,vid)
        result=ev.evaluate({'version':s['v'],'data':{k:v for k,v in s['data'].items() if k!='project'},'prompts':s['p']},key,model,d,usage_callback=lambda usage:self.record_usage(vid,model,usage))
        if not ev.valid_result(result):raise ValueError('La respuesta de IA no es válida.')
        pending=self.product_pending(vid)
        if pending:result['pending']=(pending+result['pending'])[:20]
        self.ensure_current(vid)
        with self.c:self.add_decision(vid,'ai',result)
        return result
    def feedback(self,vid):
        self.ensure_current(vid);r=self.row(vid);g=self.decision(vid,'grade')
        if not g:raise ValueError('Guarda primero la valoración docente.')
        return dict(format='IAADG-feedback-v1',project=(json.loads(r['state'])['data']['project'] if identity.is_token(json.loads(r['state'])['data']['project']) else r['project']),unit=json.loads(r['state'])['v'],status=g['status'],levels=g['levels'],note=g['note'],hash=r['hash'])
    def export_csv(self,path):
        def safe(x):
            x=str(x or '');return "'"+x if x.startswith(('=','+','-','@','\t','\r','\n')) else x
        with open(path,'w',encoding='utf-8-sig',newline='') as f:
            w=csv.writer(f,delimiter=';');w.writerow(['Proyecto','Reto','Versión','Estado','Curricular /40','Calidad /40','Verificación /20','Nota /100','Retroalimentación','Nombre (privado)'])
            for p in CODES:
                for u in range(1,7):
                    r=self.current(p,u);g=self.decision(r['id'],'grade') if r else None;w.writerow([p,u,r['revision'] if r else '',g['status'] if g else 'Recibida' if r else 'Pendiente',*([g['levels'][0]*10,g['levels'][1]*10,g['levels'][2]*5,score(g),safe(g['note'])] if g else ['','','','','']),safe(self.name(p))])
    def backup(self,path):
        path=Path(path)
        if path.resolve()==self.path.resolve():raise ValueError('Elige otro archivo de copia.')
        dest=sqlite3.connect(path)
        try:self.c.backup(dest)
        finally:dest.close()
    def report(self,p,path):
        from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle
        from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        styles=getSampleStyleSheet();styles['Title'].textColor=colors.HexColor('#0B3D6E');styles['Heading2'].textColor=colors.HexColor('#007F89');styles.add(ParagraphStyle(name='Body9',fontSize=10,leading=14,spaceAfter=5,textColor=colors.HexColor('#24364B')))
        def P(t,style='Body9'):return Paragraph(escape(str(t)).replace('\n','<br/>'),styles[style])
        story=[P('Informe individual de seguimiento','Title'),P('IA aplicada a la docencia · Administración y Gestión · Canarias'),P(p+' · '+(self.name(p)+' · ' if self.name(p) else '')+now()[:10]),P('Uso privado. La calificación oficial corresponde al ponente y se registra en AulaTIC.'),Spacer(1,10)];table=[['Reto','Versión','Estado','Puntos /100']]
        for u in range(1,7):
            r=self.current(p,u);g=self.decision(r['id'],'grade') if r else None;table.append([f'R{u}',str(r['revision']) if r else '—',g['status'] if g else 'Recibida' if r else 'Pendiente',str(score(g)) if g else '—'])
        t=Table(table,colWidths=[65,85,180,110],repeatRows=1);t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#0B3D6E')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.HexColor('#EFF5F8'),colors.white]),('TOPPADDING',(0,0),(-1,-1),8),('BOTTOMPADDING',(0,0),(-1,-1),8)]));story.append(t)
        for u in range(1,7):
            r=self.current(p,u)
            if not r:continue
            g=self.decision(r['id'],'grade');story.extend([Spacer(1,10),P(f'Reto {u} · versión {r["revision"]}','Heading2'),P('Anexos: '+(', '.join(x['name'] for x in self.documents(r['id'])) or 'Ninguno'))])
            if g:story.extend([P(' | '.join(f'{l}: {v*w}/{4*w}' for l,v,w in zip(LABELS,g['levels'],[10,10,5]))),P(g['note'])])
            else:story.append(P('Pendiente de validación docente.'))
        def footer(c,d):c.setStrokeColor(colors.HexColor('#009EAA'));c.line(45,42,550,42);c.setFont('Helvetica',8);c.drawString(45,28,'IA ADG · Uso privado');c.drawRightString(550,28,f'Página {d.page}')
        SimpleDocTemplate(str(path),pagesize=A4,leftMargin=48,rightMargin=48,topMargin=40,bottomMargin=58).build(story,onFirstPage=footer,onLaterPages=footer)
