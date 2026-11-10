"""Formularios con validación local, grupos y editores de acciones/evidencias."""
import json
from decimal import Decimal, InvalidOperation
from datetime import datetime
import tkinter as tk
from tkinter import ttk
from app.metadata import fields,label,default_value,present,LIMA
from app.presentation import SECTIONS, WHITE, INK, MUTED, BORDER, DANGER
from app.formatting import nested,json_default
from app.service import parse_date,BusinessError

class ListEditor(ttk.Frame):
    def __init__(self,parent,spec,value,readonly=False):
        super().__init__(parent,style='White.TFrame'); self.spec=spec; self.items=list(value or []); self.readonly=readonly
        self.columns=list(spec['items'].get('properties',{}))
        self.tree=ttk.Treeview(self,columns=self.columns,show='headings',height=3,selectmode='browse',style='Compact.Treeview')
        for col in self.columns:
            self.tree.heading(col,text=label(col)); self.tree.column(col,width=145,minwidth=80,stretch=True)
        self.tree.pack(fill='x')
        actions=ttk.Frame(self,style='White.TFrame'); actions.pack(fill='x',pady=(6,0))
        self.add_button=ttk.Button(actions,text='Agregar',style='Small.TButton',command=self.add)
        self.remove_button=ttk.Button(actions,text='Quitar selección',style='Small.TButton',command=self.remove)
        self.edit_button=ttk.Button(actions,text='Editar selección',style='Small.TButton',command=self.edit)
        self.add_button.pack(side='left'); self.edit_button.pack(side='left',padx=6); self.remove_button.pack(side='left')
        if readonly:
            for button in [self.add_button,self.edit_button,self.remove_button]: button.state(['disabled'])
        self.refresh()
    def refresh(self):
        self.tree.delete(*self.tree.get_children())
        for i,item in enumerate(self.items): self.tree.insert('','end',iid=str(i),values=[present(item.get(k)) for k in self.columns])
    def remove(self):
        selected=self.tree.selection()
        if selected and not self.readonly:
            self.items.pop(int(selected[0])); self.refresh()
    def edit(self):
        selected=self.tree.selection()
        if selected and not self.readonly: self.add(int(selected[0]))
    def add(self,index=None):
        if self.readonly: return
        parent=self.winfo_toplevel(); dialog=tk.Toplevel(parent); dialog.title('Agregar elemento'); dialog.transient(parent); dialog.grab_set(); dialog.configure(bg=WHITE)
        x=parent.winfo_rootx()+70; y=parent.winfo_rooty()+100; dialog.geometry(f'580x410{x:+d}{y:+d}')
        body=ttk.Frame(dialog,style='White.TFrame',padding=24); body.pack(fill='both',expand=True)
        ttk.Label(body,text='Nueva acción' if 'autor' in self.columns else 'Archivo de evidencia',style='FormTitle.TLabel').pack(anchor='w',pady=(0,15))
        controls={}
        for key,spec in self.spec['items']['properties'].items():
            ttk.Label(body,text=label(key)+' *',style='White.TLabel').pack(anchor='w',pady=(7,3))
            initial=self.items[index].get(key,'') if index is not None else datetime.now(LIMA).strftime('%Y-%m-%d %H:%M:%S') if spec['bsonType']=='date' else ''
            variable=tk.StringVar(value=present(initial))
            entry=ttk.Entry(body,textvariable=variable); entry.pack(fill='x'); controls[key]=(variable,entry)
        error=tk.StringVar(); ttk.Label(body,textvariable=error,style='Error.TLabel',wraplength=500).pack(anchor='w',pady=8)
        def close(): dialog.destroy(); parent.grab_set()
        def save():
            values={k:v.get().strip() for k,(v,_) in controls.items()}
            for key,spec in self.spec['items']['properties'].items():
                if not values[key]: error.set('Completa '+label(key).lower()+'.'); controls[key][1].focus_set(); return
                if spec['bsonType']=='date':
                    try: parse_date(values[key])
                    except BusinessError: error.set('Fecha inválida. Usa AAAA-MM-DD HH:MM:SS.'); return
            if index is None: self.items.append(values)
            else: self.items[index]=dict(self.items[index],**values)
            self.refresh(); close()
        actions=ttk.Frame(body,style='White.TFrame'); actions.pack(side='bottom',fill='x')
        ttk.Button(actions,text='Agregar',style='Accent.TButton',command=save).pack(side='right')
        ttk.Button(actions,text='Cancelar',command=close).pack(side='right',padx=8)
        dialog.protocol('WM_DELETE_WINDOW',close); dialog.bind('<Escape>',lambda e:close())
        next(iter(controls.values()))[1].focus_set()
    def read(self): return list(self.items)

