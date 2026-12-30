import unittest
from prepare_guns import box

class DetectionLabels(unittest.TestCase):
    def test_detection_classes(self):
        for idx in (0,1):
            result = box(f"{idx} 0.5 0.5 0.25 0.25", ["0","Handgun"])
            self.assertEqual(list(map(float,result.split())),[0,.5,.5,.25,.25])

    def test_polygon_bounds(self):
        result = box("0 .1 .3 .5 .2 .3 .8", ["guns"])
        self.assertEqual(list(map(float,result.split())),[0,.3,.5,.4,.6])

    def test_invalid_geometry(self):
        with self.assertRaises(ValueError):
            box("0 .2 .3 0 .5", ["guns"])
