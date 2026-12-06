import tempfile,unittest,io,zipfile,json
from pathlib import Path
from local import Store
from test_local import sample
import product,evaluacion
def pack(files):
    b=io.BytesIO()
    with zipfile.ZipFile(b,'w') as z:
        for k,v in files.items():z.writestr(k,v)
    return b.getvalue()
def bank():
    return dict(id='DEMO',version='1',fingerprint='demo1',criteria={'RA1.a':'Ficticio'},weights={'RA1.a':1},cases=[{'tasks':[{'id':'T1','ce':'RA1.a','fields':[{'id':'f','kind':'number','answer':10}]}]}])
def delivery(b,answer):
    return dict(format='IAADG-portfolio-v2',final=True,bank=b['id'],version=b['version'],fingerprint=b['fingerprint'],code='DEMO',entries={'T1':{'first':{'f':answer},'last':{'f':answer},'attempts':1}})
class ProductTest(unittest.TestCase):
    def test_static_recalculation(self):
        b=bank();d=delivery(b,'10');d['score']=0
        self.assertEqual(product.recalculate(b,d),[100,100])
        self.assertEqual(product.recalculate(b,delivery(b,'5')),[0,0])
        raw=pack({'banco.json':json.dumps(b),'portafolio.html':'<script>const BANK='+json.dumps(b)+';</script>','entrega_demo.json':json.dumps(d)})
        x=product.inspect(raw);self.assertFalse(x['product_issues']);self.assertIn('100.0',x['text'])
        with self.assertRaises(ValueError):product.inspect(pack({'../x.txt':'x'}))
    def test_csv_consistency(self):
        b=bank();good=delivery(b,'10');bad=delivery(b,'5');bad['code']='DEMO2'
        files={'corrector.html':'<script>const BANK='+json.dumps(b)+';</script>','entrega_correcta.json':json.dumps(good),'entrega_con_errores.json':json.dumps(bad)}
        head='Código;Primera /100;Última /100;RA1.a primera;RA1.a última\n'
        correct=head+'DEMO;100;100;100;100\nDEMO2;0;0;0;0\n'
        x=product.inspect(pack(dict(files,**{'calificaciones.csv':correct})))
        self.assertFalse(x['product_issues'])
        for csv_text in (correct.replace('DEMO;100;100','DEMO;90;100'),correct.replace('100;100;100;100','100;100;90;100'),correct+'OTRO;100;100;100;100\n',head+'DEMO;100;100;100;100\n',correct.replace('DEMO2;0;0;0;0','DEMO2;NaN;0;0;0')):
            self.assertTrue(product.inspect(pack(dict(files,**{'calificaciones.csv':csv_text})))['product_issues'])
        bad['code']='DEMO';files['entrega_con_errores.json']=json.dumps(bad)
        self.assertTrue(product.inspect(pack(dict(files,**{'calificaciones.csv':correct})))['product_issues'])
    def test_multiple_product_archives_blocked(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);s=Store(p/'db.sqlite')
            try:
                data=sample(3);data['v']='IAADG-R3-2';vid,_=s.import_state(data)
                a=p/'a.zip';b=p/'b.zip';a.write_bytes(pack({'banco.json':json.dumps(bank())}));b.write_bytes(pack({'nota.txt':'Otro archivo'}))
                n,_=s.annex(vid,[a,b]);self.assertTrue(s.product_pending(n))
                with self.assertRaises(ValueError):s.grade(n,dict(levels=[4,4,4],status='validada',note='Prueba'))
            finally:s.c.close()
    def test_new_version_gate(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);s=Store(p/'db.sqlite')
            try:
                data=sample(3);data['v']='IAADG-R3-2';vid,_=s.import_state(data)
                g=dict(levels=[4,4,4],status='validada',note='Prueba')
                with self.assertRaises(ValueError):s.grade(vid,g)
                file=p/'producto.zip';file.write_bytes(pack({'banco.json':json.dumps(bank())}))
                n,_=s.annex(vid,[file]);self.assertEqual(s.product_pending(n),[]);s.grade(n,g)
                self.assertEqual(evaluacion.unit_of('IAADG-R6-2'),6);self.assertEqual(evaluacion.unit_of('IAADG-R6-1'),6)
            finally:s.c.close()
if __name__=='__main__':unittest.main()
