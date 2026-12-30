"""Fine-tune the existing detector, keeping the original checkpoint untouched."""
from pathlib import Path
import json
from ultralytics import YOLO

root = Path(__file__).resolve().parent
original = root/'runs/guns11/weights/best.pt'
extra = root/'private/guns_azhar'
old = root/'private/guns/data.yaml'


def evaluate(run, weights, data, split, name):
    result = YOLO(weights).val(data=str(data), split=split, imgsz=640, device=0,
                               batch=16, workers=0, project=str(run), name=name, plots=True)
    (run/(name+'.json')).write_text(json.dumps(result.results_dict, indent=2))


if __name__ == '__main__':
    model = YOLO(original)
    model.train(data=str(extra/'merged.yaml'), epochs=20, imgsz=640, batch=32,
                device=0, workers=4, optimizer='AdamW', lr0=0.0007,
                warmup_epochs=1, patience=6, close_mosaic=4, seed=42,
                project=str(root/'runs'), name='guns_azhar', plots=True)
    run = Path(model.trainer.save_dir)
    for title, weights in [('before',original),('after',run/'weights/best.pt')]:
        for domain, data in [('original',old), ('azhar',extra/'data.yaml')]:
            evaluate(run, weights, data, 'test', title+'_'+domain)
