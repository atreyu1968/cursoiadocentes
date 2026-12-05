import tkinter as tk
from tkinter import ttk,filedialog,messagebox
import threading,queue,json
from pathlib import Path
import bulk
import identity
from local import Store,score

class BatchUI:
    def __init__(self,app,mode,ids=None):
        self.app=app;self.mode=mode;self.rows={r['id']:r for r in bulk.candidates(app.db,mode) if ids is None or r['id'] in ids};self.checked=set();self.running=False;self.q=queue.Queue();self.stop=threading.Event()
        self.win=w=tk.Toplevel(app.root);w.title('Corrección por lotes · revisión previa' if mode=='ai' else 'Validación de propuestas · revisión individual');w.geometry('1100x700+70+55');w.minsize(1000,620);w.transient(app.root);w.grab_set();w.protocol('WM_DELETE_WINDOW',self.close)
        ttk.Label(w,text='1. Selecciona una entrega · 2. Revisa su contenido · 3. Marca como revisada · 4. Ejecuta el lote',wraplength=900,padding=10,font=('Segoe UI',11,'bold')).pack(fill='x')
        outer=ttk.Panedwindow(w,orient='horizontal');outer.pack(fill='both',expand=True,padx=10,pady=5)
        left=ttk.Frame(outer);right=ttk.Frame(outer);outer.add(left,weight=1);outer.add(right,weight=2)
        self.tree=ttk.Treeview(left,columns=('p','u','v','s'),show='headings',selectmode='browse');
        for c,h,width in [('p','Proyecto',85),('u','Reto',48),('v','Versión',60),('s','Revisada',75)]:self.tree.heading(c,text=h);self.tree.column(c,width=width,minwidth=38,anchor='center')
        sb=ttk.Scrollbar(left,command=self.tree.yview);self.tree.configure(yscrollcommand=sb.set);sb.pack(side='right',fill='y');self.tree.pack(fill='both',expand=True)
        for vid,r in self.rows.items():self.tree.insert('','end',iid=str(vid),values=(r['project'],r['unit'],r['revision'],'No'))
        self.tree.bind('<<TreeviewSelect>>',self.preview)
        self.text=app.text(right);self.message=ttk.Label(w,text=f'{len(self.rows)} candidatas · 0 revisadas',padding=8);self.message.pack(fill='x')
        bar=ttk.Frame(w,padding=8);bar.pack(fill='x');self.markbtn=ttk.Button(bar,text='Marcar / desmarcar revisada',command=self.mark);self.markbtn.pack(side='left');self.runbtn=ttk.Button(bar,text='Solicitar propuestas IA' if mode=='ai' else 'Guardar decisiones revisadas',command=self.run);self.runbtn.pack(side='left',padx=8);self.stopbtn=ttk.Button(bar,text='Detener después de la consulta actual',command=self.stop.set,state='disabled');self.stopbtn.pack(side='right');self.preview()
    def close(self):
        if self.running:messagebox.showinfo('Lote activo','Detén el lote y espera a que concluya la operación en curso.',parent=self.win);return
        self.win.destroy()
    def selected(self):
        s=self.tree.selection();return int(s[0]) if s else None
    def preview(self,event=None):
        vid=self.selected()
        if vid is None:self.app.fill(self.text,'Selecciona una entrega para revisar sus evidencias.');return
        r=self.rows[vid];s=json.loads(r['state']);name=self.app.db.name(r['project']) or 'SIN NOMBRE EN CENSO';text=f"{r['project']} · {name} · Reto {r['unit']} · Versión {r['revision']}\n\n"
        if self.mode=='grade':
            g=self.app.db.decision(vid,'grade') or bulk.proposed_grade(self.app.db,vid);text+=f"PROPUESTA A VALIDAR: {score(g)}/100 · {g['status']}\n{g['note']}\n\n"
        from app import FIELD_LABELS
        text+='EVIDENCIAS\n\n'+'\n\n'.join(FIELD_LABELS.get(k,k)+'\n'+v for k,v in s['data'].items() if k!='project')
        for i,p in enumerate(s['p']):text+=f'\n\nPROMPT {i+1}\n'+'\n'.join(f'{label}: {p[k]}' for k,label in [('task','Tarea'),('prompt','Instrucción'),('output','Resultado'),('note','Comprobación')])
        for d in self.app.db.documents(vid):
            x=json.loads(d['extracted']);text+='\n\nANEXO: '+d['name']+'\nAvisos: '+('; '.join(x['warnings']) or 'Sin avisos')+'\n'+x['text']
        self.app.fill(self.text,text)
    def mark(self):
        vid=self.selected()
        if vid is None or self.running:return
        if vid in self.checked:self.checked.remove(vid)
        else:self.checked.add(vid)
        self.tree.set(str(vid),'s','Sí' if vid in self.checked else 'No');self.message.configure(text=f'{len(self.rows)} candidatas · {len(self.checked)} revisadas')
    def run(self):
        if self.running or not self.checked:return
        ids=sorted(self.checked)
        if self.mode=='ai':
            if not self.app.api_key:messagebox.showerror('IA','Configura la API antes de iniciar el lote.',parent=self.win);return
            if not messagebox.askyesno('Envío externo',f'¿Autorizas {len(ids)} consultas a OpenAI? Confirma que has revisado y depurado TODOS los textos y anexos seleccionados, que su tratamiento está autorizado y que aceptas los posibles costes. No se asignará ninguna nota oficial.',parent=self.win):return
        else:
            if not messagebox.askyesno('Validación docente',f'¿Confirmas las {len(ids)} decisiones que has revisado individualmente? Las propuestas con pendientes o nota inferior a 70 se marcarán para subsanación. Puedes usar el panel principal para modificar cada decisión antes o después.',parent=self.win):return
        self.running=True;self.app.busy=True;self.markbtn.config(state='disabled');self.runbtn.config(state='disabled');self.stopbtn.config(state='normal');self.stop.clear();self.log=[];path=self.app.db.path;key=self.app.api_key;model=self.app.model
        def work():
            store=Store(path)
            try:
                for vid in ids:
                    if self.stop.is_set():break
                    try:
                        if self.mode=='ai':store.ai(vid,key,model)
                        else:store.grade(vid,bulk.proposed_grade(store,vid))
                        self.q.put(('item',vid,'OK'))
                    except Exception as e:self.q.put(('item',vid,'Error: '+type(e).__name__))
            finally:store.c.close();self.q.put(('done',None,None))
        threading.Thread(target=work,daemon=True).start();self.win.after(150,self.poll)
    def poll(self):
        try:
            while True:
                typ,vid,msg=self.q.get_nowait()
                if typ=='done':
                    self.running=False;self.app.busy=False;self.app.refresh();self.app.select();self.message.configure(text='Lote terminado · '+str(len(self.log))+' operaciones procesadas');self.app.fill(self.text,'\n'.join(self.log));self.stopbtn.config(state='disabled');return
                self.log.append(f'{self.rows[vid]["project"]} · R{self.rows[vid]["unit"]}: {msg}');self.tree.set(str(vid),'s',msg);self.message.configure(text=f'Procesadas: {len(self.log)} / {len(self.checked)}')
        except queue.Empty:pass
        self.win.after(150,self.poll)

