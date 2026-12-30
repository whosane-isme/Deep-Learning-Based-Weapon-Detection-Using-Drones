"""Offline COCO sanity check. No game commands or screen capture."""
import argparse
import hashlib
import json
from pathlib import Path

import cv2
import numpy as np

MODEL = Path(__file__).parent / "models" / "yolox.onnx"
DIGEST = "c5c2d13e59ae883e6af3b45daea64af4833a4951c92d116ec270d9ddbe998063"
CLASSES = "person bicycle car motorcycle airplane bus train truck boat traffic_light fire_hydrant stop_sign parking_meter bench".split()


def prepare_input(image):
    """Letterbox an OpenCV BGR image and emit the RGB tensor used by OpenCV Zoo."""
    height, width = image.shape[:2]
    scale = min(640 / height, 640 / width)
    view = cv2.resize(image, (max(1, int(width * scale)), max(1, int(height * scale))))
    padded = np.full((640, 640, 3), 114, dtype=np.uint8)
    padded[:view.shape[0], :view.shape[1]] = view
    return cv2.dnn.blobFromImage(padded, swapRB=True)


def load_model():
    if hashlib.sha256(MODEL.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Model does not match the OpenCV Zoo SHA-256")
    return cv2.dnn.readNetFromONNX(str(MODEL))


def inspect(image, net=None):
    if net is None:
        net = load_model()
    height, width = image.shape[:2]
    net.setInput(prepare_input(image))
    raw = net.forward().reshape(-1, 85)
    grids, sizes = [], []
    for stride in (8, 16, 32):
        n = 640 // stride
        grids.append(np.indices((n, n))[::-1].reshape(2, -1).T)
        sizes.append(np.full((n*n, 1), stride))
    strides = np.vstack(sizes)
    centers = (raw[:, :2] + np.vstack(grids)) * strides
    wh = np.exp(raw[:, 2:4]) * strides
    boxes = np.column_stack((centers - wh/2, wh))
    labels = raw[:, 5:].argmax(axis=1)
    scores = raw[:, 4] * raw[:, 5:].max(axis=1)
    counts = {}
    for i, name in enumerate(CLASSES):
        keep = (labels == i) & (scores >= 0.35)
        if keep.any():
            ids = cv2.dnn.NMSBoxes(boxes[keep].tolist(), scores[keep].tolist(), 0.35, 0.45)
            if len(ids):
                counts[name] = len(ids)
    return dict(model="OpenCV Zoo YOLOX", resolution=[width, height], counts=counts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("image", type=Path)
    args = parser.parse_args()
    frame = cv2.imdecode(np.fromfile(args.image, dtype=np.uint8), cv2.IMREAD_COLOR)
    if frame is None:
        parser.error("Unreadable image")
    print(json.dumps(inspect(frame), indent=2))
