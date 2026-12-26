import unittest,tempfile,zipfile,xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
from fixture import build
from split import split,boundaries,tc
class TestSplit(unittest.TestCase):
    def test_uniform(self):
        self.assertEqual(boundaries(np.zeros((20,36,64,3)))[0],[0,20])
        self.assertEqual(tc(4568,24),'00:03:10:08')
    def test_spot(self):
        with tempfile.TemporaryDirectory() as folder:
            d=Path(folder);m=build(d)[0]
            s=split(m,d,lambda x:None)
            self.assertEqual([c['start'] for c in s['cuts']],[0,36,60])
            with zipfile.ZipFile(d/'project.zip') as z:
                self.assertIsNone(z.testzip())
                self.assertIn(b'F59',z.read('review.html'))
                self.assertEqual(len(ET.fromstring(z.read('timeline.xml')).findall('.//clipitem')),3)
if __name__=='__main__':unittest.main()
