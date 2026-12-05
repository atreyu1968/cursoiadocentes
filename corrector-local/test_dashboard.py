import tempfile,unittest,csv
from pathlib import Path
from unittest.mock import patch
from local import Store
from test_local import sample
import bulk,dashboard as d

class TestDashboard(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.store=Store(Path(self.tmp.name)/'db.sqlite')
    def tearDown(self):
        self.store.c.close();self.tmp.cleanup()
    def test_matrix_filters_and_latest_version(self):
        bulk.roster(self.store,[dict(Proyecto='P01',Nombre='Ana Ficticia')])
        a,_=self.store.import_state(sample(1));b,_=self.store.import_state(sample(2));c,_=self.store.import_state(sample(3))
        self.store.grade(a,dict(levels=[4,4,4],status='validada',note='Bien'))
        self.store.grade(b,dict(levels=[2,2,2],status='subsanar',note='Revisar'))
        result=dict(dimensions=[dict(level=3,evidence='Evidencia',improvement='Mejora')]*3,summary='Simulación',pending=[])
        with patch('evaluacion.evaluate',return_value=result):self.store.ai(c,'fake','fake')
        self.store.import_state(sample(4,'P02'))
        rows=d.snapshot(self.store);self.assertEqual(len(rows),60);self.assertEqual(sum(d.counts(rows).values()),360)
        self.assertEqual(d.counts(rows),{'Sin entregar':356,'Recibida':1,'Propuesta IA':1,'Subsanar':1,'Validada':1})
        self.assertEqual(len(d.visible(rows,assigned=True)),2)
        selected=d.visible(rows,'ANA',3,'Propuesta IA');self.assertEqual(len(selected),1);self.assertEqual(d.selected_cells(selected,3,'Propuesta IA')[0]['proposal'],75)
        self.store.import_state(sample(1,val='Nueva evidencia'));self.assertEqual(d.snapshot(self.store)[0]['cells'][0]['status'],'Recibida')
    def test_csv_and_cost_usage(self):
        self.store.import_state(sample());vid=self.store.current('P01',2)['id']
        self.store.record_usage(vid,'modelo',dict(input_tokens=1000,output_tokens=200,input_tokens_details={'cached_tokens':300}))
        self.store.record_usage(vid,'modelo',dict(input_tokens=2000,output_tokens=400))
        self.store.record_usage(vid,'modelo',dict(input_tokens=-1,output_tokens=400))
        rows=d.usage_rows(self.store);self.assertEqual(len(rows),1);self.assertEqual(rows[0]['input_tokens'],3000);self.assertEqual(rows[0]['responses'],2);self.assertEqual(rows[0]['cached_tokens'],300)
        self.assertAlmostEqual(d.cost(3000,600,300,1,2,.5),.00405)
        with self.assertRaises(ValueError):d.cost(3000,600,300,float('nan'),2,.5)
        out=Path(self.tmp.name)/'matriz.csv';d.export_matrix(self.store,out,d.snapshot(self.store))
        with out.open(encoding='utf-8-sig') as f:self.assertEqual(len(list(csv.reader(f,delimiter=';'))),61)
        with self.assertRaises(ValueError):d.export_matrix(self.store,self.store.path,[])
    def test_provider_usage_callback_and_cache(self):
        vid,_=self.store.import_state(sample())
        result=dict(dimensions=[dict(level=3,evidence='Evidencia',improvement='Mejora')]*3,summary='Simulación',pending=[])
        def evaluate(*args,**kwargs):
            kwargs['usage_callback'](dict(input_tokens=500,output_tokens=100))
            return result
        with patch('evaluacion.evaluate',side_effect=evaluate) as m:
            self.store.ai(vid,'fake','fake');self.store.ai(vid,'fake','fake');m.assert_called_once()
        self.assertEqual(d.usage_rows(self.store)[0]['responses'],1)

if __name__=='__main__':unittest.main()
