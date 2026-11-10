"""Espacio de trabajo de telecomunicaciones, versión UI/UX 2."""
import tkinter as tk
from tkinter import ttk,messagebox
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from app.metadata import GROUPS,LABELS,fields,label,LIMA,present
from app.service import Service,user_message
from app.forms import FormEditor
from app.formatting import nested,display_value
from app.presentation import BG,NAVY,ACCENT,INK,MUTED,BORDER,WHITE,SUCCESS,DANGER,COLUMNS,SINGULAR,HELP,human,identity,record_title,filter_field,creation_title

class TabBar(ttk.Frame):
    def __init__(self,parent,names,command):
        super().__init__(parent); self.buttons={}
        for key,text in names: self.buttons[key]=ttk.Button(self,text=text,style='Tab.TButton',command=lambda n=key:command(n))
        self.bind('<Configure>',self.layout)
    def layout(self,event=None):
        width=max(self.winfo_width(),1); x=row=col=0
        for button in self.buttons.values():
            size=button.winfo_reqwidth()+6
            if x and x+size>width: row+=1; col=x=0
            button.grid(row=row,column=col,sticky='w',padx=(0,6),pady=(0,6)); x+=size; col+=1
    def select(self,key):
        for k,b in self.buttons.items(): b.configure(style='Selected.Tab.TButton' if k==key else 'Tab.TButton')

