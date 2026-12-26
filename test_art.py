import unittest,tempfile,shutil,json,zipfile,io
from pathlib import Path
import recovery as r,artwork
from PIL import Image
from psd_tools import PSDImage
from xml.etree import ElementTree as ET

class ArtTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup);self.d=Path(temp.name)
        r.log(self.d,'test')
    def test_design(self):
        d=self.d
        s=artwork.analyze(None,d,{'from':'$999','to':'$799'},print)
        key=s['eligible'];self.assertIsNotNone(key)
        self.assertNotIn('E001',r.handoff(s,'x'))
        self.assertNotIn('path',r.cli(d,['brief']))
        self.assertTrue('error' in r.cli(d,['proof',key]))
        self.assertEqual(r.cli(d,['inspect',key])[0]['text'],'$999')
        proof=r.cli(d,['proof',key])
        self.assertEqual(proof['outside_changed'],0)
        self.assertEqual(r.cli(d,['proof',key]),proof)
        self.assertEqual(ET.parse(d/'editable.svg').find('{*}text').text,'$799')
        self.assertIn('$799',[x['text'] for x in artwork.ocr(Image.open(d/'proof.png'))])
        with zipfile.ZipFile(io.BytesIO(artwork.download(d))) as z:
            self.assertIsNone(z.testzip());z.extract('layers.psd',d)
        psd=PSDImage.open(d/'layers.psd');self.assertEqual(len(psd),2)
        self.assertEqual(psd.topil().convert('RGB').tobytes(),Image.open(d/'proof.png').tobytes())
        layers=artwork.psd(d/'layers.psd',d)[1];self.assertEqual(layers[1]['name'],'Replacement pixels')
        self.assertFalse(r.cli(d,['advise',key+' · Verify the edited price in the PNG.'])['clearance'])
    def test_rejection(self):
        d=self.d
        (d/'bad.ai').write_text('not PDF')
        with self.assertRaisesRegex(ValueError,'PDF'):artwork.analyze(d/'bad.ai',d,None,print)
        s=artwork.analyze(None,d,{'from':'absent','to':'$799'},print)
        self.assertIsNone(s['eligible'])
        self.assertFalse(r.cli(d,['proof','T001'])['recorded'])
        self.assertFalse((d/'proof.png').exists())
    def test_pdf_compatible_stream(self):
        d=self.d
        Image.new('RGB',(150,80),'white').save(d/'sample.ai',format='PDF')
        s=artwork.analyze(d/'sample.ai',d,None,print)
        self.assertEqual(s['items']['M']['kind'],'AI · PDF stream')
        self.assertFalse(s['layers'])
        self.assertNotIn('proof',r.handoff(s,'example'))
        self.assertTrue((d/'page.svg').is_file())
