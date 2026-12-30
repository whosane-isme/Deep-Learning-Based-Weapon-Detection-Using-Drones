"""Re-split a YOLO export into train/val/test by frame blocks, one class: person."""
import random
import re
import shutil
import sys
from pathlib import Path

IMAGE_TYPES = {".jpg", ".jpeg", ".png"}


def frame_key(stem):
    return [int(p) if p.isdigit() else p for p in re.split(r"(\d+)", stem)]


def prepare(source, out, block=50, seed=0):
    source, out = Path(source), Path(out)
    if out.exists():
        raise SystemExit(f"{out} already exists; delete it or choose another folder")
    frames = {}
    for image in source.rglob("*"):
        if image.suffix.lower() in IMAGE_TYPES and image.parent.name == "images":
            # Roboflow names copies "<original>.rf.<hash>"; keep copies together.
            frames.setdefault(image.stem.split(".rf.")[0], []).append(image)
    if not frames:
        raise SystemExit(f"No images found in any 'images' folder under {source}")

    # shortcut: neighbouring file names stand in for scenes; if names are not
    # in filming order, group by flight or video by hand instead.
    names = sorted(frames, key=frame_key)
    blocks = [names[i:i + block] for i in range(0, len(names), block)]
    random.Random(seed).shuffle(blocks)
    if len(blocks) < 7:
        raise SystemExit("Too few blocks for a split; use a smaller --block number")
    val_end = test_end = round(len(blocks) * 0.15)
    test_end += val_end
    splits = {"val": blocks[:val_end], "test": blocks[val_end:test_end],
              "train": blocks[test_end:]}

    unlabelled = 0
    for split, chosen in splits.items():
        (out / split / "images").mkdir(parents=True)
        (out / split / "labels").mkdir(parents=True)
        count = 0
        for name in (n for b in chosen for n in b):
            for image in frames[name]:
                label = image.parent.parent / "labels" / (image.stem + ".txt")
                lines = []
                if label.exists():
                    lines = [" ".join(["0", *row.split()[1:]])
                             for row in label.read_text().splitlines() if row.strip()]
                else:
                    unlabelled += 1
                shutil.copy2(image, out / split / "images" / image.name)
                (out / split / "labels" / (image.stem + ".txt")).write_text("\n".join(lines))
                count += 1
        print(f"{split}: {count} images")
    print(f"images without a label file (treated as no person): {unlabelled}")
    (out / "data.yaml").write_text(
        f"path: '{out.resolve().as_posix()}'\ntrain: train/images\n"
        "val: val/images\ntest: test/images\nnames:\n  0: person\n", encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4):
        raise SystemExit("usage: python prepare.py <export_folder> <out_folder> [block_size]")
    prepare(sys.argv[1], sys.argv[2], *(int(a) for a in sys.argv[3:]))