class App(tk.Tk):
    PAGE_SIZE=25
    def __init__(self,service=None):
        super().__init__(); self.service=service or Service(); self.executor=ThreadPoolExecutor(max_workers=1)
        width=min(1340,self.winfo_screenwidth()-100); height=min(860,self.winfo_screenheight()-160)
        x=max(0,(self.winfo_screenwidth()-width)//2); y=max(20,(self.winfo_screenheight()-height-70)//2)
        self.title('Telecom · Operaciones'); self.geometry(f'{width}x{height}+{x}+{y}'); self.minsize(1000,680); self.configure(bg=BG); self.protocol('WM_DELETE_WINDOW',self.close)
        self.pending=None; self.entity=None; self.rows=[]; self.dialog=None; self.editors=[]; self.form_buttons=[]; self.controls=[]; self.page_number=0; self.total=0; self.sort=None; self.descending=False
        self.setup_style()
        sidebar=tk.Frame(self,bg=NAVY,width=214); sidebar.pack(side='left',fill='y'); sidebar.pack_propagate(False)
        brand=tk.Frame(sidebar,bg=NAVY); brand.pack(fill='x',padx=22,pady=(29,24)); tk.Frame(brand,bg='#73a8ff',width=5,height=28).pack(side='left',padx=(0,10)); tk.Label(brand,text='telecom',font=('Segoe UI',23,'bold'),fg=WHITE,bg=NAVY).pack(side='left')
        tk.Label(sidebar,text='ESPACIO DE TRABAJO',font=('Segoe UI',8,'bold'),fg='#8fa4c0',bg=NAVY,anchor='w').pack(fill='x',padx=24,pady=(0,10))
        self.nav_buttons={}
        for text,fn in [('Resumen',self.home)]+[(g,lambda group=g:self.group(group)) for g in GROUPS]+[('Expediente de línea',self.dossier)]:
            b=tk.Button(sidebar,text=text,command=fn,bg=NAVY,fg='#d1ddec',activebackground='#223b5a',activeforeground=WHITE,disabledforeground='#71829b',relief='flat',bd=0,anchor='w',font=('Segoe UI',10),padx=18,pady=13,cursor='hand2'); b.pack(fill='x',padx=9,pady=2); self.nav_buttons[text]=b
        profile=tk.Frame(sidebar,bg='#1b304b'); profile.pack(side='bottom',fill='x',padx=15,pady=20)
        tk.Label(profile,text='Sesión de consulta' if self.service.readonly else 'Sesión de operador',fg=WHITE,bg='#1b304b',font=('Segoe UI',10,'bold'),anchor='w').pack(fill='x',padx=13,pady=(12,3))
        tk.Label(profile,text='Solo lectura' if self.service.readonly else 'Gestión y seguimiento',fg='#a7bad2',bg='#1b304b',font=('Segoe UI',9),anchor='w').pack(fill='x',padx=13,pady=(0,12))
        self.content=ttk.Frame(self,padding=(28,18,28,12)); self.content.pack(fill='both',expand=True)
        top=ttk.Frame(self.content); top.pack(fill='x',pady=(0,19)); self.breadcrumb=tk.StringVar(value='Inicio / Resumen'); ttk.Label(top,textvariable=self.breadcrumb,style='Muted.TLabel').pack(side='left'); ttk.Label(top,text='CONSULTA' if self.service.readonly else 'OPERADOR',style='Mode.TLabel',padding=(12,5)).pack(side='right')
        bottom=ttk.Frame(self.content); bottom.pack(side='bottom',fill='x',pady=(12,0)); self.status=tk.StringVar(value='Comprobando conexiones…'); ttk.Label(bottom,textvariable=self.status,style='Muted.TLabel').pack(side='left'); self.progress=ttk.Progressbar(bottom,mode='indeterminate',length=105); self.progress.pack(side='right')
        self.page=ttk.Frame(self.content); self.page.pack(fill='both',expand=True)
        self.bind('<Control-f>',self.shortcut_search); self.bind('<Control-n>',self.shortcut_new); self.bind('<F5>',self.shortcut_refresh); self.bind('<F2>',lambda e:self.edit(True) if self.entity and not self.dialog else None)
        self.home()
    def setup_style(self):
        s=ttk.Style(self); s.theme_use('clam'); s.configure('.',font=('Segoe UI',10),foreground=INK,background=BG)
        s.configure('TFrame',background=BG); s.configure('White.TFrame',background=WHITE); s.configure('TLabel',background=BG); s.configure('White.TLabel',background=WHITE)
        for name,font,fg,bg in [('Title.TLabel',('Segoe UI',23,'bold'),INK,BG),('Muted.TLabel',('Segoe UI',9),MUTED,BG),('Mode.TLabel',('Segoe UI',8,'bold'),'#31558b','#e6edfa'),('Section.TLabel',('Segoe UI',11,'bold'),INK,WHITE),('Field.TLabel',('Segoe UI',9,'bold'),INK,WHITE),('FormTitle.TLabel',('Segoe UI',18,'bold'),INK,WHITE),('Hint.TLabel',('Segoe UI',9),MUTED,WHITE),('Error.TLabel',('Segoe UI',9),DANGER,WHITE)]: s.configure(name,font=font,foreground=fg,background=bg)
        s.configure('TButton',padding=(13,8),background='#f8faff',bordercolor=BORDER,lightcolor=BORDER,darkcolor=BORDER,borderwidth=1,relief='raised'); s.map('TButton',background=[('active','#e9eff8'),('disabled','#f0f3f7')],foreground=[('disabled','#8b97a7')])
        s.configure('Accent.TButton',background=ACCENT,foreground=WHITE,bordercolor=ACCENT,font=('Segoe UI',10,'bold')); s.map('Accent.TButton',background=[('disabled','#bac8e2'),('active','#194cb5')],foreground=[('disabled',WHITE)])
        s.configure('Danger.TButton',foreground=DANGER); s.configure('Small.TButton',padding=(10,5),font=('Segoe UI',9))
        s.configure('Tab.TButton',padding=(12,9),background=BG,bordercolor=BG,lightcolor=BG,darkcolor=BG,foreground=MUTED,relief='flat'); s.configure('Selected.Tab.TButton',padding=(12,9),background='#e3ecff',foreground=ACCENT,bordercolor='#e3ecff',lightcolor='#e3ecff',darkcolor='#e3ecff',font=('Segoe UI',10,'bold'),relief='flat'); s.map('Selected.Tab.TButton',background=[('active','#d6e4ff')])
        s.configure('TEntry',padding=(9,8),fieldbackground=WHITE,bordercolor=BORDER,lightcolor=WHITE,darkcolor=WHITE); s.map('TEntry',bordercolor=[('invalid',DANGER),('focus',ACCENT)])
        s.configure('TCombobox',padding=(9,7),fieldbackground=WHITE,background=WHITE,arrowsize=12,bordercolor=BORDER); s.map('TCombobox',fieldbackground=[('readonly',WHITE)],bordercolor=[('invalid',DANGER),('focus',ACCENT)],selectbackground=[('readonly',WHITE)],selectforeground=[('readonly',INK)])
        s.configure('Treeview',rowheight=40,background=WHITE,fieldbackground=WHITE,borderwidth=0,font=('Segoe UI',10)); s.configure('Treeview.Heading',font=('Segoe UI',9,'bold'),padding=(10,11),background='#edf2f8',foreground='#526780',relief='flat'); s.map('Treeview',background=[('selected','#e0ebff')],foreground=[('selected',INK)]); s.configure('Compact.Treeview',rowheight=30,font=('Segoe UI',9))
        s.configure('TNotebook',background=WHITE,borderwidth=0); s.configure('TNotebook.Tab',padding=(16,9),background='#edf2f8'); s.map('TNotebook.Tab',background=[('selected',WHITE)],foreground=[('selected',ACCENT)])
    def close(self):
        if self.pending is not None: self.notify('Espera a que termine la operación antes de cerrar.'); return
        if self.dialog: self.cancel_form(); return
        self.executor.shutdown(wait=False); self.service.close(); self.destroy()
    def set_busy(self,busy):
        for b in self.nav_buttons.values(): b.configure(state='disabled' if busy else 'normal')
        for w in self.controls+self.form_buttons:
            if w.winfo_exists():
                if isinstance(w,ttk.Combobox): w.configure(state='disabled' if busy else 'readonly')
                else: w.state(['disabled'] if busy else ['!disabled'])
        for editor in self.editors: editor.set_busy(busy)
        if not busy: self.sync_actions()
    def run(self,work,success,error=None):
        if self.pending is not None: return
        self.status.set('Procesando…'); self.set_busy(True); self.progress.start(12); self.pending=self.executor.submit(work)
        def poll():
            if not self.pending.done(): self.after(60,poll); return
            future=self.pending; self.pending=None; self.progress.stop(); self.set_busy(False)
            try: value=future.result()
            except Exception as exc:
                self.status.set('Operación no completada.'); message=user_message(exc)
                if error: error(message)
                else: self.notify(message,'error')
            else: self.status.set('Actualizado a las '+datetime.now(LIMA).strftime('%H:%M')+' · Hora de Lima'); success(value)
        self.after(60,poll)
    def notify(self,text,tone='info'):
        if not hasattr(self,'notice_label') or not self.notice_label.winfo_exists(): return
        bg,fg={'success':('#e7f5ee',SUCCESS),'error':('#fcecef',DANGER),'info':('#e8effb','#345680')}[tone]; self.notice_label.configure(text=text,bg=bg,fg=fg); self.notice_label.pack(fill='x',before=self.page_body,pady=(0,12))
    def clear(self,nav,title,subtitle):
        if self.pending is not None or self.dialog: return False
        for text,b in self.nav_buttons.items(): b.configure(bg='#243e60' if text==nav else NAVY,fg=WHITE if text==nav else '#bdcee3')
        for child in self.page.winfo_children(): child.destroy()
        self.controls=[]; self.entity=None; self.breadcrumb.set('Inicio / '+nav)
        head=ttk.Frame(self.page); head.pack(fill='x',pady=(0,18)); ttk.Label(head,text=title,style='Title.TLabel').pack(anchor='w'); ttk.Label(head,text=subtitle,style='Muted.TLabel',wraplength=900).pack(anchor='w',pady=(6,0))
        self.notice_label=tk.Label(self.page,text='',anchor='w',justify='left',wraplength=850,font=('Segoe UI',10),padx=14,pady=10); self.page_body=ttk.Frame(self.page); self.page_body.pack(fill='both',expand=True); return True
    def home(self):
        if not self.clear('Resumen','Centro de operaciones','Una vista de tus servicios, la atención al cliente y los eventos de red.'): return
        holder=self.page_body
        def loaded(data):
            row=ttk.Frame(holder); row.pack(fill='x',pady=(0,20))
            for title,value,hint in [('Clientes',data['counts']['CLIENTE'],'Base comercial'),('Líneas',data['counts']['LINEA'],'Servicios registrados'),('Por atender',data['pending'],'Abiertas o en proceso'),('Alertas críticas',data['critical'],'Eventos registrados')]:
                box=ttk.Frame(row,style='White.TFrame',padding=17); box.pack(side='left',fill='both',expand=True,padx=(0,10)); ttk.Label(box,text=title,style='White.TLabel').pack(anchor='w'); ttk.Label(box,text=str(value),font=('Segoe UI',25,'bold'),style='White.TLabel',foreground=ACCENT if title=='Por atender' else INK).pack(anchor='w',pady=4); ttk.Label(box,text=hint,style='Hint.TLabel',wraplength=190).pack(anchor='w')
            body=ttk.Frame(holder); body.pack(fill='both',expand=True); body.columnconfigure(0,weight=3); body.columnconfigure(1,weight=2); body.rowconfigure(0,weight=1)
            recent=ttk.Frame(body,style='White.TFrame',padding=18); recent.grid(row=0,column=0,sticky='nsew',padx=(0,14)); ttk.Label(recent,text='Atención reciente',style='Section.TLabel').pack(anchor='w'); ttk.Label(recent,text='Últimas solicitudes por fecha de apertura',style='Hint.TLabel').pack(anchor='w',pady=(5,16))
            for record in data['recent']:
                item=ttk.Frame(recent,style='White.TFrame'); item.pack(fill='x',pady=(0,14)); ttk.Label(item,text=record['codigo'],style='Field.TLabel').pack(anchor='w'); ttk.Label(item,text=human(record['categoria'])+' · '+human(record['estado'])+' · Prioridad '+human(record['prioridad']).lower(),style='Hint.TLabel',wraplength=420).pack(anchor='w',pady=(3,0))
            ttk.Button(recent,text='Ir a solicitudes',command=lambda:self.group('Pagos y atención','SOLICITUD_ATENCION')).pack(anchor='w',pady=(5,0))
            side=ttk.Frame(body); side.grid(row=0,column=1,sticky='nsew'); quick=ttk.Frame(side,style='White.TFrame',padding=18); quick.pack(fill='x'); ttk.Label(quick,text='Accesos rápidos',style='Section.TLabel').pack(anchor='w',pady=(0,12))
            for text,fn in [('Gestionar clientes',lambda:self.group('Clientes y servicios','CLIENTE')),('Registrar pagos',lambda:self.group('Pagos y atención','PAGO')),('Revisar alertas críticas',lambda:self.group('Monitoreo','eventos_red','CRITICA')),('Consultar una línea',self.dossier)]: ttk.Button(quick,text=text,command=fn).pack(fill='x',pady=4)
            note=ttk.Frame(side,style='White.TFrame',padding=18); note.pack(fill='x',pady=(14,0)); ttk.Label(note,text='Atajos útiles',style='Section.TLabel').pack(anchor='w'); ttk.Label(note,text='Ctrl + F   Buscar en el módulo\nCtrl + N   Crear un registro\nF5             Actualizar el listado',style='Hint.TLabel',wraplength=300).pack(anchor='w',pady=(10,0))
        self.run(self.service.dashboard,loaded)
    def group(self,group,entity=None,status=None):
        if not self.clear(group,group,'Busca registros, consulta su ficha y realiza las operaciones de tu sesión.'): return
        self.current_group=group; self.tabs=TabBar(self.page_body,[(n,LABELS[n]) for n in GROUPS[group]],self.switch_entity); self.tabs.pack(fill='x',pady=(0,12)); self.controls+=list(self.tabs.buttons.values())
        panel=ttk.Frame(self.page_body,style='White.TFrame',padding=16); panel.pack(fill='both',expand=True); heading=ttk.Frame(panel,style='White.TFrame'); heading.pack(fill='x',pady=(0,14)); self.list_title=ttk.Label(heading,style='Section.TLabel'); self.list_title.pack(side='left'); self.new_button=ttk.Button(heading,style='Accent.TButton',command=lambda:self.edit(False)); self.new_button.pack(side='right'); self.controls.append(self.new_button)
        filters=ttk.Frame(panel,style='White.TFrame'); filters.pack(fill='x',pady=(0,13)); self.query=tk.StringVar(); self.search_entry=ttk.Entry(filters,textvariable=self.query,width=24); self.search_entry.pack(side='left',fill='x',expand=True); self.search_entry.bind('<Return>',lambda e:self.search())
        search=ttk.Button(filters,text='Buscar',command=self.search); search.pack(side='left',padx=(7,12)); self.filter_value=tk.StringVar(value='Todos'); self.filter_picker=ttk.Combobox(filters,textvariable=self.filter_value,state='readonly',width=16); self.filter_picker.pack(side='left'); self.filter_picker.bind('<<ComboboxSelected>>',lambda e:self.search()); clear=ttk.Button(filters,text='Limpiar',style='Small.TButton',command=self.clear_filters); clear.pack(side='left',padx=(8,0)); self.controls += [self.search_entry,search,self.filter_picker,clear]
        self.search_help=ttk.Label(panel,style='Hint.TLabel'); self.search_help.pack(anchor='w',pady=(0,12))
        table=ttk.Frame(panel,style='White.TFrame'); table.pack(fill='both',expand=True); self.tree=ttk.Treeview(table,show='headings',selectmode='browse',height=4); self.tree.grid(row=0,column=0,sticky='nsew'); vertical=ttk.Scrollbar(table,orient='vertical',command=self.tree.yview); vertical.grid(row=0,column=1,sticky='ns'); horizontal=ttk.Scrollbar(table,orient='horizontal',command=self.tree.xview); horizontal.grid(row=1,column=0,sticky='ew'); self.tree.configure(yscrollcommand=vertical.set,xscrollcommand=horizontal.set); table.columnconfigure(0,weight=1); table.rowconfigure(0,weight=1)
        self.tree.tag_configure('alternate',background='#f6f8fc'); self.tree.bind('<<TreeviewSelect>>',lambda e:self.sync_actions()); self.tree.bind('<Double-1>',lambda e:self.edit(True,view=True)); self.tree.bind('<Return>',lambda e:self.edit(True,view=True))
        self.empty_label=ttk.Label(table,text='Sin resultados\nPrueba otro texto o limpia los filtros.',style='Hint.TLabel',anchor='center',justify='center')
        actions=ttk.Frame(panel,style='White.TFrame'); actions.pack(side='bottom',before=table,fill='x',pady=(14,0)); self.view_button=ttk.Button(actions,text='Ver ficha',command=lambda:self.edit(True,view=True)); self.view_button.pack(side='left'); self.edit_button=ttk.Button(actions,text='Editar',command=lambda:self.edit(True)); self.edit_button.pack(side='left',padx=7); self.delete_button=ttk.Button(actions,text='Eliminar',style='Danger.TButton',command=self.delete); self.delete_button.pack(side='left'); refresh=ttk.Button(actions,text='Actualizar',command=self.reload); refresh.pack(side='right'); self.controls += [self.view_button,self.edit_button,self.delete_button,refresh]
        foot=ttk.Frame(self.page_body); foot.pack(side='bottom',before=panel,fill='x',pady=(12,0)); self.count_label=ttk.Label(foot,style='Muted.TLabel'); self.count_label.pack(side='left'); self.next_button=ttk.Button(foot,text='Siguiente →',style='Small.TButton',command=lambda:self.turn_page(1)); self.next_button.pack(side='right'); self.page_label=ttk.Label(foot,style='Muted.TLabel',padding=(12,0)); self.page_label.pack(side='right'); self.previous_button=ttk.Button(foot,text='← Anterior',style='Small.TButton',command=lambda:self.turn_page(-1)); self.previous_button.pack(side='right'); self.controls += [self.next_button,self.previous_button]
        self.switch_entity(entity or GROUPS[group][0],status)
    def switch_entity(self,name,status=None):
        if self.pending is not None: return
        self.entity=name; self.tabs.select(name); self.query.set(''); self.page_number=0; self.sort=None; self.descending=False; self.list_title.configure(text=LABELS[name]); self.new_button.configure(text='Alta de contrato y línea' if name=='CONTRATO' else creation_title(name)); self.search_help.configure(text=HELP.get(name,'Busca por texto, código o identificador. Selecciona una fila para ver todos sus datos.'))
        self.filter_key=filter_field(name); self.filter_options=fields(name)[self.filter_key]['enum'] if self.filter_key else []; self.filter_picker.configure(values=['Todos']+[human(v) for v in self.filter_options]); self.filter_value.set(human(status) if status else 'Todos'); self.reload()
    def search(self):
        if self.pending is None: self.page_number=0; self.reload()
    def clear_filters(self):
        if self.pending is None: self.query.set(''); self.filter_value.set('Todos'); self.search()
    def turn_page(self,step):
        if self.pending is None: self.page_number=max(0,self.page_number+step); self.reload()
    def sort_by(self,path):
        if self.pending is None: self.descending=not self.descending if self.sort==path else False; self.sort=path; self.page_number=0; self.reload()
    def reload(self):
        if self.pending is not None or not self.entity: return
        name=self.entity; query=self.query.get(); selected=next((v for v in self.filter_options if human(v)==self.filter_value.get()),None); status=(self.filter_key,selected) if selected else None; page=self.page_number; sort=self.sort; descending=self.descending
        def load():
            total=self.service.count(name,query,status); page_=min(page,max(0,(total-1)//self.PAGE_SIZE)); return total,page_,self.service.list(name,query,limit=self.PAGE_SIZE,offset=page_*self.PAGE_SIZE,status=status,sort=sort,descending=descending)
        def loaded(result):
            self.total,self.page_number,self.rows=result; cols=COLUMNS[name]; self.tree.delete(*self.tree.get_children()); self.tree.configure(columns=cols)
            for col in cols:
                arrow=' ↓' if self.sort==col and self.descending else ' ↑' if self.sort==col else ''; self.tree.heading(col,text=label(col)+arrow,command=lambda c=col:self.sort_by(c)); width=240 if col in ('nombre','descripcion','diagnostico','mensaje') else 155 if col in ('fecha','inicio','fecha_activacion') else 125; self.tree.column(col,width=width,minwidth=90,stretch=True,anchor='e' if col in ('monto','cargo_mensual','precio_pactado','cantidad') else 'w')
            for i,record in enumerate(self.rows): self.tree.insert('','end',iid=str(i),values=[display_value(c,nested(record,c)) for c in cols],tags=('alternate',) if i%2 else ())
            if self.rows: self.empty_label.place_forget()
            else: self.empty_label.place(relx=.5,rely=.5,anchor='center')
            start=self.page_number*self.PAGE_SIZE+1 if self.total else 0; end=self.page_number*self.PAGE_SIZE+len(self.rows); self.count_label.configure(text=f'{start}–{end} de {self.total} registros'); self.page_label.configure(text=f'Página {self.page_number+1} de {max(1,(self.total+self.PAGE_SIZE-1)//self.PAGE_SIZE)}'); self.sync_actions()
        self.run(load,loaded)
    def sync_actions(self):
        if not self.entity or not hasattr(self,'tree') or not self.tree.winfo_exists(): return
        selected=bool(self.tree.selection()); busy=self.pending is not None
        for b,enabled in [(self.new_button,not self.service.readonly),(self.view_button,selected),(self.edit_button,selected and not self.service.readonly),(self.delete_button,selected and not self.service.readonly),(self.previous_button,self.page_number>0),(self.next_button,(self.page_number+1)*self.PAGE_SIZE<self.total)]: b.state(['!disabled'] if enabled and not busy else ['disabled'])
    def selected(self):
        selected=self.tree.selection(); return self.rows[int(selected[0])] if selected else None
    def edit(self,existing,view=False):
        if self.pending is not None or self.dialog or not self.entity or self.service.readonly and not view: return
        data=self.selected() if existing else None
        if existing and data is None: return
        name=self.entity; targets={s['ref'][0] for s in fields(name).values() if s.get('ref')}
        if not name.isupper(): targets|={'LINEA','ANTENA','EQUIPO','ESTACION_BASE','SOLICITUD_ATENCION'}
        self.run(lambda:{t:self.service.choices(t) for t in targets},lambda choices:self.open_form(name,data,choices,view))
    def cancel_form(self):
        if self.pending is not None: return
        if any(e.dirty() for e in self.editors) and not messagebox.askyesno('Cambios sin guardar','Tienes cambios sin guardar. ¿Quieres descartarlos?',default='no',parent=self.dialog): return
        self.editors=[]; self.form_buttons=[]; self.dialog.destroy(); self.dialog=None
    def open_form(self,name,data,choices,view=False):
        dialog=tk.Toplevel(self); self.dialog=dialog; contract=name=='CONTRATO' and data is None; title='Ficha de '+SINGULAR[name] if view else 'Editar '+SINGULAR[name] if data else 'Alta de contrato y línea' if contract else creation_title(name)
        dialog.title(title.capitalize()+' · Telecom'); w=800; h=min(740,self.winfo_screenheight()-120); x=self.winfo_rootx()+(self.winfo_width()-w)//2; y=self.winfo_rooty()+max(0,(self.winfo_height()-h)//2); dialog.geometry(f'{w}x{h}{x:+d}{y:+d}'); dialog.minsize(700,520); dialog.transient(self); dialog.grab_set(); dialog.configure(bg=WHITE); dialog.protocol('WM_DELETE_WINDOW',self.cancel_form)
        top=ttk.Frame(dialog,style='White.TFrame',padding=(24,20,24,10)); top.pack(fill='x'); ttk.Label(top,text=title.capitalize(),style='FormTitle.TLabel').pack(anchor='w'); subtitle=('Registro '+str(identity(name,data))+' · ' if data else '')+('Solo lectura' if view else 'Los campos con * son obligatorios. Las horas se muestran en Lima.'); ttk.Label(top,text=subtitle,style='Hint.TLabel',wraplength=730).pack(anchor='w',pady=(6,0)); banner=tk.StringVar(); ttk.Label(top,textvariable=banner,style='Error.TLabel',wraplength=730).pack(anchor='w',pady=(8,0))
        bottom=ttk.Frame(dialog,style='White.TFrame',padding=(24,14)); bottom.pack(side='bottom',fill='x'); tabs=None
        if contract:
            tabs=ttk.Notebook(dialog); tabs.pack(fill='both',expand=True,padx=12); editor=FormEditor(tabs,name,None,choices); line=FormEditor(tabs,'LINEA',None,choices,omit=('id_contrato',)); tabs.add(editor,text='1. Contrato'); tabs.add(line,text='2. Línea'); self.editors=[editor,line]
        else: editor=FormEditor(dialog,name,data,choices,readonly=view); editor.pack(fill='both',expand=True,padx=4); self.editors=[editor]
        def save():
            if self.pending is not None or view: return
            for ed in self.editors:
                if not ed.validate():
                    if tabs: tabs.select(ed)
                    banner.set('Revisa los campos señalados antes de guardar.'); return
            values=editor.values(); key=identity(name,data) if data else None
            def saved(result):
                self.editors=[]; self.form_buttons=[]; self.dialog=None; dialog.destroy(); target=result[0] if contract else result; self.query.set(str(target)); self.filter_value.set('Todos'); self.page_number=0; self.reload(); self.notify(f'Contrato {result[0]} y línea {result[1]} creados correctamente.' if contract else f'{SINGULAR[name].capitalize()} guardado correctamente. Se muestra el registro actualizado.','success')
            if contract:
                line_values=self.editors[1].values(); self.run(lambda:self.service.new_contract(values,line_values),saved,lambda msg:banner.set(msg))
            else: self.run(lambda:self.service.save(name,values,key),saved,lambda msg:banner.set(msg))
        close=ttk.Button(bottom,text='Cerrar' if view else 'Cancelar',command=self.cancel_form); close.pack(side='right'); self.form_buttons=[close]
        if not view:
            submit=ttk.Button(bottom,text='Crear contrato y línea' if contract else 'Guardar cambios' if data else 'Crear registro',style='Accent.TButton',command=save); submit.pack(side='right',padx=(0,10)); self.form_buttons.append(submit); ttk.Label(bottom,text='Ctrl + S para guardar',style='Hint.TLabel').pack(side='left'); dialog.bind('<Control-s>',lambda e:save())
        dialog.bind('<Escape>',lambda e:self.cancel_form())
    def delete(self):
        if self.pending is not None or self.service.readonly: return
        record=self.selected()
        if record is None: return
        name=self.entity; key=identity(name,record)
        if messagebox.askyesno('Eliminar '+SINGULAR[name],f'¿Eliminar «{record_title(name,record)}»?\n\nEsta acción es permanente. Si hay historial asociado, se conservará el registro. Puedes cambiar su estado para darlo de baja.',default='no',icon='warning',parent=self):
            def deleted(_): self.reload(); self.notify('Registro eliminado correctamente.','success')
            self.run(lambda:self.service.delete(name,key),deleted)
    def dossier(self):
        if not self.clear('Expediente de línea','Expediente de línea','El servicio contratado y su historial de consumo y atención, en una sola vista.'): return
        bar=ttk.Frame(self.page_body,style='White.TFrame',padding=18); bar.pack(fill='x',pady=(0,16)); ttk.Label(bar,text='Selecciona una línea',style='White.TLabel').pack(side='left',padx=(0,12)); value=tk.StringVar(); picker=ttk.Combobox(bar,textvariable=value,state='readonly',width=38); picker.pack(side='left',fill='x',expand=True,padx=(0,10)); result=ttk.Frame(self.page_body); result.pack(fill='both',expand=True); ttk.Label(result,text='Selecciona el servicio que quieres consultar.',style='Muted.TLabel').pack(anchor='w',pady=20)
        def render(data):
            for child in result.winfo_children(): child.destroy()
            card=ttk.Frame(result,style='White.TFrame',padding=19); card.pack(fill='x',pady=(0,14)); ttk.Label(card,text=data['cliente'],style='FormTitle.TLabel').pack(anchor='w'); ttk.Label(card,text=data['linea']+' · '+human(data['estado'])+' · '+data['plan']+' · '+display_value('precio_pactado',data['precio_pactado']),style='Hint.TLabel').pack(anchor='w',pady=(7,0)); notebook=ttk.Notebook(result); notebook.pack(fill='both',expand=True)
            for title,lines in [('Consumo',['Consumo acumulado de todo el historial','']+[f"{human(r['_id']['servicio'])}: {r['total']} {r['_id']['unidad']}" for r in data['consumo_por_servicio']]),('Conexiones',[f"{present(r['inicio'])}  ·  Antena {r['id_antena']}  ·  {human(r['resultado'])}" for r in data['conexiones']]),('Solicitudes e informes',[f"{r['codigo']}  ·  {human(r['estado'])}" for r in data['solicitudes']]+['','Informes técnicos','']+[f"{present(r['fecha'])}\n{r['diagnostico']}\n" for r in data['informes']])]:
                frame=ttk.Frame(notebook,style='White.TFrame'); notebook.add(frame,text=title); text=tk.Text(frame,wrap='word',font=('Segoe UI',11),relief='flat',padx=20,pady=18,bg=WHITE,fg=INK); scroll=ttk.Scrollbar(frame,command=text.yview); scroll.pack(side='right',fill='y'); text.configure(yscrollcommand=scroll.set); text.pack(fill='both',expand=True); text.insert('1.0','\n'.join(lines) if lines else 'No hay registros en esta sección.'); text.configure(state='disabled')
        def consult():
            if value.get():
                key=int(value.get().split(' · ')[0]); self.run(lambda:self.service.dossier(key),render)
        b=ttk.Button(bar,text='Ver expediente',style='Accent.TButton',command=consult); b.pack(side='right'); self.controls=[picker,b]
        def choices_loaded(choices):
            picker.configure(values=[f'{key} · {text}' for key,text in choices])
            if choices: value.set(f'{choices[0][0]} · {choices[0][1]}')
        self.run(lambda:self.service.choices('LINEA'),choices_loaded)
    def shortcut_search(self,event=None):
        if self.entity and not self.dialog and self.pending is None: self.search_entry.focus_set(); self.search_entry.selection_range(0,'end')
        return 'break'
    def shortcut_new(self,event=None):
        if self.entity and not self.dialog: self.edit(False)
        return 'break'
    def shortcut_refresh(self,event=None):
        if not self.dialog:
            if self.entity: self.reload()
            elif self.breadcrumb.get().endswith('Resumen'): self.home()
        return 'break'

def main(): App().mainloop()
