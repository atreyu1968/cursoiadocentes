import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from local import Store
from test_local import sample
import course,budget,bulk
class TestCourse(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.store=Store(Path(self.tmp.name)/'db.sqlite');course.install(self.store)
        bulk.roster(self.store,[dict(Proyecto='P01',Nombre='Ana Ficticia')])
    def tearDown(self):
        self.store.c.close();self.tmp.cleanup()
    def test_import_mapping(self):
        rows=[{'Nombre':'Ficticia, Ana','Q1':'8,5','Q2':'7'}]
        plan=course.quiz_plan(self.store,rows,'Nombre','Nombre',['Q1','Q2','','','',''],10)
        self.assertEqual(plan,[('P01',1,85),('P01',2,70)])
        course.apply_quizzes(self.store,plan)
        with self.assertRaises(ValueError):course.quiz_plan(self.store,rows*2,'Nombre','Nombre',['Q1','','','','',''],10)
        with self.assertRaises(ValueError):course.quiz_plan(self.store,[{'Nombre':'Otro','Q1':'8'}],'Nombre','Nombre',['Q1','','','','',''],10)
        self.assertEqual(course.records(self.store)[0]['cells'][0]['quiz'],85)
    def test_dates_and_review(self):
        vid,_=self.store.import_state(sample(1));course.set_dates(self.store,['2027-01-20','','','','',''])
        self.assertEqual(course.records(self.store,'2027-01-21')[0]['cells'][0]['timing'],'Fecha no verificada')
        course.save_dates(self.store,'P01',1,vid,'','2027-01-21')
        self.assertEqual(course.records(self.store)[0]['cells'][0]['timing'],'Fuera de plazo')
        course.save_dates(self.store,'P01',1,vid,'2027-01-25','2027-01-21')
        self.assertEqual(course.records(self.store)[0]['cells'][0]['timing'],'En plazo')
        newer,_=self.store.import_state(sample(1,val='Nueva evidencia'))
        self.assertEqual(course.records(self.store)[0]['cells'][0]['timing'],'Fecha no verificada')
        course.save_rule(self.store,'73.33');course.set_attendance(self.store,'P01',True)
        for u in range(1,7):
            r=self.store.current('P01',u)
            if not r:vid,_=self.store.import_state(sample(u))
            else:vid=r['id']
            self.store.grade(vid,dict(levels=[4,4,4],status='validada',note='Ficticio'))
        course.apply_quizzes(self.store,[('P01',u,80) for u in range(1,7)])
        self.assertEqual(course.records(self.store)[0]['proposal'],'Revisar propuesta')
        course.save_rule(self.store,'');self.assertEqual(course.records(self.store)[0]['proposal'],'Pendiente de comprobaciones')
        course.export(self.store,Path(self.tmp.name)/'out.csv')
    def test_budget_reserve_failure_and_cache(self):
        vid,_=self.store.import_state(sample())
        budget.configure(self.store,'1.00','0.60')
        with patch('evaluacion.evaluate',side_effect=RuntimeError('simulada')) as mock:
            with self.assertRaises(RuntimeError):self.store.ai(vid,'fake','fake')
            with self.assertRaises(ValueError):self.store.ai(vid,'fake','fake')
            mock.assert_called_once()
        self.assertEqual(budget.settings(self.store),(100,60,60))
        budget.disable(self.store)
        self.assertEqual(budget.settings(self.store),(None,None,60))
        result=dict(dimensions=[dict(level=3,evidence='E',improvement='M')]*3,summary='Simulación',pending=[])
        with patch('evaluacion.evaluate',return_value=result) as mock:self.store.ai(vid,'fake','fake');self.store.ai(vid,'fake','fake');mock.assert_called_once()
if __name__=='__main__':unittest.main()
