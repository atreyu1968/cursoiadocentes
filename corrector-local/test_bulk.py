import tempfile,unittest,zipfile,json,csv
from pathlib import Path
from unittest.mock import patch
from local import Store,score
from test_local import sample
import bulk
from reportlab.pdfgen import canvas

class BulkTest(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.db=Store(self.root/'c.sqlite')
    def tearDown(self):self.db.c.close();self.tmp.cleanup()
    def test_roster_atomic(self):
        self.assertEqual(bulk.roster(self.db,[{'Proyecto':'P01','Nombre':'Docente ficticio'}]),1)
        with self.assertRaises(ValueError):bulk.roster(self.db,[{'Proyecto':'P01','Nombre':'Otro'},{'Proyecto':'P01','Nombre':'Duplicado'}])
        self.assertEqual(self.db.name('P01'),'Docente ficticio')
    def test_auto_roster_stable(self):
        p=self.root/'censo.csv';p.write_text('Nombre;Apellidos\nZoe;Docente\nAna;Docente\n',encoding='utf-8')
        mode,names=bulk.read_roster_csv(p);self.assertEqual(mode,'auto')
        plan=bulk.plan_roster(self.db,names);self.assertEqual(plan,[('P01','Ana Docente',True),('P02','Zoe Docente',True)])
        self.assertEqual(bulk.apply_roster_plan(self.db,names,plan),2)
        p.write_text('Nombre y apellidos\nZoe Docente\nAna Docente\nBerta Docente\n',encoding='utf-8')
        self.assertEqual(bulk.roster_csv(self.db,p),1)
        self.assertEqual(self.db.name('P01'),'Ana Docente');self.assertEqual(self.db.name('P02'),'Zoe Docente');self.assertEqual(self.db.name('P03'),'Berta Docente')
        out=self.root/'privado.csv';bulk.export_roster(self.db,out);self.assertIn('P03;Berta Docente',out.read_text(encoding='utf-8-sig'))
    def test_auto_roster_rejects_duplicate_capacity(self):
        with self.assertRaises(ValueError):bulk.plan_roster(self.db,['Ana Docente',' ANA   DOCENTE '])
        with self.assertRaises(ValueError):bulk.plan_roster(self.db,[f'Docente {i}' for i in range(61)])
        self.assertEqual(self.db.c.execute('SELECT count(*) FROM roster').fetchone()[0],0)
    def test_auto_roster_reserves_submissions_and_stale_preview(self):
        self.db.import_state(sample())
        plan=bulk.plan_roster(self.db,['Docente ficticio'])
        self.assertEqual(plan,[('P02','Docente ficticio',True)])
        bulk.roster(self.db,[{'Proyecto':'P02','Nombre':'Otro docente'}])
        with self.assertRaises(ValueError):bulk.apply_roster_plan(self.db,['Docente ficticio'],plan)
        self.assertEqual(self.db.name('P02'),'Otro docente');self.assertEqual(self.db.name('P01'),'')
    def test_zip_folder_docs(self):
        pdf=self.root/'anexo.pdf';c=canvas.Canvas(str(pdf));c.drawString(72,720,'Prueba ficticia');c.save();z=self.root/'moodle.zip'
        with zipfile.ZipFile(z,'w') as f:f.writestr('Participante A/entrega.json',json.dumps(sample()));f.write(pdf,'Participante A/anexo.pdf');f.writestr('Participante B/entrega.json',json.dumps(sample(3,'P02')))
        gs,err=bulk.scan(z);self.assertEqual(len(gs),2);self.assertFalse(err);ct,log=bulk.import_groups(self.db,gs);self.assertEqual(ct['new'],2);self.assertEqual(len(self.db.documents(self.db.current('P01',2)['id'])),1)
        ct,_=bulk.import_groups(self.db,gs);self.assertEqual(ct['duplicate'],2);self.assertEqual(len(self.db.history('P01',2)),2)
    def test_ambiguous(self):
        z=self.root/'moodle.zip'
        with zipfile.ZipFile(z,'w') as f:f.writestr('a/x.json',json.dumps(sample()));f.writestr('a/y.json',json.dumps(sample(val='otra')));f.writestr('a/x.pdf',b'pdf')
        gs,err=bulk.scan(z);self.assertEqual(len(gs),2);self.assertTrue(err);self.assertFalse(any(g['docs'] for g in gs));ct,_=bulk.import_groups(self.db,gs);self.assertEqual(ct['conflict'],2);self.assertIsNone(self.db.current('P01',2))
    def test_old_version_conflict(self):
        a,_=self.db.import_state(sample());self.db.grade(a,dict(levels=[4,4,4],status='validada',note='Validada.'));ct,_=bulk.import_groups(self.db,[dict(state=sample(val='otra versión'),docs=[],name='x.json')]);self.assertEqual(ct['conflict'],1);self.assertEqual(self.db.current('P01',2)['id'],a)
    def test_traversal(self):
        z=self.root/'moodle.zip'
        with zipfile.ZipFile(z,'w') as f:f.writestr('../x.json',json.dumps(sample()))
        with self.assertRaises(ValueError):bulk.scan(z)
    def test_proposals_and_export(self):
        a,_=self.db.import_state(sample());b,_=self.db.import_state(sample(3));self.assertEqual(len(bulk.candidates(self.db,'ai')),2)
        r=dict(dimensions=[dict(level=3,evidence='Evidencia',improvement='Mejora')]*3,summary='Simulación',pending=[])
        with patch('evaluacion.evaluate',return_value=r):self.db.ai(a,'fake','fake')
        self.assertEqual(len(bulk.candidates(self.db,'grade')),1);g=bulk.proposed_grade(self.db,a);self.assertEqual(score(g),75);self.assertEqual(g['status'],'validada');self.assertIsNone(self.db.decision(a,'grade'));self.db.grade(a,g)
        with self.assertRaises(ValueError):bulk.proposed_grade(self.db,a)
        z=self.root/'feedback.zip';self.assertEqual(bulk.export_feedback(self.db,z),1)
        with zipfile.ZipFile(z) as f:self.assertEqual(f.namelist(),['P01/R2_v1_retroalimentacion.json'])
    def test_pending_subsanation(self):
        a,_=self.db.import_state(sample());r=dict(dimensions=[dict(level=4,evidence='Evidencia',improvement='Mejora')]*3,summary='Simulación',pending=['Comprobar cálculo'])
        with patch('evaluacion.evaluate',return_value=r):self.db.ai(a,'fake','fake')
        self.assertEqual(bulk.proposed_grade(self.db,a)['status'],'subsanar')
if __name__=='__main__':unittest.main()
