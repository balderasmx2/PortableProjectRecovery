from pathlib import Path
import unittest,tempfile,zipfile
import numpy as np
import recovery as r
from audio_recovery import wav, readwav
class AudioTest(unittest.TestCase):
    def test_audio(self):
        with tempfile.TemporaryDirectory() as root:
            d=Path(root);r.log(d,'test')
            x=np.zeros((48000,2),'i4')
            x[24000:24400]=np.random.default_rng(2).integers(-4000000,4000000,(400,2))
            wav(d/'input.wav',x)
            r.process(d,design=('audio',d/'input.wav'))
            s=r.read(d)
            self.assertEqual(s['maximum_sample_error'],0)
            self.assertEqual(len(readwav(d/'Center.wav')),48000)
            self.assertAlmostEqual(s['cues'][0]['peak_s'],.5,delta=.04)
            self.assertIn('error',r.cli(d,['inspect','FX99']))
            r.cli(d,['inspect','M','FX01'])
            self.assertTrue(r.cli(d,['advise','Audition FX01 at 0.5 seconds for spill.'])['recorded'])
            with zipfile.ZipFile(d/'project.zip') as z:self.assertIsNone(z.testzip())
