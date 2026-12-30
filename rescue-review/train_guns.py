from pathlib import Path
import json
from ultralytics import YOLO

root = Path(__file__).resolve().parent
data = root/"private/guns/data.yaml"

if __name__ == "__main__":
    model = YOLO(root/"private/yolo11n.pt")
    model.train(data=str(data), epochs=15, imgsz=640, batch=16, device=0,
                workers=4, cache="ram", project=str(root/"runs"), name="guns11",
                close_mosaic=3, seed=42, patience=6, plots=True)
    run = Path(model.trainer.save_dir)
    best = YOLO(run/"weights/best.pt")
    metrics = best.val(data=str(data), split="test", imgsz=640, device=0, workers=2,
                       project=str(run), name="test", plots=True)
    (run/"test_metrics.json").write_text(json.dumps(metrics.results_dict, indent=2))
