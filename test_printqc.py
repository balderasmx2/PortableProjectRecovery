import unittest,tempfile,zipfile
from pathlib import Path
import recovery as r
from printqc import Dictionary,proof
class PrintTests(unittest.TestCase):
    def test_bilingual(self):
        for lang,typo,fix in [('es_MX','inoxidabble','inoxidable'),('en_US','Stainles','Stainless')]:
            with tempfile.TemporaryDirectory() as t:
                d=Path(t);r.log(d,'test')
                r.process(d,design=('print',None,lang,''))
                info=r.cli(d,['brief'])
                self.assertEqual(info['copy_leads'],3)
                a,b=r.cli(d,['inspect','P001','P002'])
                self.assertEqual(a['copy_findings'][0]['kind'],'Repeated word')
                self.assertEqual(a['copy_findings'][1]['token'],typo)
                self.assertEqual(a['copy_findings'][1]['suggestions'][0],fix)
                self.assertIn('Multiple prices for NF-120',a['flags'])
                self.assertFalse(r.cli(d,['advise','Inspect P001 and P002 on the original.'])['clearance'])
                with zipfile.ZipFile(d/'project.zip') as z:
                    self.assertIn(typo.encode(),z.read('copy-review.csv'))
                    self.assertIsNone(z.testzip())
    def test_allow(self):
        dic=Dictionary('es_MX')
        try:self.assertFalse(proof(['Acero inoxidable Xcronton NF-120'],dic,{'xcronton'}))
        finally:dic.close()
    def test_art(self):
        from artwork import demo
        with tempfile.TemporaryDirectory() as t:
            d=Path(t);r.log(d,'test')
            r.process(d,design=('print',demo(d),'en_US',''))
            self.assertEqual(r.read(d)['pages'][0]['origin'],'English OCR')
