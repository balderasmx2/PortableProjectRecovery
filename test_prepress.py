import tempfile,unittest,zipfile
from pathlib import Path
import printqc,prepress,pypdf

class Press(unittest.TestCase):
    def test_print(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);d=root/'proof';d.mkdir()
            old=printqc.sample(root,'en_US')
            s=printqc.run(d,None,'es_MX','SIERRA',lambda v:None,previous=old)
            a,b=s['pages']
            self.assertTrue(a['prepress']['text_delta'])
            self.assertGreater(a['prepress']['changed_pct'],0)
            self.assertEqual(a['prepress']['codes'][0]['payload'],'https://example.org/field')
            self.assertEqual(b['prepress']['codes'][0]['payload'],'NF-120')
            for word in ['Unembedded','Low image','Missing explicit','Text within','Bleed below','RGB present','Brand variant','Check Email','Check Phone']:
                self.assertIn(word,str(a['flags']))
            self.assertIn('comma before',str(b['flags']))
            self.assertEqual(len(pypdf.PdfReader(d/'annotated.pdf').pages),2)
            with zipfile.ZipFile(d/'project.zip') as z:self.assertIn('annotated.pdf',z.namelist())
    def test_format(self):
        self.assertTrue(prepress.check_text('She are ready','','en_US'))
        self.assertFalse(prepress.contacts('https://bad..host')[0][2])
        self.assertTrue(prepress.contacts('Tel +52 1234567890')[0][2])
