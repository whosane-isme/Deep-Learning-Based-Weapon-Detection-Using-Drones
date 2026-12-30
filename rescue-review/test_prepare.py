import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from prepare import prepare


class PrepareTests(unittest.TestCase):
    def test_copies_stay_together_and_classes_merge(self):
        with TemporaryDirectory() as folder:
            source, out = Path(folder, "export"), Path(folder, "out")
            (source / "train" / "images").mkdir(parents=True)
            (source / "train" / "labels").mkdir()
            for i in range(100):
                for copy in "ab":
                    stem = f"gss{i}_jpg.rf.{copy}"
                    (source / "train" / "images" / f"{stem}.jpg").write_bytes(b"x")
                    (source / "train" / "labels" / f"{stem}.txt").write_text("3 .5 .5 .1 .1\n")
            prepare(source, out, block=5)
            seen = {s: {p.name.split(".rf.")[0] for p in (out / s / "images").iterdir()}
                    for s in ("train", "val", "test")}
            self.assertEqual(sum(map(len, seen.values())), 100)
            self.assertEqual(len(set().union(*seen.values())), 100)
            self.assertTrue(all(p.read_text() == "0 .5 .5 .1 .1"
                                for p in out.rglob("labels/*.txt")))


if __name__ == "__main__":
    unittest.main()
