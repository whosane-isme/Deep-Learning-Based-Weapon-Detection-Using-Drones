import unittest
from tempfile import TemporaryDirectory
from pathlib import Path

from parking import SPLITS, train, render, features, predict
import numpy as np


class ParkingTest(unittest.TestCase):
    def test_split_and_replay(self):
        seeds = [n for start, count in SPLITS.values() for n in range(start, start+count)]
        self.assertEqual(len(seeds), len(set(seeds)))
        with TemporaryDirectory() as temp:
            report = train(Path(temp))
            weights = np.load(Path(temp)/"occupancy.npy",allow_pickle=False)
            scene, truth = render(SPLITS["test"][0])
            result = predict(weights, features(scene), truth.shape)
            self.assertEqual(result.shape, (3, 8))
            self.assertTrue(report["reload_verified"])
            self.assertEqual(report["test"]["occupied_predicted"],
                             report["test"]["occupied_actual"] - report["test"]["missed"] +
                             report["test"]["false_positive"])
