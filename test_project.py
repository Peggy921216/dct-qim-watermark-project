import unittest
import tempfile
from pathlib import Path
import numpy as np
from watermark_project import embed, detect, scores, block_truth, save_image, load_image

class FunctionalTests(unittest.TestCase):
    def test_saved_png_roundtrip_and_correct_seed(self):
        # Moderate-range random image avoids saturation while exercising all blocks.
        a = np.random.default_rng(2).integers(50, 205, (128,128), dtype=np.uint8)
        for delta in (16,24,40):
            wm = embed(a, delta, 2026)
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp)/'wm.png'; save_image(wm,path)
                restored = load_image(path)
            np.testing.assert_array_equal(restored,wm)
            pred,_ = detect(restored,delta,2026)
            self.assertEqual(int(pred.sum()),0)
            # A mismatched sequence should not silently produce a successful round trip.
            wrong,_ = detect(restored,delta,99)
            self.assertGreater(float(wrong.mean()),0.7)
    def test_ground_truth_is_block_aligned(self):
        m=np.zeros((16,16),bool); m[7:9,7:9]=True
        self.assertTrue(block_truth(m).all())
    def test_metrics_known_counts_and_undefined_cases(self):
        t=np.array([1,1,0,0],bool); p=np.array([1,0,1,0],bool)
        s=scores(t,p)
        self.assertEqual((s['tp'],s['fp'],s['fn'],s['tn']),(1,1,1,1))
        self.assertEqual(s['f1'],0.5)
        empty=scores(np.zeros(4,bool),np.zeros(4,bool))
        self.assertIsNone(empty['recall']); self.assertIsNone(empty['f1'])
        self.assertEqual(empty['fpr'],0)
    def test_invalid_input(self):
        with self.assertRaises(ValueError): embed(np.zeros((17,16),np.uint8))
        with self.assertRaises(ValueError): embed(np.zeros((16,16),np.uint8),0)
        with self.assertRaises(ValueError): detect(np.zeros((16,16),np.uint8),24,2026,5)

if __name__=='__main__': unittest.main()
