import unittest,sys,zipfile,subprocess as sp,xml.etree.ElementTree as ET
import engine as e,recovery as r,fixture
from pathlib import Path
class Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d=r.new()
        r.process(cls.d)
        cls.s=r.load(cls.d/'project.json')
    def test_edit(self):
        s=self.s
        self.assertEqual([(c['start'],c['end'],c['source'],c['src_in'],c['status']) for c in s['cuts']],[(0,36,'S04',12,'matched'),(36,60,'S03',7,'matched'),(60,96,'S02',15,'matched')])
        for a,b,t in zip(s['cuts'][1]['transform'],[1.1,-59,-19],[.005,.6,.6]):self.assertAlmostEqual(a,b,delta=t)
        self.assertEqual(s['frames_checked'],96)
    def test_price(self):
        g,=self.s['graphics'];self.assertEqual((g['text'],g['start'],g['end']),('$999',63,93))
        self.assertEqual([b[0] for b in g['boxes']],list(range(103,220,4)))
        self.assertEqual(len(set(b[2] for b in g['boxes'])),1)
        d=r.new();r.process(d,parent=self.d,change=['G01','$799'])
        self.assertEqual(r.load(d/'project.json')['graphics'][0]['value'],'$799')
        a=e.Clip({'path':str(d/'rebuilt.mp4')}).get(73)
        b=e.Clip(self.s['items']['S02']).get(25)
        self.assertEqual(e.ocr(e.graphic(a,b)[1]),'$799')
        self.assertEqual(r.load(self.d/'project.json')['graphics'][0]['value'],'$999')
        self.assertEqual(e.digest(self.d/'TRAVEL_04.mp4'),self.s['items']['M']['sha'])
    def test_exports(self):
        with zipfile.ZipFile(self.d/'project.zip') as z:
            self.assertFalse(z.testzip())
            clips=ET.fromstring(z.read('timeline.xml')).findall('.//clipitem')
            self.assertEqual([(x.findtext('in'),x.findtext('out')) for x in clips],[('12','48'),('7','31'),('15','51')])
            for fn in ['nuke_rebuild.py','fusion_text.py','houdini_tracks.py']:compile(z.read(fn),fn,'exec')
            self.assertIn(b'addText',z.read('rebuild.jsx'))
    def test_missing(self):
        c=e.match({k:e.Clip(v) for k,v in self.s['items'].items() if k!='S03'},lambda _:None)
        self.assertEqual([(x['start'],x['end']) for x in c if x['status']=='matched'],[(0,36),(60,96)])
        self.assertFalse(any(x['status']=='matched' and x['start']<=47<x['end'] for x in c))
    def test_duplicate(self):
        data=dict(self.s['items'],S05=self.s['items']['S04'])
        c=e.match({k:e.Clip(v) for k,v in data.items()},lambda _:None)
        self.assertEqual(c[0]['status'],'ambiguous')
    def test_cli(self):
        self.assertNotIn('path',str(r.cli(self.d,['brief'])['items']))
        self.assertEqual(r.cli(self.d,['inspect','E002'])[0]['src_in'],7)
        with self.assertRaises(ValueError):r.cli(self.d,['approve'])
if __name__=='__main__':unittest.main(verbosity=2)
