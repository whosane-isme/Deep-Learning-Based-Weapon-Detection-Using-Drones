import unittest
import numpy as np
from vision import prepare_input


class InputTest(unittest.TestCase):
    def test_bgr_to_rgb_and_padding(self):
        image = np.full((2, 4, 3), [5, 17, 230], dtype=np.uint8)
        tensor = prepare_input(image)
        self.assertEqual(tensor.shape, (1, 3, 640, 640))
        np.testing.assert_array_equal(tensor[0, :, 319, 10], [230, 17, 5])
        np.testing.assert_array_equal(tensor[0, :, 320, 10], [114, 114, 114])
