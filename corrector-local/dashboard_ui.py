"""Interactive 60 × 6 course overview. All grading remains in the existing editor."""
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
import dashboard as d
from batch_ui import BatchUI
COLORS={'Sin entregar':('#F0F2F4','#536171'),'Recibida':('#DFEBFC','#234B82'),'Propuesta IA':('#E9E3F8','#563B85'),'Subsanar':('#FCE6CA','#874000'),'Validada':('#DBF0E2','#165D37')}
SHORT={'Sin entregar':'Sin entregar','Recibida':'Recibida','Propuesta IA':'IA','Subsanar':'Subsanar','Validada':'Validada'}

class DashboardUI:
    def __init__(self,app):
        self.app=app;self.w=w=tk.Toplevel(app.root);w.title('IA ADG · Cuadro de mando del ponente');w.geometry('1120x650');w.minsize(900,480);w.transient(app.root)
        w.grab_set()
        ttk.Label(w,text='Seguimiento de los seis retos individuales',font=('Segoe UI',17,'bold'),padding=10).pack(anchor='w')
        self.summary=ttk.Label(w,padding=(10,4));self.summary.pack(anchor='w')
        filters=ttk.Frame(w,padding=(10,4));filters.pack(fill='x')
        self.query=tk.StringVar();self.unit=tk.StringVar(value='Todos');self.status=tk.StringVar(value=d.ALL);self.assigned=tk.BooleanVar(value=False)
        ttk.Label(filters,text='Buscar').pack(side='left');ttk.Entry(filters,textvariable=self.query,width=22).pack(side='left',padx=5)
        ttk.Label(filters,text='Reto').pack(side='left');ttk.Combobox(filters,textvariable=self.unit,values=['Todos']+[f'R{i}' for i in range(1,7)],state='readonly',width=7).pack(side='left',padx=5)
        ttk.Label(filters,text='Estado').pack(side='left');ttk.Combobox(filters,textvariable=self.status,values=[d.ALL,*d.STATES],state='readonly',width=17).pack(side='left',padx=5)
        ttk.Checkbutton(filters,text='Solo inscritos o con entregas',variable=self.assigned,command=self.render).pack(side='left',padx=5)
        ttk.Button(filters,text='Actualizar',command=self.reload).pack(side='right')
        actions=ttk.Frame(w,padding=(10,4));actions.pack(fill='x')
        for label,fn in [('IA del filtro',lambda:self.batch('ai')),('Validar filtro',lambda:self.batch('grade')),('Exportar matriz CSV',self.export),('Consumo IA',self.usage),('Cerrar',w.destroy)]:
            ttk.Button(actions,text=label,command=fn).pack(side='left',padx=3)
        self.sub=ttk.Label(w,padding=(10,3));self.sub.pack(anchor='w')
        legend=ttk.Frame(w,padding=(10,3));legend.pack(fill='x')
        for state,(bg,fg) in COLORS.items():tk.Label(legend,text=state,bg=bg,fg=fg,padx=6,pady=2).pack(side='left',padx=3)
        shell=ttk.Frame(w,padding=(10,3));shell.pack(fill='both',expand=True)
        self.canvas=tk.Canvas(shell,bg='white',highlightthickness=0);ys=ttk.Scrollbar(shell,orient='vertical',command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=ys.set);ys.pack(side='right',fill='y');self.canvas.pack(fill='both',expand=True)
        self.frame=tk.Frame(self.canvas,bg='white');self.winid=self.canvas.create_window((0,0),window=self.frame,anchor='nw')
        self.frame.bind('<Configure>',lambda e:self.canvas.configure(scrollregion=self.canvas.bbox('all')))
        self.canvas.bind('<Configure>',lambda e:self.canvas.itemconfigure(self.winid,width=e.width))
        w.bind('<MouseWheel>',lambda e:self.canvas.yview_scroll(-int(e.delta/120),'units'))
        w.bind('<Prior>',lambda e:self.canvas.yview_scroll(-1,'pages'));w.bind('<Next>',lambda e:self.canvas.yview_scroll(1,'pages'))
        for v in (self.query,self.unit,self.status):v.trace_add('write',lambda *_:self.render())
        self.reload()
    def filters(self):
        return (int(self.unit.get()[1:]) if self.unit.get()!='Todos' else 0,self.status.get())
    def reload(self):
        self.rows=d.snapshot(self.app.db);self.render()
    def render(self):
        if not hasattr(self,'rows'):return
        for child in self.frame.winfo_children():child.destroy()
        u,s=self.filters();self.shown=d.visible(self.rows,self.query.get(),u,s,self.assigned.get());cells=d.selected_cells(self.shown,u,s)
        c=d.counts(self.rows);self.summary.configure(text=f"60 plazas · 360 retos | {sum(bool(r['name']) for r in self.rows)} censados | {360-c['Sin entregar']} recibidos | {c['Validada']} validados | {c['Subsanar']} subsanaciones")
        self.sub.configure(text=f"{len(self.shown)} participantes visibles · {len(cells)} retos en el filtro. Pulsa una celda para abrir su ficha.")
        for col,label in enumerate(['Proyecto','Participante',*[f'R{i}' for i in range(1,7)]]):
            tk.Label(self.frame,text=label,bg='#0B355C',fg='white',font=('Segoe UI',10,'bold'),pady=7).grid(row=0,column=col,sticky='nsew',padx=1,pady=1)
            self.frame.grid_columnconfigure(col,weight=3 if col==1 else 1,minsize=190 if col==1 else 70 if col==0 else 78)
        for i,r in enumerate(self.shown,1):
            bg='#F7FAFC' if i%2 else 'white'
            tk.Label(self.frame,text=r['project'],bg=bg,pady=5).grid(row=i,column=0,sticky='nsew')
            tk.Label(self.frame,text=r['name'] or '(sin asignar)',bg=bg,anchor='w',wraplength=230,justify='left').grid(row=i,column=1,sticky='nsew',padx=4)
            for cell in r['cells']:
                state=cell['status'];cbg,cfg=COLORS[state];value=cell['grade'] if cell['grade'] is not None else cell['proposal']
                match=(not u or cell['unit']==u) and (s==d.ALL or state==s)
                label=SHORT[state]+(f' · {value}' if value is not None else '')
                tk.Button(self.frame,text=label,bg=cbg if match else '#F4F4F4',fg=cfg if match else '#767676',activebackground=cbg,relief='flat',bd=0,pady=5,font=('Segoe UI',9),command=lambda p=r['project'],n=cell['unit']:self.open(p,n)).grid(row=i,column=cell['unit']+1,sticky='nsew',padx=1,pady=1)
        self.canvas.yview_moveto(0)
    def open(self,p,u):
        self.w.destroy();self.app.find.set('');self.app.filter.set('Todos');self.app.refresh();iid=f'{p}-{u}'
        self.app.tree.selection_set(iid);self.app.tree.see(iid);self.app.select()
    def batch(self,mode):
        u,s=self.filters();ids={c['vid'] for c in d.selected_cells(self.shown,u,s) if c['vid']}
        if not ids:messagebox.showinfo('Lote','No hay entregas en el filtro.',parent=self.w);return
        self.w.destroy();self.app.guard(lambda:BatchUI(self.app,mode,ids))
    def export(self):
        path=filedialog.asksaveasfilename(parent=self.w,initialfile='matriz_privada.csv',defaultextension='.csv')
        if path:
            try:d.export_matrix(self.app.db,path,self.shown)
            except Exception as e:messagebox.showerror('Exportación',str(e),parent=self.w)
            else:messagebox.showinfo('Exportación','CSV privado con los seis retos de los participantes visibles.',parent=self.w)
    def usage(self):
        rows=d.usage_rows(self.app.db);w=tk.Toplevel(self.w);w.title('Consumo de la API');w.geometry('740x460');w.transient(self.w);w.grab_set()
        w.protocol('WM_DELETE_WINDOW',lambda:(w.destroy(),self.w.grab_set()))
        ttk.Label(w,text='Tokens comunicados por la API desde esta actualización',font=('Segoe UI',13,'bold'),padding=10).pack(anchor='w')
        ttk.Label(w,text='No incluye llamadas antiguas, respuestas sin uso informado ni posibles peticiones facturadas sin respuesta. El importe es una estimación con tarifas introducidas por ti.',wraplength=690,padding=10).pack(anchor='w')
        if not rows:ttk.Label(w,text='Todavía no hay consumo registrado.',padding=10).pack(anchor='w')
        else:
            labels=[r['model'] for r in rows];model=tk.StringVar(value=labels[0]);ttk.Combobox(w,textvariable=model,values=labels,state='readonly',width=45).pack(anchor='w',padx=10)
            detail=ttk.Label(w,padding=10);detail.pack(anchor='w')
            rates=[];form=ttk.Frame(w,padding=10);form.pack(anchor='w')
            for i,label in enumerate(('Entrada no cacheada / millón','Salida / millón','Entrada cacheada / millón')):
                ttk.Label(form,text=label).grid(row=i,column=0,sticky='w');v=tk.StringVar();rates.append(v);ttk.Entry(form,textvariable=v,width=15).grid(row=i,column=1,padx=8,pady=3)
            result=ttk.Label(w,padding=10);result.pack(anchor='w')
            def refresh(*_):
                r=next(x for x in rows if x['model']==model.get());detail.configure(text=f"{r['responses']} respuestas · Entrada: {r['input_tokens']:,} · Salida: {r['output_tokens']:,} · Cacheados: {r['cached_tokens']:,}");result.configure(text='')
            def calc():
                r=next(x for x in rows if x['model']==model.get())
                try:n=d.cost(r['input_tokens'],r['output_tokens'],r['cached_tokens'],*[v.get().replace(',','.') for v in rates]);result.configure(text=f'Coste estimado: {n:.4f} (moneda de las tarifas)')
                except ValueError as e:messagebox.showerror('Tarifas',str(e),parent=w)
            model.trace_add('write',refresh);refresh();ttk.Button(w,text='Calcular estimación',command=calc).pack(anchor='w',padx=10)
        ttk.Button(w,text='Cerrar',command=lambda:(w.destroy(),self.w.grab_set())).pack(side='bottom',pady=10)
