"""IA ADG — aplicación de escritorio local. No abre puertos de red."""
import tkinter as tk
from tkinter import ttk,filedialog,messagebox,simpledialog
import json, os, threading, queue
from pathlib import Path
from local import Store,CODES,LABELS,score,grade_clean
import bulk
from settings import Credentials,validate
from batch_ui import BatchUI,import_bulk
from dashboard_ui import DashboardUI
from course_ui import CourseUI
HOME=Path(os.environ.get('LOCALAPPDATA',str(Path.home()/'.local/share')))/'IAADG_Local'
FIELD_LABELS=dict(project='Proyecto',cycle='Ciclo formativo',module='Módulo profesional',year='Curso',program='Programación',unit='Unidad de trabajo',source='Fuente curricular',sourceSection='Referencia de la fuente',excerpt='Extracto',tool='Herramienta',mode='Modalidad',context='Contexto',instructions='Instrucciones',before='Respuesta inicial',issue='Error detectado',contrast='Contraste',correction='Corrección',after='Respuesta mejorada',why='Justificación',extract='Extracto de programación',curriculum='Currículo / RA y CE',promptUsed='Prompt empleado',changes='Mejoras realizadas',scope='Alcance de la unidad',sequence='Secuencia',matrix='Matriz curricular',verify='Verificación',pending='Pendientes',theory='Recurso teórico',visual='Apoyo visual',adaptation='Adaptación',case='Supuesto práctico',solution='Solución',interactive='Actividad interactiva',test='Prueba funcional',bank='Banco de preguntas',exam='Prueba objetiva',keys='Solucionario',activity='Actividad evaluable',rubric='Rúbrica',feedback='Retroalimentación',need='Necesidad',requirements='Requisitos',prototype='Prototipo',test1='Prueba 1',test2='Prueba 2',index='Índice de evidencias',technical='Revisión técnica',privacyReview='Privacidad y derechos',memo='Memoria',versions='Versiones')
NAVY='#0B355C';TEAL='#007F89';BG='#EFF4F8';INK='#25364A'
class App:
    def __init__(self,root,db=None):
        self.root=root;self.db=db or Store(HOME/'curso.sqlite');self.vid=None;self.p='P01';self.u=1;self.busy=False;self.results=queue.Queue();self.api_key='';self.model='';self.credentials=Credentials(HOME/'api.dpapi');self.root.title('IA ADG | Evaluación local del ponente · v7');root.geometry('1280x820');root.minsize(1000,650);root.configure(bg=BG)
        st=ttk.Style();st.theme_use('clam');st.configure('.',font=('Segoe UI',10));st.configure('TFrame',background=BG);st.configure('TLabel',background=BG,foreground=INK);st.configure('TButton',padding=(9,6));st.configure('Primary.TButton',background=NAVY,foreground='white');st.map('Primary.TButton',background=[('active',TEAL)]);st.configure('Treeview',rowheight=29,background='white',fieldbackground='white',foreground=INK);st.configure('Treeview.Heading',background='#DDE8F0',foreground=NAVY,font=('Segoe UI',10,'bold'));st.configure('TLabelframe',background=BG);st.configure('TLabelframe.Label',background=BG,foreground=NAVY,font=('Segoe UI',10,'bold'))
        head=tk.Frame(root,bg=NAVY,padx=22,pady=14);head.pack(fill='x');tk.Label(head,text='IA ADG   /   PANEL DEL PONENTE',font=('Segoe UI',19,'bold'),bg=NAVY,fg='white').pack(anchor='w');tk.Label(head,text='Formación del profesorado · Canarias · 60 proyectos · 360 retos · almacenamiento local',bg=NAVY,fg='#C2E8ED',font=('Segoe UI',10)).pack(anchor='w')
        bar=ttk.Frame(root,padding=(14,10));bar.pack(fill='x')
        for name,fn in [('Importar entregas JSON',self.import_json),('Exportar CSV',self.export),('Copia SQLite',self.backup),('Informes PDF ZIP',self.reports),('Configurar IA opcional',self.config),('Expedientes',lambda:self.guard(lambda:CourseUI(self)))]:ttk.Button(bar,text=name,command=fn,style='Primary.TButton' if name.startswith('Importar') else 'TButton').pack(side='left',padx=3)
        bar2=ttk.Frame(root,padding=(14,0,14,7));bar2.pack(fill='x')
        for name,fn in [('Importar ZIP / carpeta',lambda:self.guard(lambda:import_bulk(self))),('Censo CSV',self.roster),('Cuadro de mando',lambda:self.guard(lambda:DashboardUI(self))),('Propuestas IA por lotes',lambda:self.guard(lambda:BatchUI(self,'ai'))),('Validar propuestas revisadas',lambda:self.guard(lambda:BatchUI(self,'grade'))),('Exportar feedback ZIP',self.export_feedback)]:ttk.Button(bar2,text=name,command=fn).pack(side='left',padx=3)
        self.metrics=ttk.Label(root,text='',font=('Segoe UI',12,'bold'),padding=(18,5));self.metrics.pack(anchor='w')
        outer=ttk.Panedwindow(root,orient='horizontal');outer.pack(fill='both',expand=True,padx=16,pady=8)
        left=ttk.Frame(outer,padding=7);right=ttk.Frame(outer,padding=10);outer.add(left,weight=1);outer.add(right,weight=2)
        ttk.Label(left,text='Seguimiento por proyecto',font=('Segoe UI',13,'bold')).pack(anchor='w',pady=(0,8));f=ttk.Frame(left);f.pack(fill='x');ttk.Label(f,text='Buscar').pack(side='left');self.find=tk.StringVar();e=ttk.Entry(f,textvariable=self.find,width=10);e.pack(side='left',padx=5);self.find.trace_add('write',lambda *_:self.refresh());self.filter=tk.StringVar(value='Todos');cb=ttk.Combobox(f,textvariable=self.filter,values=['Todos','Recibidos','Subsanar','Validadas'],state='readonly',width=12);cb.pack(side='left');cb.bind('<<ComboboxSelected>>',lambda _:self.refresh())
        treeframe=ttk.Frame(left);treeframe.pack(fill='both',expand=True,pady=8);self.tree=ttk.Treeview(treeframe,columns=['p','u','v','s','n'],show='headings',selectmode='browse');
        for c,h,w in [('p','Proyecto',74),('u','Reto',48),('v','Versión',60),('s','Estado',104),('n','Nota',52)]:self.tree.heading(c,text=h);self.tree.column(c,width=w,anchor='center',stretch=c=='s')
        sy=ttk.Scrollbar(treeframe,command=self.tree.yview);self.tree.configure(yscrollcommand=sy.set);sy.pack(side='right',fill='y');self.tree.pack(fill='both',expand=True);self.tree.bind('<<TreeviewSelect>>',self.select)
        self.title=ttk.Label(right,text='Selecciona una entrega',font=('Segoe UI',16,'bold'));self.title.pack(anchor='w');toolbar=ttk.Frame(right);toolbar.pack(fill='x',pady=6);ttk.Label(toolbar,text='Historial:').pack(side='left');self.hist=ttk.Combobox(toolbar,state='readonly',width=20);self.hist.pack(side='left',padx=5);self.hist.bind('<<ComboboxSelected>>',self.choose_history);ttk.Button(toolbar,text='Informe PDF del proyecto',command=self.report).pack(side='right')
        nb=ttk.Notebook(right);nb.pack(fill='both',expand=True);evi=ttk.Frame(nb,padding=8);ann=ttk.Frame(nb,padding=8);rub=ttk.Frame(nb,padding=8);nb.add(evi,text='Evidencias');nb.add(ann,text='Anexos originales');nb.add(rub,text='Rúbrica y retroalimentación')
        self.evtext=self.text(evi);docbar=ttk.Frame(ann);docbar.pack(fill='x');ttk.Button(docbar,text='Adjuntar PDF / Word / Excel / ZIP',command=self.attach).pack(side='left');ttk.Button(docbar,text='Guardar original',command=self.original).pack(side='left',padx=4);self.doclist=tk.Listbox(ann,height=5,font=('Segoe UI',10));self.doclist.pack(fill='x',pady=6);self.doclist.bind('<<ListboxSelect>>',self.show_doc);self.doctext=self.text(ann)
        self.levels=[];grid=ttk.Frame(rub);grid.pack(fill='x');
        for i,l in enumerate(LABELS):
            ttk.Label(grid,text=l+f' ({[40,40,20][i]} puntos)').grid(row=i,column=0,sticky='w',pady=3);v=tk.StringVar(value='');self.levels.append(v);ttk.Combobox(grid,textvariable=v,values=['0','1','2','3','4'],state='readonly',width=6).grid(row=i,column=1,padx=10);v.trace_add('write',lambda *_:self.total_update())
        self.total=ttk.Label(rub,text='Puntuación: —',font=('Segoe UI',12,'bold'));self.total.pack(anchor='w',pady=6);ttk.Label(rub,text='Retroalimentación docente (0 sin evidencia · 4 excelente)').pack(anchor='w');self.note=tk.Text(rub,height=5,wrap='word',font=('Segoe UI',10),relief='solid',bd=1);self.note.pack(fill='x',pady=5);actions=ttk.Frame(rub);actions.pack(fill='x');
        for label,fn in [('Validar',lambda:self.save_grade('validada')),('Solicitar subsanación',lambda:self.save_grade('subsanar')),('Exportar feedback JSON',self.feedback),('Proponer con IA',self.ai)]:ttk.Button(actions,text=label,command=fn).pack(side='left',padx=2)
        ttk.Label(rub,text='Propuesta IA · orientativa, no es la nota oficial').pack(anchor='w',pady=(10,3));self.aitext=self.text(rub)
        self.status=ttk.Label(root,text='Modo local · IA desactivada · '+str(self.db.path),padding=(14,8));self.status.pack(fill='x');self.refresh();root.after(200,self.poll);self.restore_credentials()
    def text(self,parent):
        frame=ttk.Frame(parent);frame.pack(fill='both',expand=True);t=tk.Text(frame,wrap='word',font=('Segoe UI',10),bg='white',fg=INK,relief='flat',padx=10,pady=8);s=ttk.Scrollbar(frame,command=t.yview);s.pack(side='right',fill='y');t.configure(yscrollcommand=s.set);t.pack(fill='both',expand=True);t.configure(state='disabled');return t
    def fill(self,t,s):t.configure(state='normal');t.delete('1.0','end');t.insert('1.0',s);t.configure(state='disabled')
    def guard(self,fn):
        try:
            if self.busy:raise ValueError('Hay una revisión en curso.')
            return fn()
        except Exception as e:messagebox.showerror('IA ADG',str(e)[:600])
    def refresh(self):
        selected=self.tree.selection();self.tree.delete(*self.tree.get_children());counts=[0,0,0];query=self.find.get().upper().strip();filter=self.filter.get()
        for p in CODES:
            for u in range(1,7):
                r=self.db.current(p,u);g=self.db.decision(r['id'],'grade') if r else None;status=g['status'].capitalize() if g else 'Recibida' if r else 'Pendiente';counts[0]+=bool(r);counts[1]+=bool(g and g['status']=='validada');counts[2]+=bool(g and g['status']=='subsanar')
                if query not in (p+' '+self.db.name(p).upper()) or filter=='Recibidos' and not r or filter=='Subsanar' and status!='Subsanar' or filter=='Validadas' and status!='Validada':continue
                self.tree.insert('', 'end',iid=f'{p}-{u}',values=(p,u,r['revision'] if r else '—',status,score(g) if g else '—'))
        self.metrics.configure(text=f'Recibidas  {counts[0]}/360       Validadas  {counts[1]}       Subsanaciones  {counts[2]}       Pendientes de entrega  {360-counts[0]}')
        if selected and self.tree.exists(selected[0]):self.tree.selection_set(selected[0])
    def select(self,event=None):
        s=self.tree.selection();
        if not s:return
        self.p,u=s[0].split('-');self.u=int(u);self.history=self.db.history(self.p,self.u);self.hist['values']=[f'Versión {r["revision"]}' for r in self.history];self.hist.set('');self.vid=None
        if self.history:self.hist.current(0);self.vid=self.history[0]['id']
        self.detail()
    def choose_history(self,event=None):
        i=self.hist.current();self.vid=self.history[i]['id'] if i>=0 else None;self.detail()
    def detail(self):
        r=self.db.row(self.vid) if self.vid else None;self.title.configure(text=f'{self.p}'+(' · '+self.db.name(self.p) if self.db.name(self.p) else '')+f' · Reto {self.u}'+(f' · Versión {r["revision"]}' if r else ' · Sin entrega'));self.doclist.delete(0,'end');self.fill(self.doctext,'Selecciona un documento para consultar el extracto.');self.note.delete('1.0','end');g=self.db.decision(self.vid,'grade') if r else None;a=self.db.decision(self.vid,'ai') if r else None
        for i,v in enumerate(self.levels):v.set(str(g['levels'][i]) if g else '')
        if g:self.note.insert('1.0',g['note'])
        self.fill(self.aitext,json.dumps(a,ensure_ascii=False,indent=2) if a else 'Sin propuesta de IA guardada.')
        if not r:self.fill(self.evtext,'Todavía no se ha importado la entrega.');return
        s=json.loads(r['state']);text='\n\n'.join(f'{FIELD_LABELS.get(k,k)}\n{v}' for k,v in s['data'].items());text+='\n\n'+ '\n\n'.join(f'PROMPT {i+1}\n'+ '\n'.join(f'{k}: {v}' for k,v in p.items()) for i,p in enumerate(s['p']));self.fill(self.evtext,text);self.docs=self.db.documents(self.vid)
        for d in self.docs:self.doclist.insert('end',d['name'])
    def require(self):
        if not self.vid:raise ValueError('Selecciona primero una entrega recibida.')
        return self.vid
    def import_json(self):
        files=filedialog.askopenfilenames(filetypes=[('Evidencias JSON','*.json')]);
        if not files:return
        def run():
            ok=dupe=bad=0;errors=[]
            for name in files:
                try:
                    if Path(name).stat().st_size>100_000_000:raise ValueError('Archivo demasiado grande')
                    o=json.loads(Path(name).read_text(encoding='utf-8-sig'))
                    if isinstance(o,dict) and o.get('format') in ('IAADG-panel-v1','IAADG-panel-v2'):
                        if not messagebox.askyesno('Copia anterior','¿Importar esta copia del panel anterior como fuente docente de confianza?'):continue
                        records=[(h['state'],h.get('grade')) for item in o['items'] for h in [*item.get('history',[]),item]]
                    else:records=[(s,None) for s in (o if isinstance(o,list) else [o])]
                    for s,g in records:
                        try:
                            vid,new=self.db.import_state(s);ok+=new;dupe+=not new
                            if g and new:
                                g=dict(g,status=g.get('status') or 'validada');self.db.grade(vid,g)
                        except Exception as e:bad+=1;errors.append(Path(name).name+': '+str(e))
                except Exception as e:bad+=1;errors.append(Path(name).name+': '+str(e))
            self.refresh();self.select();messagebox.showinfo('Importación',f'Nuevas: {ok} · Duplicadas: {dupe} · Incidencias: {bad}\n'+ '\n'.join(errors[:8]))
        self.guard(run)
    def attach(self):
        def run():
            vid=self.require();paths=filedialog.askopenfilenames(filetypes=[('PDF, Word, Excel y ZIP','*.pdf *.docx *.xlsx *.zip')]);
            if not paths:return
            if not messagebox.askyesno('Nueva versión','Selecciona el conjunto completo de anexos. Se conservará la versión anterior; esta requerirá nueva validación. ¿Continuar?'):return
            self.db.annex(vid,paths);self.refresh();self.select()
        self.guard(run)
    def show_doc(self,event=None):
        s=self.doclist.curselection();
        if s:
            d=self.docs[s[0]];x=json.loads(d['extracted']);self.fill(self.doctext,'ADVERTENCIAS\n'+'\n'.join(x['warnings'])+'\n\nTEXTO EXTRAÍDO\n'+x['text'])
    def original(self):
        def run():
            self.require();i=self.doclist.curselection();
            if not i:raise ValueError('Selecciona un anexo.')
            d=self.docs[i[0]];path=filedialog.asksaveasfilename(initialfile=d['name']);
            if path:Path(path).write_bytes(self.db.c.execute('SELECT raw FROM docs WHERE vid=? AND idx=?',(self.vid,d['idx'])).fetchone()[0])
        self.guard(run)
    def total_update(self):
        v=[x.get() for x in self.levels];self.total.configure(text='Puntuación: '+(str(sum(int(a)*b for a,b in zip(v,[10,10,5])))+'/100' if all(x in '01234' and x for x in v) else '—'))
    def save_grade(self,status):
        def run():
            vid=self.require();g=dict(levels=[int(x.get()) for x in self.levels],status=status,note=self.note.get('1.0','end').strip());self.db.grade(vid,g);self.refresh();self.detail();self.status.configure(text='Valoración docente guardada en la base de datos local.')
        self.guard(run)
    def feedback(self):
        def run():
            f=self.db.feedback(self.require());path=filedialog.asksaveasfilename(initialfile=f'{self.p}_R{self.u}_retroalimentacion.json',defaultextension='.json');
            if path:Path(path).write_text(json.dumps(f,ensure_ascii=False,indent=2),encoding='utf-8')
        self.guard(run)
    def export(self):
        path=filedialog.asksaveasfilename(initialfile='seguimiento_360_entregas.csv',defaultextension='.csv');
        if path:self.guard(lambda:self.db.export_csv(path))
    def backup(self):
        path=filedialog.asksaveasfilename(initialfile='IAADG_copia.sqlite',defaultextension='.sqlite');
        if path:self.guard(lambda:self.db.backup(path))
    def report(self):
        path=filedialog.asksaveasfilename(initialfile=f'Informe_{self.p}.pdf',defaultextension='.pdf');
        if path:self.guard(lambda:self.db.report(self.p,path))
    def roster(self):
        def run():
            path=filedialog.askopenfilename(filetypes=[('CSV','*.csv')])
            if not path:return
            mode,rows=bulk.read_roster_csv(path)
            if mode=='explicit':
                if not messagebox.askyesno('Censo privado','¿Importar o actualizar nombres por código? Revisa que ningún código corresponda a otra persona. Los datos quedan en el ordenador.'):return
                n=bulk.roster(self.db,rows);self.refresh();self.select();messagebox.showinfo('Censo',f'{n} nombres importados o actualizados.')
                return
            plan=bulk.plan_roster(self.db,rows)
            w=tk.Toplevel(self.root);w.title('Asignación automática de proyectos');w.geometry('770x560');w.transient(self.root);w.grab_set()
            n=sum(new for _,_,new in plan)
            ttk.Label(w,text=f'{n} códigos nuevos · {len(plan)-n} conservados. Revisa los nombres y los posibles cambios de identidad. No se eliminan participantes ausentes ni se reasignan códigos con entregas.',wraplength=730,padding=10).pack(fill='x')
            t=self.text(w);self.fill(t,'\n'.join(f'{p} · {name} · {"Nuevo" if new else "Conservado"}' for p,name,new in plan))
            def confirm():
                count=bulk.apply_roster_plan(self.db,rows,plan);w.destroy();self.refresh();self.select()
                messagebox.showinfo('Censo',f'{count} nuevos códigos asignados; {len(plan)-count} conservados.')
                if messagebox.askyesno('Listado privado','¿Guardar el listado completo de códigos y nombres para comunicar cada código individualmente?'):
                    dest=filedialog.asksaveasfilename(defaultextension='.csv',initialfile='censo_privado_codigos.csv',filetypes=[('CSV','*.csv')])
                    if dest:bulk.export_roster(self.db,dest)
            ttk.Button(w,text='Confirmar asignación',command=lambda:self.guard(confirm)).pack(pady=5)
            ttk.Button(w,text='Cancelar',command=w.destroy).pack(pady=5)
        self.guard(run)
    def export_feedback(self):
        def run():
            path=filedialog.asksaveasfilename(defaultextension='.zip',initialfile='retroalimentacion_privada.zip');
            if path:messagebox.showinfo('Exportación',f'{bulk.export_feedback(self.db,path)} archivos de retroalimentación. Distribuir individualmente en AulaTIC, nunca publicar el ZIP completo.')
        self.guard(run)
    def reports(self):
        def run():
            mode=messagebox.askyesnocancel('Informes privados','¿Generar solo informes de proyectos con entregas?\nSí: proyectos recibidos. No: las 60 posiciones.')
            if mode is None:return
            path=filedialog.asksaveasfilename(defaultextension='.zip',initialfile='informes_individuales_privados.zip',filetypes=[('ZIP','*.zip')])
            if path:messagebox.showinfo('Informes',f'{bulk.export_reports(self.db,path,mode)} informes generados. ZIP de uso privado; distribuir cada PDF por separado.')
        self.guard(run)
    def restore_credentials(self):
        try:
            saved=self.credentials.load()
            if saved:
                self.api_key,self.model=saved
                self.status.configure(text='IA externa configurada (Windows). Ninguna consulta sin confirmación.')
        except Exception:
            self.status.configure(text='No se pudo recuperar la configuración de IA. Modo manual disponible.')
    def config(self):
        def run():
            w=tk.Toplevel(self.root);w.title('Configuración de IA opcional');w.transient(self.root);w.grab_set();w.resizable(False,False)
            frame=ttk.Frame(w,padding=18);frame.pack(fill='both',expand=True)
            ttk.Label(frame,text='Proveedor: OpenAI · API Responses',font=('Segoe UI',12,'bold')).pack(anchor='w')
            ttk.Label(frame,text='El programa funciona sin IA. Las consultas externas requieren autorización institucional y confirmación de los textos que se enviarán. Pueden generar costes.',wraplength=460).pack(anchor='w',pady=8)
            ttk.Label(frame,text='Modelo compatible (consulta tu cuenta API)').pack(anchor='w');model=tk.StringVar(value=self.model);ttk.Entry(frame,textvariable=model,width=54).pack(fill='x',pady=4)
            ttk.Label(frame,text='Clave API nueva (dejar vacía para conservar la actual)').pack(anchor='w');key=tk.StringVar();ttk.Entry(frame,textvariable=key,show='•',width=54).pack(fill='x',pady=4)
            remember=tk.BooleanVar(value=self.credentials.path.exists() and os.name=='nt')
            cb=ttk.Checkbutton(frame,text='Recordar cifrada para este usuario de Windows',variable=remember);cb.pack(anchor='w',pady=5)
            if os.name!='nt':cb.state(['disabled'])
            ttk.Label(frame,text='La clave no se incluye en SQLite, informes, exportaciones ni SCORM. No se realizará ninguna consulta al guardar.',wraplength=460).pack(anchor='w',pady=6)
            def save():
                try:
                    k,m=validate(key.get().strip() or self.api_key,model.get().strip())
                    if remember.get():self.credentials.save(k,m)
                    else:self.credentials.clear()
                    self.api_key,self.model=k,m;key.set('');self.status.configure(text='IA externa configurada. No se envía nada sin confirmación.');w.destroy()
                except Exception:messagebox.showerror('Configuración','No se pudo guardar. Comprueba el modelo, la clave y el almacén de Windows.',parent=w)
            def clear():
                if not messagebox.askyesno('Desactivar IA','¿Eliminar la clave de esta sesión y la configuración guardada?',parent=w):return
                try:self.credentials.clear()
                except Exception:messagebox.showerror('Configuración','No se pudo eliminar el archivo protegido.',parent=w);return
                self.api_key='';self.model='';key.set('');self.status.configure(text='Modo local · IA desactivada');w.destroy()
            bar=ttk.Frame(frame);bar.pack(fill='x',pady=(10,0));ttk.Button(bar,text='Guardar configuración',command=save,style='Primary.TButton').pack(side='left');ttk.Button(bar,text='Desactivar y borrar',command=clear).pack(side='left',padx=5);ttk.Button(bar,text='Cancelar',command=w.destroy).pack(side='right')
        self.guard(run)
    def ai(self):
        def run():
            vid=self.require();self.db.ensure_current(vid)
            if not self.api_key:raise ValueError('Configura primero la IA opcional. La revisión manual funciona sin API.')
            if not messagebox.askyesno('Autorizar consulta','¿Has revisado las evidencias y todos los extractos, eliminado datos personales/confidenciales y confirmado la autorización institucional para enviar estos textos a OpenAI? La propuesta no será la nota definitiva.'):return
            self.busy=True;self.status.configure(text='Consulta IA en curso...');key,model,path=self.api_key,self.model,self.db.path
            def worker():
                store=Store(path)
                try:self.results.put((vid,store.ai(vid,key,model),None))
                except Exception as e:self.results.put((vid,None,type(e).__name__))
                finally:store.c.close()
            threading.Thread(target=worker,daemon=True).start()
        self.guard(run)
    def poll(self):
        try:
            vid,result,error=self.results.get_nowait();self.busy=False;self.status.configure(text='Consulta terminada. Los resultados se conservan localmente.')
            if error:messagebox.showerror('IA','No se completó la consulta: '+error)
            elif self.vid==vid:self.detail()
        except queue.Empty:pass
        self.root.after(200,self.poll)
if __name__=='__main__':
    root=tk.Tk();App(root);root.mainloop()
