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
