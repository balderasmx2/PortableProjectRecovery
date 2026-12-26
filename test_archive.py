import tempfile,unittest,zipfile
from pathlib import Path
import numpy as np
from archive import render
from audio_recovery import readwav
from engine import digest
class Stems(unittest.TestCase):
    def test_rebuild(self):
        with tempfile.TemporaryDirectory() as t:
            d=Path(t);src=d/'test.raw'
            x=np.random.default_rng(19).normal(0,.08,(48000,2)).astype('f')
            x.tofile(src)
            s=render(d,x,[],src,digest(src),print,lambda x,_:np.stack([x*.25,x*.2,x*.5]))
            def get(name):return readwav(d/(name+'.wav'))
            self.assertTrue(np.array_equal(get('Music')+get('Effects'),get('ME')))
            self.assertTrue(np.array_equal(get('ME')+get('Dialogue')+get('Residual'),get('Mix')))
            self.assertFalse(s['clearance'])
            with zipfile.ZipFile(d/'project.zip') as z:self.assertIsNone(z.testzip())
    def test_excerpt(self):
        from audio_recovery import wav,build
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as t:
            d=Path(t);src=d/'test.wav'
            x=np.zeros((144000,2),'i4');x[60000:60100]=123456
            wav(src,x)
            with patch('archive.render',side_effect=lambda *a,**kw:render(*a,**kw,infer=lambda v,_:np.stack([v*.2,v*.3,v*.5]))):
                s=build(d,src,print,True,1,1)
            self.assertEqual(s['source_in_s'],1)
            self.assertEqual(s['samples'],48000)
            self.assertEqual(s['cues'][0]['peak_s'],.25)
