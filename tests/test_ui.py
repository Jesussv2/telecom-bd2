"""Interacciones de widgets con servicio simulado; no escribe en las bases."""
import time
import unittest
from app.desktop import App
from app.forms import FormEditor,ListEditor
from app.metadata import fields
from scripts.modelo_telecom import fixture

class FakeService:
    readonly=False
    def __init__(self):
        rows,self.docs=fixture(); self.rows={t:[dict(zip(fields(t),row)) for row in values] for t,values in rows.items()}
    def close(self): pass
    def dashboard(self): return {'counts':{t:30 for t in self.rows},'pending':20,'critical':7,'recent':self.rows['SOLICITUD_ATENCION'][:5]}
    def count(self,name,query='',status=None): return 30
    def list(self,name,query='',limit=300,offset=0,**kwargs): return (self.rows.get(name) or self.docs[name])[offset:offset+limit]
    def choices(self,table):
        pk=next(iter(fields(table))); return [(row[pk],str(row.get('nombre') or row.get('numero') or row.get('codigo'))) for row in self.rows[table]]

class WidgetTests(unittest.TestCase):
    def setUp(self):
        self.app=App(FakeService()); self.app.withdraw(); self.callback_errors=[]
        self.app.report_callback_exception=lambda *args:self.callback_errors.append(args)
        self.wait()
    def wait(self):
        deadline=time.monotonic()+3
        while self.app.pending is not None and time.monotonic()<deadline:
            self.app.update(); time.sleep(.01)
        self.app.update()
        self.assertIsNone(self.app.pending,'La operación debe terminar.')
        self.assertFalse(self.callback_errors)
    def tearDown(self):
        if self.app.dialog:
            self.app.editors=[]; self.app.cancel_form()
        self.app.close()
    def test_paging_selection_and_sorting_controls(self):
        self.app.group('Clientes y servicios'); self.wait()
        self.assertEqual(len(self.app.tree.get_children()),25)
        self.assertTrue(self.app.edit_button.instate(['disabled']))
        self.app.tree.selection_set('0'); self.app.update(); self.assertTrue(self.app.edit_button.instate(['!disabled']))
        self.app.turn_page(1); self.wait()
        self.assertEqual(len(self.app.tree.get_children()),5)
        self.assertTrue(self.app.next_button.instate(['disabled']))
        self.app.sort_by('nombre'); self.wait(); self.assertEqual(self.app.page_number,0)
        self.assertEqual(self.app.sort,'nombre')
    def test_readonly_actions_stay_disabled_after_loading(self):
        self.app.service.readonly=True; self.app.group('Monitoreo'); self.wait()
        self.app.tree.selection_set('0'); self.app.update()
        self.assertTrue(self.app.new_button.instate(['disabled']))
        self.assertTrue(self.app.edit_button.instate(['disabled']))
        self.assertTrue(self.app.delete_button.instate(['disabled']))
        self.assertTrue(self.app.view_button.instate(['!disabled']))
    def test_actions_and_paging_fit_small_window(self):
        self.app.geometry('1000x680'); self.app.deiconify()
        self.app.group('Monitoreo'); self.wait(); self.app.update_idletasks()
        bottom=self.app.winfo_rooty()+self.app.winfo_height()
        for widget in [self.app.view_button,self.app.edit_button,self.app.next_button,self.app.count_label]:
            self.assertTrue(widget.winfo_ismapped())
            self.assertLessEqual(widget.winfo_rooty()+widget.winfo_height(),bottom)
        self.app.withdraw()
    def test_field_errors_and_unsaved_changes(self):
        editor=FormEditor(self.app,'CLIENTE',None,{})
        self.assertFalse(editor.dirty())
        self.assertFalse(editor.validate())
        self.assertTrue(editor.errors['numero_documento'].get())
        for key,value in [('numero_documento','DOC-TEST'),('nombre','Persona ficticia')]: editor.controls[key][0]._variable.set(value)
        self.assertTrue(editor.validate()); self.assertTrue(editor.dirty())
        editor.destroy()
    def test_structured_actions_keep_dates_and_values(self):
        doc=fixture()[1]['reportes_incidencia'][0]
        editor=FormEditor(self.app,'reportes_incidencia',doc,{})
        self.assertIsInstance(editor.controls['acciones'][0],ListEditor)
        self.assertEqual(editor.values()['acciones'],doc['acciones'])
        self.assertFalse(editor.dirty())
        editor.controls['recursos.id_antena'][0]._variable.set('1, mal')
        self.assertFalse(editor.validate())
        self.assertTrue(editor.errors['recursos.id_antena'].get())
        editor.destroy()