class FormEditor(ttk.Frame):
    def __init__(self,parent,name,data,choices,omit=(),readonly=False):
        super().__init__(parent,style='White.TFrame'); self.name=name; self.controls={}; self.errors={}; self.frames={}; self.readonly=readonly
        self.canvas=tk.Canvas(self,bg=WHITE,highlightthickness=0)
        scrollbar=ttk.Scrollbar(self,orient='vertical',command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scrollbar.set); self.canvas.pack(side='left',fill='both',expand=True); scrollbar.pack(side='right',fill='y')
        self.body=ttk.Frame(self.canvas,padding=(24,12,24,24),style='White.TFrame'); handle=self.canvas.create_window((0,0),window=self.body,anchor='nw')
        self.body.bind('<Configure>',lambda e:self.canvas.configure(scrollregion=self.canvas.bbox('all')))
        self.canvas.bind('<Configure>',lambda e:self.canvas.itemconfigure(handle,width=e.width)); self.canvas.bind('<MouseWheel>',self.wheel)
        self.body.columnconfigure(0,weight=1,uniform='fields'); self.body.columnconfigure(1,weight=1,uniform='fields')
        specs={k:v for k,v in fields(name).items() if k not in omit and not v.get('readonly')}
        groups=SECTIONS.get(name,[('Información del registro',list(specs))]); assigned=set(); row=0
        groups=groups+[('Otros datos',[k for k in specs if not any(k in g[1] for g in groups)])]
        for title,paths in groups:
            paths=[k for k in paths if k in specs and k not in assigned]
            if not paths: continue
            assigned.update(paths)
            ttk.Label(self.body,text=title,style='Section.TLabel').grid(row=row,column=0,columnspan=2,sticky='w',pady=(14,8)); row+=1
            col=0
            for path in paths:
                spec=specs[path]; full=spec['kind']=='json' or path in ('descripcion','diagnostico','mensaje','nombre','direccion')
                if full and col: row+=1; col=0
                frame=ttk.Frame(self.body,style='White.TFrame'); frame.grid(row=row,column=col,columnspan=2 if full else 1,sticky='nsew',padx=(0,16) if col==0 and not full else (0,0),pady=(3,8)); self.frames[path]=frame
                caption=label(path)+(' *' if spec['required'] else '')
                ttk.Label(frame,text=caption,style='Field.TLabel').pack(anchor='w',pady=(0,5))
                value=nested(data,path) if data else default_value(path,spec)
                if value is None: value=''
                ref=spec.get('ref')
                if not ref and path.startswith('id_'):
                    from scripts.modelo_telecom import TABLES
                    ref=next(((t,next(iter(fields(t)))) for t in TABLES if next(iter(fields(t)))==path),None)
                if spec['kind']=='json' and spec['spec']['bsonType']=='array' and spec['spec']['items'].get('bsonType')=='object':
                    initial=json.loads(value) if isinstance(value,str) and value else value
                    control=ListEditor(frame,spec['spec'],initial,readonly); control.pack(fill='x')
                elif spec['kind']=='json' and spec['spec']['bsonType']=='array':
                    initial=json.loads(value) if isinstance(value,str) and value else value
                    var=tk.StringVar(value=', '.join(str(v) for v in initial or [])); control=ttk.Entry(frame,textvariable=var); control._variable=var; control._array=True; control.pack(fill='x')
                elif spec['kind']=='json':
                    control=tk.Text(frame,height=3,font=('Consolas',10),wrap='word',relief='solid',bd=1,highlightthickness=0)
                    if not isinstance(value,str): value=json.dumps(value,ensure_ascii=False,default=json_default,indent=2)
                    control.insert('1.0',value); control.pack(fill='x')
                else:
                    var=tk.StringVar(value=present(value,spec['kind']))
                    if ref:
                        options=[''] if not spec['required'] else []
                        options += [f'{i} · {text}' for i,text in choices.get(ref[0],[])]
                        if value not in ('',None):
                            match=next((v for v in options if v.split(' · ')[0]==str(int(value))),None)
                            if match: var.set(match)
                        control=ttk.Combobox(frame,textvariable=var,values=options,state='readonly')
                    elif spec.get('enum'):
                        from app.presentation import human
                        display=lambda v:str(v) if path in ('tipo_documento','tecnologia','unidad') else human(v)
                        mapping={display(v):v for v in spec['enum']}; var.set(display(value)); control=ttk.Combobox(frame,textvariable=var,values=list(mapping),state='readonly'); control._enum_map=mapping
                    else: control=ttk.Entry(frame,textvariable=var)
                    control._variable=var; control.pack(fill='x')
                if readonly and not isinstance(control,ListEditor): control.configure(state='disabled')
                self.controls[path]=(control,spec,ref)
                hint=''
                if spec['kind']=='timestamp': hint='AAAA-MM-DD HH:MM:SS · Lima'
                elif spec['kind']=='date': hint='AAAA-MM-DD'
                elif path=='periodo': hint='Año y mes. Ejemplo: 2026-11'
                elif getattr(control,'_array',False): hint='Identificadores separados por comas. Ejemplo: 1, 2, 3'
                elif isinstance(control,tk.Text): hint='Detalle libre en JSON. Puedes dejar {} si no hay información adicional.'
                if hint: ttk.Label(frame,text=hint,style='Hint.TLabel',wraplength=620).pack(anchor='w',pady=(4,0))
                error=tk.StringVar(); self.errors[path]=error
                ttk.Label(frame,textvariable=error,style='Error.TLabel',wraplength=620 if full else 310).pack(anchor='w')
                for widget in [frame,control]+list(frame.winfo_children()):
                    if not isinstance(widget,(tk.Text,ListEditor)): widget.bind('<MouseWheel>',self.wheel)
                if full: row+=1
                elif col: row+=1; col=0
                else: col=1
            if col: row+=1; col=0
        self.initial=self.signature()
    def set_busy(self,busy):
        disabled=busy or self.readonly
        for control,_,_ in self.controls.values():
            if isinstance(control,ListEditor):
                control.readonly=disabled
                for button in [control.add_button,control.edit_button,control.remove_button]: button.state(['disabled'] if disabled else ['!disabled'])
            elif isinstance(control,ttk.Combobox): control.configure(state='disabled' if disabled else 'readonly')
            else: control.configure(state='disabled' if disabled else 'normal')
    def wheel(self,event):
        if self.canvas.winfo_height()<self.body.winfo_reqheight(): self.canvas.yview_scroll(-int(event.delta/120),'units')
        return 'break'
    def values(self):
        result={}
        for path,(control,spec,ref) in self.controls.items():
            if isinstance(control,ListEditor): value=control.read()
            elif isinstance(control,tk.Text): value=control.get('1.0','end-1c')
            else:
                value=control._variable.get()
                if hasattr(control,'_enum_map'): value=control._enum_map.get(value,value)
                if getattr(control,'_array',False):
                    # Se valida antes de enviar al servicio.
                    pieces=[v.strip() for v in value.split(',') if v.strip()]
                    value=[int(v) if v.isdigit() else v for v in pieces]
            if ref and isinstance(value,str) and ' · ' in value: value=value.split(' · ')[0]
            result[path]=value
        return result
    def signature(self): return json.dumps(self.values(),sort_keys=True,ensure_ascii=False,default=json_default)
    def dirty(self): return self.signature()!=self.initial
    def focus_field(self,path):
        control=self.controls[path][0]
        self.update_idletasks()
        frame=self.frames[path]; self.canvas.yview_moveto(max(0,(frame.winfo_y()-20)/max(1,self.body.winfo_height())))
        control.focus_set()
    def validate(self):
        values=self.values(); invalid={}
        for path,(control,spec,ref) in self.controls.items():
            value=values[path]
            if isinstance(value,str): value=value.strip()
            if value in ('',None):
                if spec['required']: invalid[path]='Este campo es obligatorio.'
                continue
            try:
                if spec['kind']=='number':
                    number=Decimal(str(value))
                    if not number.is_finite() or spec.get('integer') and number!=number.to_integral_value(): raise ValueError()
                elif spec['kind'] in ('timestamp','date'): parse_date(value,spec['kind']=='date')
                elif spec['kind']=='json':
                    parsed=json.loads(value) if isinstance(value,str) else value
                    expected=list if spec['spec']['bsonType']=='array' else dict
                    if not isinstance(parsed,expected): raise ValueError()
                    if getattr(control,'_array',False) and any(not isinstance(v,int) or v<1 for v in parsed): raise ValueError()
                if spec.get('maxLength') and len(str(value))>spec['maxLength']: invalid[path]=f'Máximo {spec["maxLength"]} caracteres.'
            except (ValueError,ArithmeticError,TypeError):
                invalid[path]={'number':'Escribe un número entero.' if spec.get('integer') else 'Escribe un número válido.','date':'Usa AAAA-MM-DD.','timestamp':'Usa AAAA-MM-DD HH:MM:SS.','json':'Revisa los datos y el formato de este campo.'}.get(spec['kind'],'Revisa este valor.')
        if self.name=='SOLICITUD_ATENCION':
            closed=values.get('estado')=='CERRADA'; end=values.get('fecha_cierre')
            if closed and not end: invalid['fecha_cierre']='Indica cuándo se cerró la solicitud.'
            if not closed and end: invalid['fecha_cierre']='Deja la fecha vacía mientras la solicitud esté abierta.'
        if self.name=='consumos_servicio':
            units={'DATOS':'MB','VOZ':'MIN','SMS':'SMS'}
            if values.get('unidad')!=units.get(values.get('servicio')): invalid['unidad']='La unidad debe corresponder al servicio seleccionado.'
        for path,error in self.errors.items():
            error.set(invalid.get(path,''))
            control=self.controls[path][0]
            if isinstance(control,(ttk.Entry,ttk.Combobox)): control.state(['invalid'] if path in invalid else ['!invalid'])
        if invalid: self.focus_field(next(iter(invalid))); return False
        return True
