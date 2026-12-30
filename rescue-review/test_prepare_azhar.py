import unittest
from prepare_azhar import convert


class ExportLabels(unittest.TestCase):
    names = ['Pistol','Rifle','armed man','face','Knife']

    def test_targets_only(self):
        rows = convert('0 .3 .4 .1 .2\n1 .2 .5 .3 .1\n3 .1 .1 .1 .1', self.names)
        self.assertEqual(len(rows), 2)
        self.assertTrue(all(r.startswith('0 ') for r in rows))

    def test_unconfirmed(self):
        self.assertIsNone(convert('2 .5 .5 .3 .3', self.names))
        self.assertIsNone(convert('', self.names))

    def test_background(self):
        self.assertEqual(convert('4 .3 .3 .2 .2', self.names), [])
