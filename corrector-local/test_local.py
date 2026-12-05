import unittest,tempfile,json,zipfile,sqlite3,csv
from pathlib import Path
from unittest.mock import patch
from local import Store, evidence_hash,score
import evaluacion as ev
from reportlab.pdfgen import canvas

def sample(u=2,p='P01',val='Ejemplo ficticio de evidencia validada.'):
    return dict(v=f'IAADG-R{u}-1',data={'project':p,**{k:val for k in ev.SCHEMAS[str(u)]}},p=[dict(task='Tarea '+str(i),prompt='Prompt '+str(i),output='Resultado',note='Comprobado') for i in range(3)] if u==1 else [],final=True,privacy=True,safe=True)
class Test(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.store=Store(self.root/'test.sqlite')
    def tearDown(self):self.store.c.close();self.tmp.cleanup()
    def test_six(self):
        for u in range(1,7):self.assertTrue(self.store.import_state(sample(u))[1])
        self.assertEqual(self.store.c.execute('select count(*) from versions').fetchone()[0],6)
    def test_invalid(self):
        s=sample();s['safe']=False
        with self.assertRaises(ValueError):self.store.import_state(s)
    def test_history(self):
        a,_=self.store.import_state(sample());self.store.grade(a,dict(levels=[3,3,3],status='subsanar',note='Mejorar verificación.'));b,new=self.store.import_state(sample(val='Una versión nueva y corregida.'));self.assertTrue(new);self.assertEqual(self.store.current('P01',2)['id'],b);self.assertIsNone(self.store.decision(b,'grade'));self.assertEqual(score(self.store.decision(a,'grade')),75);self.assertFalse(self.store.import_state(sample())[1]);self.assertEqual(self.store.current('P01',2)['id'],b)
        with self.assertRaises(ValueError):self.store.grade(a,dict(levels=[4,4,4],status='validada',note='No procede'))
    def test_annex(self):
        a,_=self.store.import_state(sample());pdf=self.root/'ejemplo.pdf';c=canvas.Canvas(str(pdf));c.drawString(72,720,'Factura ficticia 100 euros');c.save()
        d=self.root/'ejemplo.docx';x=self.root/'ejemplo.xlsx'
        with zipfile.ZipFile(d,'w') as z:z.writestr('word/document.xml','<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>Documento de prueba</w:t></w:r></w:p></w:body></w:document>')
        with zipfile.ZipFile(x,'w') as z:
            z.writestr('xl/workbook.xml','<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"/>');z.writestr('xl/worksheets/sheet1.xml','<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData><row><c r="A1"><v>100</v></c><c r="B1"><f>A1*2</f><v>200</v></c></row></sheetData></worksheet>')
        b,new=self.store.annex(a,[pdf,d,x]);self.assertTrue(new);docs=self.store.documents(b);self.assertEqual(len(docs),3);self.assertIn('Factura ficticia',docs[0]['extracted']);self.assertIn('Documento de prueba',docs[1]['extracted']);self.assertIn('A1*2',docs[2]['extracted']);self.assertFalse(self.store.annex(b,[pdf,d,x])[1]);self.assertEqual(len(self.store.history('P01',2)),2)
    def test_feedback_report_backup(self):
        s=sample(1);a,_=self.store.import_state(s);self.store.grade(a,dict(levels=[4,3,3],status='validada',note='Contraste documentado.'));f=self.store.feedback(a);self.assertEqual(f['hash'],evidence_hash(s));self.assertEqual(f['unit'],s['v']);self.store.export_csv(self.root/'r.csv');self.assertEqual(len(list(csv.reader((self.root/'r.csv').read_text(encoding='utf-8-sig').splitlines(),delimiter=';'))),361);self.store.report('P01',self.root/'r.pdf');self.assertTrue((self.root/'r.pdf').read_bytes().startswith(b'%PDF'));self.store.backup(self.root/'c.sqlite');conn=sqlite3.connect(self.root/'c.sqlite');self.assertEqual(conn.execute('select count(*) from versions').fetchone()[0],1);conn.close()
    def test_ai_mock(self):
        a,_=self.store.import_state(sample());r=dict(dimensions=[dict(level=3,evidence='Evidencia ficticia',improvement='Mejorar')]*3,summary='Simulación',pending=[])
        with patch('evaluacion.evaluate',return_value=r) as m:
            self.assertEqual(self.store.ai(a,'fake','fake'),r);self.assertEqual(self.store.ai(a,'fake','fake'),r);m.assert_called_once();self.assertIsNone(self.store.decision(a,'grade'))
if __name__=='__main__':unittest.main(verbosity=2)
