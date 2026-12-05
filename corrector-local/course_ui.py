"""Expedientes, importación de cuestionarios, fechas y reservas de API."""
import tkinter as tk
from pathlib import Path
from tkinter import ttk,filedialog,messagebox
import course,budget
class CourseUI:
    def __init__(self,app):
        self.app=app;self.db=app.db;course.install(self.db)
        self.w=w=tk.Toplevel(app.root);w.title('IA ADG · Expedientes del curso');w.geometry('1120x650');w.minsize(890,480);w.transient(app.root);w.grab_set()
        ttk.Label(w,text='Expedientes · retos y cuestionarios',font=('Segoe UI',16,'bold'),padding=10).pack(anchor='w')
        bar=ttk.Frame(w,padding=6);bar.pack(fill='x')
        for label,fn in [('Importar notas CSV',self.import_marks),('Importar fechas CSV',self.import_dates),('Plazos y umbral',self.settings),('Fecha / subsanación',self.edit_dates)]:
            ttk.Button(bar,text=label,command=lambda f=fn:self.run(f)).pack(side='left',padx=2)
        bar2=ttk.Frame(w,padding=(6,0,6,6));bar2.pack(fill='x')
        for label,fn in [('Asistencia comprobada',self.attendance),('Presupuesto IA',self.budget),('Exportar expediente',self.export),('CSV de calificaciones',self.transfer)]:
            ttk.Button(bar2,text=label,command=lambda f=fn:self.run(f)).pack(side='left',padx=2)
        ttk.Label(w,text='R1–R6: nota docente / cuestionario. «—» = pendiente. La propuesta no acredita la certificación oficial.',wraplength=950,padding=8).pack(anchor='w')
        fr=ttk.Frame(w,padding=8);fr.pack(fill='both',expand=True)
        cols=['p','name',*[f'r{i}' for i in range(1,7)],'att','result']
        self.tree=ttk.Treeview(fr,columns=cols,show='headings',selectmode='browse')
        for col,title,width in zip(cols,['Código','Nombre',*[f'R{i}' for i in range(1,7)],'Asistencia','Propuesta'],[65,180,*([70]*6),85,175]):
            self.tree.heading(col,text=title);self.tree.column(col,width=width,minwidth=45,stretch=col in ('name','result'),anchor='w' if col=='name' else 'center')
        sb=ttk.Scrollbar(fr,command=self.tree.yview);self.tree.configure(yscrollcommand=sb.set);sb.pack(side='right',fill='y');self.tree.pack(fill='both',expand=True)
        self.info=ttk.Label(w,padding=8,wraplength=1000);self.info.pack(fill='x');self.tree.bind('<<TreeviewSelect>>',self.detail)
        self.refresh()
    def run(self,fn):
        try:return fn()
        except Exception as e:messagebox.showerror('Expedientes',str(e)[:1600],parent=self.w)
    def refresh(self):
        old=self.tree.selection();self.data={r['project']:r for r in course.records(self.db)}
        self.tree.delete(*self.tree.get_children())
        def fmt(n):return '—' if n is None else f'{n:g}'
        for p,r in self.data.items():
            vals=[f"{fmt(c['grade'])} / {fmt(c['quiz'])}" for c in r['cells']]
            self.tree.insert('', 'end',iid=p,values=[p,r['name'],*vals,'Sí' if r['attendance'] else 'No',r['proposal']])
        if old and self.tree.exists(old[0]):self.tree.selection_set(old[0])
        self.detail()
    def selected(self):
        sel=self.tree.selection()
        if not sel:raise ValueError('Selecciona un participante.')
        return self.data[sel[0]]
    def detail(self,event=None):
        sel=self.tree.selection()
        if not sel:self.info.configure(text='Selecciona un expediente para ver el estado de cada reto.');return
        r=self.data[sel[0]]
        self.info.configure(text=' | '.join(f"R{c['unit']}: {c['status']} · {c['timing']}" for c in r['cells']))
    def dialog(self,title):
        w=tk.Toplevel(self.w);w.title(title);w.transient(self.w);w.grab_set()
        def close():w.destroy();self.w.grab_set()
        w.protocol('WM_DELETE_WINDOW',close)
        return w,close
    def import_marks(self):
        path=filedialog.askopenfilename(parent=self.w,filetypes=[('CSV','*.csv')])
        if not path:return
        headers,rows=course.read_csv(path);w,close=self.dialog('Asignar columnas de AulaTIC')
        frame=ttk.Frame(w,padding=12);frame.pack(fill='both',expand=True)
        ttk.Label(frame,text='Selecciona una fila por participante y las columnas de nota oficial de los seis cuestionarios. Las celdas vacías no borran notas existentes.',wraplength=650).pack(anchor='w')
        form=ttk.Frame(frame);form.pack(fill='x',pady=8)
        variables=[]
        for i,(label,options,default) in enumerate([('Identificación',['Proyecto','Nombre'],'Nombre'),('Columna de identidad',headers,headers[0]),('Apellidos separados (opcional)',['',*headers],''),('Escala',['10','100'],'100')]+[(f'Cuestionario {u}',['',*headers],f'Q{u}' if f'Q{u}' in headers else '') for u in range(1,7)]):
            ttk.Label(form,text=label).grid(row=i,column=0,sticky='w');v=tk.StringVar(value=default);variables.append(v);ttk.Combobox(form,textvariable=v,values=options,state='readonly',width=55).grid(row=i,column=1,padx=5,pady=2)
        def apply():
            try:
                vals=[v.get() for v in variables];plan=course.quiz_plan(self.db,rows,vals[1],vals[0],vals[4:],int(vals[3]),vals[2])
                preview='\n'.join(f'{p} · Q{u}: {m:g}' for p,u,m in plan[:15])
                if not messagebox.askyesno('Confirmar notas',f'{len(plan)} notas. Las notas no vacías sustituyen las anteriores según este listado oficial.\n\n{preview}\n\n¿Confirmas?',parent=w):return
                course.apply_quizzes(self.db,plan);close();self.refresh()
            except Exception as e:messagebox.showerror('Importación',str(e)[:1800],parent=w)
        ttk.Button(frame,text='Revisar e importar',command=apply).pack(side='left');ttk.Button(frame,text='Cancelar',command=close).pack(side='right')
    def settings(self):
        w,close=self.dialog('Plazos oficiales y criterio orientativo')
        frame=ttk.Frame(w,padding=12);frame.pack()
        ttk.Label(frame,text='Fechas inclusivas AAAA-MM-DD. Vacío = no configurado. No se utilizan las fechas de importación como fechas de entrega.',wraplength=550).pack(anchor='w')
        form=ttk.Frame(frame);form.pack(fill='x');v=[]
        for i,date in enumerate(course.deadlines(self.db)):
            ttk.Label(form,text=f'Plazo reto {i+1}').grid(row=i,column=0,sticky='w');x=tk.StringVar(value=date);v.append(x);ttk.Entry(form,textvariable=x,width=18).grid(row=i,column=1,pady=3)
        limit=course.rule(self.db);x=tk.StringVar(value='' if limit is None else str(limit));ttk.Label(form,text='Mínimo oficial de cuestionario /100').grid(row=6,column=0,sticky='w');ttk.Entry(form,textvariable=x,width=18).grid(row=6,column=1)
        ttk.Label(frame,text='La propuesta solo indica revisar si todos los retos están validados, los cuestionarios alcanzan el mínimo y la asistencia está comprobada. No sustituye la resolución ni otras condiciones oficiales.',wraplength=550).pack(anchor='w',pady=6)
        def save():
            try:
                vals=[course.iso_date(z.get()) for z in v]
                if x.get().strip():course.grade_number(x.get(),100)
                course.set_dates(self.db,vals);course.save_rule(self.db,x.get());close();self.refresh()
            except Exception as e:messagebox.showerror('Configuración',str(e),parent=w)
        ttk.Button(frame,text='Guardar',command=save).pack(side='left');ttk.Button(frame,text='Cancelar',command=close).pack(side='right')
    def edit_dates(self):
        r=self.selected();w,close=self.dialog('Fecha oficial de entrega y subsanación')
        fr=ttk.Frame(w,padding=12);fr.pack();ttk.Label(fr,text=r['project']+' · '+r['name']).pack(anchor='w')
        unit=tk.StringVar(value='1');ttk.Combobox(fr,textvariable=unit,values=list('123456'),state='readonly',width=8).pack(anchor='w')
        recovery=tk.StringVar();submitted=tk.StringVar()
        for title,v in [('Plazo de subsanación (AAAA-MM-DD)',recovery),('Fecha de entrega de la versión vigente según AulaTIC',submitted)]:
            ttk.Label(fr,text=title).pack(anchor='w');ttk.Entry(fr,textvariable=v).pack(anchor='w',pady=4)
        def load(*_):
            c=r['cells'][int(unit.get())-1];recovery.set(c['recovery']);submitted.set(c['submitted'])
        unit.trace_add('write',load);load()
        def save():
            try:
                c=r['cells'][int(unit.get())-1];course.save_dates(self.db,r['project'],c['unit'],c['vid'],recovery.get(),submitted.get());close();self.refresh()
            except Exception as e:messagebox.showerror('Fechas',str(e),parent=w)
        ttk.Button(fr,text='Guardar',command=save).pack(side='left');ttk.Button(fr,text='Cancelar',command=close).pack(side='right')
    def attendance(self):
        r=self.selected()
        answer=messagebox.askyesnocancel('Asistencia oficial',f"{r['name']}\n¿Has comprobado que cumple la asistencia exigida? Sí: comprobada. No: pendiente.",parent=self.w)
        if answer is not None:course.set_attendance(self.db,r['project'],answer);self.refresh()
    def budget(self):
        w,close=self.dialog('Límite local de reservas IA')
        fr=ttk.Frame(w,padding=12);fr.pack()
        cap,res,used=budget.settings(self.db)
        ttk.Label(fr,text=f'Reservas acumuladas: {used/100:.2f} unidades monetarias. Cada consulta nueva reserva un importe fijo; las fallidas conservan la reserva y las propuestas guardadas no consumen otra. No es un límite de facturación del proveedor.',wraplength=550).pack(anchor='w')
        c=tk.StringVar(value='' if cap is None else f'{cap/100:.2f}');r=tk.StringVar(value='' if res is None else f'{res/100:.2f}')
        for label,v in [('Techo total de reservas',c),('Reserva conservadora por consulta',r)]:
            ttk.Label(fr,text=label).pack(anchor='w');ttk.Entry(fr,textvariable=v).pack(anchor='w',pady=5)
        def save():
            try:budget.configure(self.db,c.get(),r.get());close()
            except ValueError as e:messagebox.showerror('Presupuesto',str(e),parent=w)
        def off():
            if messagebox.askyesno('Desactivar','¿Desactivar el límite local? No se borrará el historial de reservas.',parent=w):budget.disable(self.db);close()
        ttk.Button(fr,text='Guardar límite',command=save).pack(side='left');ttk.Button(fr,text='Desactivar límite',command=off).pack(side='left');ttk.Button(fr,text='Cancelar',command=close).pack(side='right')
    def export(self):
        path=filedialog.asksaveasfilename(parent=self.w,initialfile='expedientes_privados.csv',defaultextension='.csv')
        if path:course.export(self.db,path);messagebox.showinfo('Exportación','CSV privado generado. No subir como calificador sin comprobar el formato oficial.',parent=self.w)

    def import_dates(self):
        path=filedialog.askopenfilename(parent=self.w,filetypes=[('CSV','*.csv')])
        if not path:return
        headers,rows=course.read_csv(path);w,close=self.dialog('Importar fechas oficiales')
        fr=ttk.Frame(w,padding=10);fr.pack()
        ttk.Label(fr,text='Una fila por participante. Fechas AAAA-MM-DD de las versiones vigentes; verifica con AulaTIC antes de importar. Los campos vacíos no borran fechas.',wraplength=620).pack(anchor='w')
        form=ttk.Frame(fr);form.pack(pady=5);variables=[]
        for i,(label,options,default) in enumerate([('Identificación',['Proyecto','Nombre'],'Nombre'),('Columna de identidad',headers,headers[0]),('Apellidos separados (opcional)',['',*headers],'')]+[(f'Fecha reto {n}',['',*headers],'') for n in range(1,7)]):
            ttk.Label(form,text=label).grid(row=i,column=0,sticky='w');v=tk.StringVar(value=default);variables.append(v);ttk.Combobox(form,textvariable=v,values=options,width=48,state='readonly').grid(row=i,column=1,pady=2)
        def confirm():
            try:
                vals=[v.get() for v in variables];plan=course.date_plan(self.db,rows,vals[1],vals[0],vals[3:],vals[2])
                if messagebox.askyesno('Confirmar',f'{len(plan)} fechas oficiales de versiones vigentes. ¿Confirmas que coinciden con la entrega de AulaTIC?',parent=w):
                    course.apply_submission_dates(self.db,plan);close();self.refresh()
            except Exception as e:messagebox.showerror('Fechas',str(e)[:1600],parent=w)
        ttk.Button(fr,text='Revisar e importar',command=confirm).pack(side='left');ttk.Button(fr,text='Cancelar',command=close).pack(side='right')
    def transfer(self):
        path=filedialog.askopenfilename(parent=self.w,title='Elige un CSV oficial del calificador de AulaTIC',filetypes=[('CSV','*.csv')])
        if not path:return
        headers,rows=course.read_csv(path);w,close=self.dialog('Preparar CSV de notas docentes')
        fr=ttk.Frame(w,padding=12);fr.pack()
        ttk.Label(fr,text='Se genera un archivo por reto con las dos columnas seleccionadas. Solo valoraciones docentes vigentes y validadas. No se incluyen propuestas IA, subsanaciones ni celdas vacías. Importa después en AulaTIC y revisa el mapeo.',wraplength=650).pack(anchor='w')
        form=ttk.Frame(fr);form.pack(pady=5);variables=[]
        for i,(label,options,default) in enumerate([('Identificación',['Proyecto','Nombre'],'Nombre'),('Columna de identidad',headers,headers[0]),('Apellidos separados (opcional)',['',*headers],''),('ID oficial para exportar',headers,headers[0]),('Columna destino de calificación',headers,''),('Reto',list('123456'),'1'),('Escala',['10','100'],'100')]):
            ttk.Label(form,text=label).grid(row=i,column=0,sticky='w');v=tk.StringVar(value=default);variables.append(v);ttk.Combobox(form,textvariable=v,values=options,width=50,state='readonly').grid(row=i,column=1,pady=2)
        def confirm():
            try:
                mode,idcol,last,official,grade,unit,scale=[v.get() for v in variables]
                if not grade or grade in (official,idcol,last):raise ValueError('Selecciona una columna de destino distinta de la identidad.')
                plan=course.transfer_plan(self.db,rows,idcol,mode,official,int(unit),int(scale),last)
                if not messagebox.askyesno('Confirmar',f'{len(plan)} notas docentes validadas del reto {unit}. Escala 0–{scale}. Comprueba la actividad y el identificador de destino: {grade}.',parent=w):return
                dest=filedialog.asksaveasfilename(parent=w,initialfile=f'R{unit}_notas_validadas.csv',defaultextension='.csv')
                if dest:
                    if Path(dest).resolve()==Path(path).resolve():raise ValueError('No sobrescribas el listado oficial original.')
                    course.write_transfer(self.db,dest,official,grade,plan);close()
                    messagebox.showinfo('Exportación','Archivo privado creado. Comprueba el mapeo y la vista previa de AulaTIC antes de importar.',parent=self.w)
            except Exception as e:messagebox.showerror('Exportación',str(e)[:1600],parent=w)
        ttk.Button(fr,text='Preparar transferencia',command=confirm).pack(side='left');ttk.Button(fr,text='Cancelar',command=close).pack(side='right')
