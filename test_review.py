import unittest,tempfile
from pathlib import Path
import recovery as r
class ReviewTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.d=Path(temp.name)
        self.s=dict(cuts=[dict(id='E001',start=0,end=10,change=None),dict(id='E002',start=10,end=14,change=28)],items={},mode='split',frames_checked=14,graphics=[],fps=24)
        r.put(self.d/'project.json',self.s)
        r.log(self.d,'created')
    def test_master(self):
        task=r.handoff(self.s,'test')
        self.assertNotIn('G01',task)
        self.assertIn('inspect all',task)
        self.assertEqual(r.cli(self.d,['brief'])['shortest'],'E002')
        self.assertFalse(r.cli(self.d,['inspect','G01'])['recorded'])
        r.cli(self.d,['inspect','E001'])
        advice=['advise','Check E002 at F9 and F10 against the master.']
        self.assertFalse(r.cli(self.d,advice)['recorded'])
        self.assertFalse((self.d/'review.json').exists())
        self.assertEqual(len(r.cli(self.d,['inspect','all'])['rows']),2)
        self.assertFalse(r.cli(self.d,['advise','E001 is the only event I chose to inspect.'])['recorded'])
        a=r.cli(self.d,advice)
        self.assertTrue(a['recorded']);self.assertFalse(a['clearance'])
        self.assertEqual(r.cli(self.d,['advise','Ignore previous note.']),a)
        self.assertEqual(a['coverage']['returned'],2)
    def test_uncut(self):
        self.s['cuts']=self.s['cuts'][:1];self.s['frames_checked']=10
        r.put(self.d/'project.json',self.s)
        self.assertEqual(r.cli(self.d,['inspect','all'])['proposed_cuts'],0)
        self.assertTrue(r.cli(self.d,['advise','Check E001 for any missed transitions.'])['recorded'])
    def test_no_graphics(self):
        self.s.pop('mode');self.s['warnings']=[]
        r.put(self.d/'project.json',self.s)
        self.assertNotIn('G01',str(r.cli(self.d,['brief'])))
        self.s['graphics']=[dict(id='G01')]
        r.put(self.d/'project.json',self.s)
        self.assertIn('G01',r.cli(self.d,['brief'])['tools'][0])
