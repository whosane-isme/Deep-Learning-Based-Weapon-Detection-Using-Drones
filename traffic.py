"""Unattended local smoke test of COCO car counts. No game or network service needed."""
import csv
import hashlib
import json
import os
import subprocess
import tempfile
import sys
from pathlib import Path
from zipfile import ZipFile

import cv2
import numpy as np
from vision import DIGEST, MODEL, inspect, load_model

OUT = Path(__file__).parent / "runs" / "traffic"
DATA = OUT / "coco128.zip"
DATA_SHA = "61e5e3028863d8ffc3b81d6a514603954889f0edd5e4b44c4ce60b2da99aeb8e"


def fetch(path, url, checksum):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and hashlib.sha256(path.read_bytes()).hexdigest() == checksum:
        return
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        file = Path(tmp) / "download"
        subprocess.run(["curl.exe", "-fsSL", "--retry", "2", "--max-time", "180",
                        "--proto", "=https", url, "-o", str(file)], check=True)
        if hashlib.sha256(file.read_bytes()).hexdigest() != checksum:
            raise ValueError(f"Unexpected download for {path.name}")
        os.replace(file, path)


def metrics(rows):
    if not rows:
        return {"images": 0, "mae": None}
    return {"images": len(rows),
            "actual": sum(row["actual_cars"] for row in rows),
            "predicted": sum(row["predicted_cars"] for row in rows),
            "mae": round(sum(row["absolute_error"] for row in rows) / len(rows), 4),
            "exact": sum(row["absolute_error"] == 0 for row in rows)}


def evaluate(archive, net):
    names = set(archive.namelist())
    rows, skipped = [], []
    for name in sorted(names):
        if not name.startswith("coco128/images/train2017/") or not name.endswith(".jpg"):
            continue
        key = Path(name).stem
        label = f"coco128/labels/train2017/{key}.txt"
        if label not in names:
            skipped.append(key)
            continue
        cars = [line.split() for line in archive.read(label).splitlines()
                if line.strip() and line.split()[0] == b"2"]
        actual = len(cars)
        frame = cv2.imdecode(np.frombuffer(archive.read(name), np.uint8), cv2.IMREAD_COLOR)
        if frame is None:
            raise ValueError(f"Cannot decode {name}")
        predicted = inspect(frame, net)["counts"].get("car", 0)
        h, w = frame.shape[:2]
        small = sum(min(float(box[3])*w, float(box[4])*h) < 15 for box in cars)
        rows.append(dict(image_id=key, location_id="", actual_cars=actual, short_side_under_15px=small,
                         predicted_cars=predicted, absolute_error=abs(predicted-actual)))
    if not rows:
        raise ValueError("No labelled images")
    return rows, skipped


def main():
    fetch(DATA, "https://github.com/ultralytics/assets/releases/download/v0.0.0/coco128.zip", DATA_SHA)
    fetch(MODEL, "https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/object_detection_yolox/object_detection_yolox_2022nov.onnx", DIGEST)
    with ZipFile(DATA) as archive:
        rows, skipped = evaluate(archive, load_model())
    report = dict(dataset="COCO128 train2017", model="YOLOX-S", model_sha256=DIGEST,
                  all=metrics(rows), with_cars=metrics([r for r in rows if r["actual_cars"]]),
                  without_cars=metrics([r for r in rows if not r["actual_cars"]]),
                  short_side_under_15px=sum(r["short_side_under_15px"] for r in rows),
                  missing_labels=skipped, training="skipped: no independent location split, possible pretraining overlap")
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        csv_path = Path(tmp) / "baseline.csv"
        with csv_path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0])
            writer.writeheader()
            writer.writerows(rows)
        summary = Path(tmp) / "summary.json"
        summary.write_text(json.dumps(report, indent=2), encoding="utf-8")
        for file in (csv_path, summary):
            os.replace(file, OUT / file.name)
    if "--train-parking" in sys.argv:
        from parking import train
        report = {"coco_smoke_test":report, "synthetic_parking":train()}
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
