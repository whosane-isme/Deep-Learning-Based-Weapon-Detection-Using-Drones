"""Compare detectors at the fixed threshold used by screen_review.py."""
from pathlib import Path
import json
import numpy as np
from ultralytics import YOLO

root = Path(__file__).resolve().parent


def corners(x, y, w, h):
    return np.array([x-w/2, y-h/2, x+w/2, y+h/2])


def matches(boxes, targets):
    # Predictions in descending confidence order; match each target at most once.
    count = 0
    remaining = list(targets)
    for b in boxes:
        if not remaining:
            break
        t = np.array(remaining)
        inter = np.maximum(0, np.minimum(b[2:], t[:,2:])-np.maximum(b[:2], t[:,:2])).prod(1)
        union = np.prod(b[2:]-b[:2]) + (t[:,2:]-t[:,:2]).prod(1) - inter
        iou = inter / union
        if iou.max() >= .5:
            remaining.pop(int(iou.argmax()))
            count += 1
    return count


def measure(model, directory):
    tp = fp = fn = empty = alerts = images = 0
    for result in model.predict(source=str(directory/'images'), stream=True,
                                conf=.35, imgsz=640, device=0, verbose=False, batch=16):
        images += 1
        lines = (directory/'labels'/(Path(result.path).stem+'.txt')).read_text().splitlines()
        targets = [corners(*map(float,line.split()[1:])) for line in lines if line.strip()]
        boxes = result.boxes.xyxyn.cpu().numpy()
        hits = matches(boxes, targets)
        tp += hits
        fp += len(boxes)-hits
        fn += len(targets)-hits
        if not targets:
            empty += 1
            alerts += int(len(boxes)>0)
    return dict(images=images, tp=tp, fp=fp, fn=fn, empty=empty, alerts=alerts,
                precision=tp/max(tp+fp,1),recall=tp/max(tp+fn,1))


if __name__ == '__main__':
    scores = {}
    for run in ['guns11','guns_azhar','guns_all']:
        model = YOLO(root/'runs'/run/'weights/best.pt')
        scores[run] = {}
        for data in ['guns','guns_azhar','guns_extra']:
            scores[run][data] = measure(model, root/'private'/data/'test')
            print(run,data,scores[run][data],flush=True)
    (root/'runs/guns_all/screen_threshold.json').write_text(json.dumps(scores,indent=2))
