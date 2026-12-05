import os, tempfile, unittest, zipfile
from pathlib import Path
from unittest.mock import patch
from settings import Credentials,validate
from local import Store
from test_local import sample
import bulk
class TestV7(unittest.TestCase):
    def test_validate(self):
        self.assertEqual(validate('fake-key','example-model'),('fake-key','example-model'))
        for k,m in [('','m'),('bad\nkey','m'),('k',''),('k','a b')]:
            with self.assertRaises(ValueError):validate(k,m)
    def test_roundtrip_simulated(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'api.dpapi'; c=Credentials(p)
            with patch('settings._crypt',side_effect=lambda b,decrypt=False:bytes(x^123 for x in b)):
                self.assertIsNone(c.load());c.save('fake-key','example-model');self.assertNotIn(b'fake-key',p.read_bytes());self.assertEqual(c.load(),('fake-key','example-model'));c.clear();self.assertIsNone(c.load())
    def test_no_plaintext_fallback(self):
        if os.name=='nt':self.skipTest('Se comprueba con DPAPI real en la otra prueba')
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'api.dpapi'
            with self.assertRaises(OSError):Credentials(p).save('fake-key','model')
            self.assertFalse(p.exists())
    @unittest.skipUnless(os.name=='nt','DPAPI solo disponible en Windows')
    def test_real_dpapi(self):
        with tempfile.TemporaryDirectory() as td:
            c=Credentials(Path(td)/'api.dpapi');c.save('fake-key','example-model');self.assertNotIn(b'fake-key',c.path.read_bytes());self.assertEqual(c.load(),('fake-key','example-model'));c.clear();self.assertFalse(c.path.exists())
    def test_bulk_reports(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);store=Store(root/'db.sqlite');out=root/'reports.zip'
            try:
                with self.assertRaises(ValueError):bulk.export_reports(store,out)
                store.import_state(sample(1));store.import_state(sample(2,'P03'))
                self.assertEqual(bulk.export_reports(store,out),2)
                with zipfile.ZipFile(out) as z:
                    self.assertIsNone(z.testzip());self.assertEqual(set(z.namelist()),{'P01/Informe_P01.pdf','P03/Informe_P03.pdf','seguimiento_privado.csv','LEEME.txt'});self.assertTrue(z.read('P01/Informe_P01.pdf').startswith(b'%PDF'))
                self.assertEqual(bulk.export_reports(store,out,False),60)
                with zipfile.ZipFile(out) as z:self.assertEqual(sum(n.endswith('.pdf') for n in z.namelist()),60)
                with self.assertRaises(ValueError):bulk.export_reports(store,store.path)
            finally:store.c.close()
if __name__=='__main__':unittest.main()
