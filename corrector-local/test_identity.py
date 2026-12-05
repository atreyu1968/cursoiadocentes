import tempfile,unittest,hashlib
from pathlib import Path
from local import Store,evidence_hash
from test_local import sample
import bulk,identity

def auto(unit=2,name='Docente Ficticio',raw='123'):
    s=sample(unit);s['data']['project']='LMS-'+hashlib.sha256(('IAADG-2026-27|'+raw).encode()).hexdigest();s['lms_name']=name;return s
def group(s):return dict(name='carpeta/entrega.json',state=s,docs=[])

class IdentityTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.db=Store(Path(self.tmp.name)/'test.sqlite')
        bulk.roster(self.db,[dict(Proyecto='P01',Nombre='Docente Ficticio'),dict(Proyecto='P02',Nombre='Otra Persona')])
    def tearDown(self):
        self.db.c.close();self.tmp.cleanup()
    def test_bind_two_units_and_feedback(self):
        a,b=auto(),auto(3,name='Ficticio, Docente')
        with self.assertRaises(ValueError):self.db.import_state(a)
        gs=[group(a),group(b)];plan,errors=identity.preview(self.db,gs);self.assertEqual(len(plan),2);self.assertFalse(errors)
        counts,_=bulk.import_groups(self.db,gs,plan);self.assertEqual(counts['new'],2)
        r=self.db.current('P01',2);self.assertEqual(r['hash'],evidence_hash(a))
        self.db.grade(r['id'],dict(levels=[4,4,4],status='validada',note='Prueba'))
        self.assertEqual(self.db.feedback(r['id'])['project'],a['data']['project'])
        plan,_=identity.preview(self.db,gs);counts,_=bulk.import_groups(self.db,gs,plan);self.assertEqual(counts['duplicate'],2)
        self.assertEqual(self.db.c.execute('SELECT count(*) FROM lms_identity').fetchone()[0],1)
    def test_conflicts_no_binding(self):
        gs=[group(auto()),group(auto(3,raw='999'))];plan,errors=identity.preview(self.db,gs)
        self.assertFalse(plan);self.assertEqual(len(errors),2)
        counts,_=bulk.import_groups(self.db,gs,plan);self.assertEqual(counts['conflict'],2);self.assertIsNone(self.db.current('P01',2))
    def test_missing_ambiguous_and_reassigned(self):
        for name in ('','Desconocido'):
            self.assertFalse(identity.preview(self.db,[group(auto(name=name))])[0])
        bulk.roster(self.db,[dict(Proyecto='P03',Nombre='Docente Ficticio')])
        self.assertFalse(identity.preview(self.db,[group(auto())])[0])
        bulk.roster(self.db,[dict(Proyecto='P03',Nombre='Tercera Persona')])
        gs=[group(auto())];plan,_=identity.preview(self.db,gs);bulk.import_groups(self.db,gs,plan)
        self.assertFalse(identity.preview(self.db,[group(auto(name='Otra Persona'))])[0])
        self.assertFalse(identity.preview(self.db,[group(auto(raw='999'))])[0])
    def test_manual_legacy(self):
        vid,_=self.db.import_state(sample());self.assertEqual(self.db.row(vid)['project'],'P01')

if __name__=='__main__':unittest.main()
