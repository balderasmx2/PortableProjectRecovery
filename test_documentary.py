import json,unittest,tempfile,zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
import numpy as np
import recovery as r,documentary as doc
class DocTests(unittest.TestCase):
    def test_match(self):
        frames=np.random.default_rng(2).uniform(10,245,(16,96))
        self.assertEqual(doc.reuse(frames,frames[4:])['first_s'],2)
        self.assertIsNone(doc.reuse(frames,frames[::-1]))
    def test_select(self):
        with tempfile.TemporaryDirectory() as root:
            d=Path(root);r.log(d,'fixture')
            (d/'S01.mp4').write_bytes(b'fixture')
            quotes=[dict(id='Q0001',source='S01',text='Aquí',speaker='Unknown',start=24,end=48),dict(id='Q0002',source='S01',text='Hola',speaker='Unknown',start=72,end=84)]
            r.put(d/'project.json',dict(mode='documentary',items=dict(S01=dict(name='sample',seconds=5,video=True,audio=True,path='/private')),quotes=quotes,reuse=[],warnings=[]))
            self.assertEqual(r.cli(d,['find','aqui'])['count'],1)
            self.assertIn('error',r.cli(d,['select','Q0001']))
            self.assertEqual(len(r.cli(d,['inspect','Q0001','Q0002'])),2)
            self.assertEqual(r.cli(d,['select','Q0002','Q0001'])['frames'],36)
            with zipfile.ZipFile(d/'selects.zip') as z:
                self.assertIsNone(z.testzip())
                self.assertEqual(ET.fromstring(z.read('selects.xml')).findtext('.//clipitem/in'),'72')
                self.assertNotIn(b'/private',z.read('inventory.json'))
                self.assertIn(b'00:00:00,500 --> 00:00:01,500',z.read('selects.srt'))
                self.assertIn(b'00:00:03:00',z.read('selects.edl'))
            self.assertIn('error',r.cli(d,['select','Q0001']))
            self.assertFalse(r.cli(d,['advise','Review Q0002 on the original.'])['clearance'])
    def test_runtime_guard(self):
        with tempfile.TemporaryDirectory() as root:
            d=Path(root);r.log(d,'fixture')
            (d/'S01.mp4').write_bytes(b'test')
            edges=[(0,179),(192,397),(397,534),(547,593),(598,711)]
            ids=[f'Q{i:04}' for i in range(1,6)]
            qs=[dict(id=k,source='S01',start=l,end=h,text='test',speaker='Unknown') for k,(l,h) in zip(ids,edges)]
            r.put(d/'project.json',dict(mode='documentary',items=dict(S01=dict(path='test',seconds=33,video=False,audio=True)),quotes=qs,target_seconds=[12,22]))
            r.cli(d,['inspect',*ids])
            self.assertEqual(r.cli(d,['select',*ids])['frames_to_remove'],152)
            self.assertFalse(r.cli(d,['measure',ids[0]])['fits'])
            self.assertTrue(r.cli(d,['measure',*ids[:3]])['fits'])
            self.assertFalse((d/'selects.zip').exists())
            self.assertEqual(r.cli(d,['select',*ids[:3]])['frames'],521)
