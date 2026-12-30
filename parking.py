"""Reproducible simulated parking occupancy experiment. No game or camera access."""
from pathlib import Path
import csv
import json
import os
import tempfile

import cv2
import numpy as np

OUTPUT = Path(__file__).parent / "runs" / "parking"
W, H = 40, 72
SPLITS = {"train": (100, 90), "validation": (300, 20), "test": (500, 30)}


def render(seed):
    rng = np.random.default_rng(seed)
    rand = rng.integers
    rows, cols = 3, 8
    y = (rng.random((rows, cols)) < rng.uniform(.12, .91)).astype(np.int32)
    ground = int(rand(55, 140))
    scene = np.full((H*rows, W*cols, 3), ground, np.uint8)
    for i, j in np.ndindex(y.shape):
        slot = scene[i*H:(i+1)*H, j*W:(j+1)*W]
        slot[:, :2] = 196
        slot[:2, :] = 196
        if rand(3) == 0:
            cv2.line(slot, (10, 19), (30, 19), (146, 161, 165), 3)
        if not y[i, j]:
            continue
        x, top = int(rand(5, 12)), int(rand(6, 17))
        width, length = int(rand(19, 27)), int(rand(41, 54))
        color = tuple(map(int, rng.integers(24, 236, 3)))
        cv2.rectangle(slot, (x+3, top+3), (x+width+3, top+length+3), (38, 38, 38), -1)
        cv2.rectangle(slot, (x, top), (x+width, top+length), color, -1)
        glass = int(rand(25, 95))
        for offset in (int(length*.21), int(length*.68)):
            cv2.rectangle(slot, (x+2, top+offset), (x+width-2, top+offset+6),
                          (glass+15, glass+6, glass), -1)
        for dx in (2, width-5):
            slot[top+1:top+3, x+dx:x+dx+4] = (196, 218, 236)
            slot[top+length-2:top+length, x+dx:x+dx+4] = (30, 38, 173)
    if rand(2):
        a = int(rand(0, scene.shape[1]))
        stripe = scene[:, a:a+int(rand(30, 140))]
        stripe[:] = stripe * .56
    noisy = scene.astype(float) * rng.uniform(.65, 1.14) + rng.normal(0, 5, scene.shape)
    result = cv2.GaussianBlur(noisy.clip(0, 255).astype(np.uint8), (5, 5), rng.uniform(.5, 1.7))
    return result, y


def features(scene):
    gray = cv2.cvtColor(scene, cv2.COLOR_BGR2GRAY)
    rows, cols = gray.shape[0]//H, gray.shape[1]//W
    slots = gray.reshape(rows, H, cols, W).transpose(0, 2, 1, 3).reshape(-1,H,W)
    pixels = np.array([cv2.resize(slot[3:-2,3:-2], (6,10), interpolation=cv2.INTER_AREA)
                     for slot in slots], np.float32).reshape(len(slots), -1) / 255.
    centered = pixels - pixels.mean(axis=1,keepdims=True)
    return np.column_stack([centered, centered**2, np.ones(len(pixels))])


def dataset(split):
    first, count = SPLITS[split]
    scenes = [render(seed) for seed in range(first, first+count)]
    return np.vstack([features(x) for x,_ in scenes]), np.stack([y.ravel() for _,y in scenes])


def predict(model, x, shape):
    return (x @ model >= 0.5).astype(np.int32).reshape(shape)


def score(y, prediction):
    error = np.abs(y.sum(axis=1)-prediction.sum(axis=1))
    return dict(scenes=len(y), spaces=y.size, mae=float(error.mean()),
                exact=int((error==0).sum()), occupied_actual=int(y.sum()),
                occupied_predicted=int(prediction.sum()),
                missed=int(((y==1)&(prediction==0)).sum()),
                false_positive=int(((y==0)&(prediction==1)).sum()))


def train(output=OUTPUT):

    x, y = dataset("train")
    vx, vy = dataset("validation")
    candidates = []
    for c in (0.01, 0.1, 1.0):
        penalty = np.eye(x.shape[1]) * c
        penalty[-1,-1] = 0
        model = np.linalg.solve(x.T @ x + penalty, x.T @ y.ravel())
        result = score(vy, predict(model, vx, vy.shape))
        candidates.append((result["mae"], c, model))
    _, c, winner = min(candidates)
    tx, ty = dataset("test")
    output.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=output) as temp:
        stage = Path(temp)
        path = stage / "occupancy.npy"
        np.save(path, winner, allow_pickle=False)
        loaded = np.load(path, allow_pickle=False)
        pred = predict(loaded, tx, ty.shape)
        np.testing.assert_array_equal(pred, predict(winner, tx, ty.shape))
        median = int(np.median(y.sum(axis=1)))
        report = dict(scope="Synthetic fixed grid only, no real-world validation",
                      method="Ridge classifier on simulated slot luminance, CPU", splits=SPLITS, train_spaces=y.size,
                      validation_mae={str(k):v for v,k,_ in candidates}, selected_lambda=c,
                      constant_train_median=median,
                      baseline_mae=float(np.abs(ty.sum(axis=1)-median).mean()),
                      test=score(ty, pred), reload_verified=True)
        with (stage/"counts.csv").open("w",newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["scene_seed","actual_cars","predicted_cars","absolute_error"])
            for seed,(a,b) in enumerate(zip(ty.sum(axis=1),pred.sum(axis=1)),SPLITS["test"][0]):
                writer.writerow([seed,a,b,abs(a-b)])
        (stage/"summary.json").write_text(json.dumps(report,indent=2),encoding="utf8")
        for file in stage.iterdir():
            os.replace(file,output/file.name)
    return report


if __name__ == "__main__":
    print(json.dumps(train(),indent=2))

