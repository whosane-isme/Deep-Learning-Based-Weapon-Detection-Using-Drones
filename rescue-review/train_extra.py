"""Continue from the best Al Azhar run on the five combined sources."""
from train_azhar import root, extra, original, old, evaluate
from ultralytics import YOLO

if __name__ == '__main__':
    additions = root/'private/guns_extra'
    previous = root/'runs/guns_azhar/weights/best.pt'
    model = YOLO(previous)
    model.train(data=str(additions/'merged.yaml'), epochs=10, imgsz=640, batch=32,
                device=0, workers=4, optimizer='AdamW', lr0=0.00035, warmup_epochs=1,
                patience=4, close_mosaic=3, seed=42, project=str(root/'runs'),
                name='guns_all', plots=True)
    run = model.trainer.save_dir
    for domain, data in [('original',old), ('azhar',extra/'data.yaml'), ('extra',additions/'data.yaml')]:
        evaluate(run,run/'weights/best.pt',data,'test','after_'+domain)
    evaluate(run,original,additions/'data.yaml','test','before_extra')
