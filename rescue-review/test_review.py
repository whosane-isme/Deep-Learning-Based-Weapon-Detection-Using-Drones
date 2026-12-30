import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from evaluate import read_rows,evaluate

class ReviewTests(unittest.TestCase):
    def test_missed_and_uncertain(self):
        r=evaluate(dict(a="yes",b="yes",c="no"),dict(a="no",b="unsure",c="yes"))
        self.assertEqual((r["missed"],r["false_alerts"],r["second_review"]),(1,1,["b"]))
    def test_missing(self):
        with self.assertRaises(ValueError): evaluate({"a":"no"},{"b":"yes"})
    def test_unreadable(self):
        r=evaluate({"a":"no"},{"a":"unreadable"})
        self.assertIsNone(r["confirmed_positive_fraction"])
        self.assertIsNone(r["confirmed_negative_fraction"])
    def test_bad_rows(self):
        with TemporaryDirectory() as folder:
            p=Path(folder)/"x.csv"
            for line in ("a,yes\na,yes","a,","a,invalid"):
                p.write_text("clip_id,decision\n"+line)
                with self.assertRaises(ValueError):read_rows(p,"decision",{"yes"})
