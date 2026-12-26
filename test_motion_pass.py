import unittest
import numpy as np
from motion_pass import separate

class PassTest(unittest.TestCase):
    def test_moving_square(self):
        base=np.full((64,64,3),120,np.uint8)
        self.assertFalse(separate(base,base)[:,:,3].any())
        frame=base.copy()
        frame[14:30,16:32]=240
        layer=separate(frame,base)
        self.assertEqual(layer[22,24,3],255)
        self.assertEqual(layer[0,0,3],0)
        self.assertTrue(np.array_equal(np.where(layer[:,:,3:]>0,layer[:,:,:3],base),frame))