def import_bulk(app):
    usezip=messagebox.askyesnocancel('Importar lote','¿Importar el ZIP descargado de AulaTIC?\nSí: archivo ZIP. No: carpeta descomprimida.');
    if usezip is None:return
    path=filedialog.askopenfilename(filetypes=[('ZIP','*.zip')]) if usezip else filedialog.askdirectory()
    if not path:return
    groups,errors=bulk.scan(path)
    plan,identity_errors=identity.preview(app.db,groups)
    lines=[]
    for i,p,token,new in plan:
        g=groups[i];s=g['state'];name=app.db.name(p)
        mode='Vinculación AulaTIC nueva' if new else 'AulaTIC vinculada' if token else 'Código manual'
        lines.append(f"{p} · {name or 'SIN ASIGNAR EN CENSO'} · {s['v']} · {mode} · {g['name']} · {len(g['docs'])} anexos")
        if not name:errors.append(f"{g['name']}: {p} sin nombre en el censo; comprueba el participante en AulaTIC.")
    for i,issue in identity_errors:errors.append(groups[i]['name']+': '+issue)
    text='\n'.join(lines+['','INCIDENCIAS:']+errors)
    w=tk.Toplevel(app.root);w.title('Vista previa de importación');w.geometry('900x580');w.transient(app.root);w.grab_set();ttk.Label(w,text=f'{len(plan)} entregas asociables · {len(errors)} avisos. Contrasta el nombre del censo y la ruta original de cada entrega con AulaTIC antes de importar. El código no autentica al participante.',wraplength=840,padding=10).pack(fill='x');t=app.text(w);app.fill(t,text)
    def do():
        counts,log=bulk.import_groups(app.db,groups,plan);w.destroy();app.refresh();app.select();res=tk.Toplevel(app.root);res.title('Resultado de importación');res.geometry('900x560');ttk.Label(res,text=f"Nuevas: {counts['new']} · Duplicadas: {counts['duplicate']} · Conflictos: {counts['conflict']} · Errores: {counts['error']}",padding=12).pack(fill='x');tt=app.text(res);app.fill(tt,'\n'.join(log+errors));
        def save():
            p=filedialog.asksaveasfilename(defaultextension='.txt',initialfile='registro_importacion.txt');
            if p:Path(p).write_text('\n'.join(log+errors),encoding='utf-8')
        ttk.Button(res,text='Guardar registro',command=save).pack(pady=8)
    ttk.Button(w,text='Confirmar importación',command=lambda:app.guard(do),state='normal' if plan else 'disabled').pack(pady=8)
