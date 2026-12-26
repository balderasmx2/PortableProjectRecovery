import tempfile,unittest,wave,json,zipfile
from pathlib import Path
import editorial as e,documentary as doc,recovery as r
class Editing(unittest.TestCase):
    def test_context(self):
        qs=[dict(id='Q0001',text='Hello.',source='S01',start=0,end=10,speaker='A'),
            dict(id='Q0002',text='Drop in',source='S02',start=0,end=10,speaker='B'),
            dict(id='Q0003',text='your footage',source='S02',start=10,end=20,speaker='B'),
            dict(id='Q0004',text='and continue.',source='S02',start=20,end=30,speaker='B')]
        s=dict(quotes=qs,items={'S01':{},'S02':{}})
        checks=e.review(s,[qs[0],qs[2]])
        self.assertEqual(len(checks['blocks']),2)
        self.assertEqual(checks['joins'][0]['voice'],'different clusters')
        self.assertFalse(e.review(s,qs[1:])['blocks'])
    def test_words(self):
        q=dict(id='Q0001',source='S01',start=0,end=60,text='Never delete. Keep.')
        e.attach(q,[('Never',0),('delete.',10),('Keep.',40)],0)
        e.snap(q,[[27,32]])
        self.assertEqual(e.trim(q,'Q0001:3-3')['start'],29)
        self.assertTrue(e.review(dict(quotes=[q],items={'S01':{}}),[e.trim(q,'Q0001:2-3')])['blocks'])
        with self.assertRaises(ValueError):e.trim(q,'Q0001:2-17')
    def test_render(self):
        with tempfile.TemporaryDirectory() as folder:
            d=Path(folder)
            with wave.open(str(d/'S01.wav'),'wb') as f:
                f.setparams((2,2,48000,0,'NONE','NONE'));f.writeframes(b'\x00\x20'*16000+b'\x00\xe0'*16000)
            edits=e.render(d,[dict(source='S01',start=0,end=3),dict(source='S01',start=5,end=8)],d/'out.wav')
            self.assertEqual(edits,[dict(record_sample=6000,tail_crossfade_samples=384)])
            with wave.open(str(d/'out.wav')) as f:
                self.assertEqual(f.getnframes(),12000);f.setpos(6000)
                self.assertGreater(int.from_bytes(f.readframes(1)[:2],'little',signed=True),0)
