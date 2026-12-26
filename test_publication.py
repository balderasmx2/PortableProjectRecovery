import unittest,tempfile,zipfile
from pathlib import Path
import recovery as r
from PIL import Image,ImageDraw,ImageFont

class PublicationTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.d=Path(t.name)
        r.log(self.d,'test')
    def test_catalog(self):
        d=self.d
        r.process(d,design=('catalog',None))
        self.assertEqual(set(r.cli(d,['brief'])['flags']),{'P002','P004'})
        self.assertIn('error',r.cli(d,['inspect','P005']))
        self.assertIn('error',r.cli(d,['advise','Verify P001 before releasing anything.']))
        a,b=r.cli(d,['inspect','P002','P004'])
        self.assertNotEqual(a['products'],b['products'])
        self.assertEqual(b['same_image_as'],{'P004-000.png':'P002-000.png'})
        self.assertIn('Do not infer',r.handoff(r.read(d),'example'))
        self.assertFalse(r.cli(d,['advise','Check P002 and P004 with the client.'])['clearance'])
        with zipfile.ZipFile(d/'project.zip') as z:self.assertIsNone(z.testzip())
    def test_book(self):
        r.process(self.d,design=('book',None))
        a=r.cli(self.d,['inspect','P003'])[0]
        self.assertIn('Repeated text with P002',a['flags'])
        self.assertTrue(a['headings'])
    def test_scan(self):
        im=Image.new('RGB',(800,400),'white')
        ImageDraw.Draw(im).text((45,95),'Mountain book',font=ImageFont.truetype('/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf',64),fill='black')
        from reportlab.pdfgen.canvas import Canvas
        pdf=Canvas(str(self.d/'scan.pdf'),pagesize=im.size)
        pdf.drawInlineImage(im,0,0)
        pdf.save()
        r.process(self.d,design=('book',self.d/'scan.pdf'))
        a=r.cli(self.d,['inspect','P001'])[0]
        self.assertEqual(a['origin'],'English OCR')
        self.assertIn('Mountain',a['excerpt'])
    def test_assets(self):
        r.process(self.d,design=('catalog',None))
        p=r.cli(self.d,['inspect','P002'])[0]
        self.assertEqual(p['cards'][0]['name_estimate'],'Summit flask')
        self.assertEqual(p['cards'][0]['image_candidate'],'P002-000.png')
        with zipfile.ZipFile(self.d/'project.zip') as z:
            self.assertIn(b'stainless steel',z.read('P002-item-001.txt'))
            self.assertIn(b'NF-120',z.read('products.csv'))
            self.assertEqual(z.read('P002-000.png')[:4],b'\x89PNG')
    def test_ambiguous(self):
        from reportlab.pdfgen.canvas import Canvas
        from catalog import sample_art
        path=self.d/'two.pdf'
        pdf=Canvas(str(path))
        pdf.drawImage(sample_art(True),0,0,200,200)
        pdf.drawImage(sample_art(False),240,0,200,200)
        pdf.drawString(10,300,'SKU SKU01 $39')
        pdf.save()
        r.process(self.d,design=('catalog',path))
        p=r.cli(self.d,['inspect','P001'])[0]
        self.assertEqual(len(p['assets']),2)
        self.assertFalse(p['cards'][0]['image_candidate'])
