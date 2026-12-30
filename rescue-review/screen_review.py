import ctypes
import argparse
from pathlib import Path
import time
import tkinter as tk
import cv2
import mss
import numpy as np
from PIL import Image, ImageTk
from ultralytics import YOLO

user = ctypes.windll.user32
user.SetProcessDPIAware()
parser = argparse.ArgumentParser()
parser.add_argument("--run", choices=("guns11", "guns_azhar", "guns_all"), default="guns11")
args = parser.parse_args()
model = YOLO(Path(__file__).resolve().parent / "runs" / args.run / "weights/best.pt")
window = tk.Tk()
window.title(f"DroneSafe | YOLO11 - {args.run} - primary screen")
window.configure(bg="#101824")
window.attributes("-topmost", True)
window.bind("<Escape>", lambda event: window.destroy())
panel = tk.Frame(window, bg="#101824")
panel.pack(fill="x", padx=10, pady=8)
status = tk.Label(panel, text="Starting YOLO11...", bg="#101824", fg="#76edd6", font=("Segoe UI",11))
status.pack(side="left")
tk.Button(panel, text="Stop (Esc)", command=window.destroy, padx=12).pack(side="right")
view = tk.Label(window, bg="#101824", borderwidth=0)
view.pack()
with mss.MSS() as capture:
    screen = next((s for s in capture.monitors[1:] if s["left"]==s["top"]==0), capture.monitors[1])
    w = min(800, screen["width"]//2)
    h = round(w * screen["height"]/screen["width"])
    window.geometry(f"+{screen['width']-w-32}+48")
    window.update()
    hwnd = user.GetAncestor(window.winfo_id(), 2)
    excluded = user.SetWindowDisplayAffinity(hwnd, 0x11)
    print("preview excluded:", excluded, flush=True)
    start = time.monotonic()
    count = 0

    def refresh():
        global start, count
        frame = np.ascontiguousarray(np.asarray(capture.grab(screen))[:,:,:3])
        if not excluded:
            x,y = window.winfo_rootx(),window.winfo_rooty()
            frame[max(0,y-40):max(0,y+h+60),max(0,x-10):max(0,x+w+10)] = 0
        result = model.predict(frame, device=0, imgsz=640, conf=0.35, verbose=False)[0]
        preview = cv2.resize(result.plot(line_width=3), (w,h), interpolation=cv2.INTER_AREA)
        photo = ImageTk.PhotoImage(Image.fromarray(cv2.cvtColor(preview,cv2.COLOR_BGR2RGB)))
        view.configure(image=photo)
        view.image = photo
        count += 1
        if count == 1 and status.cget("text").startswith("Starting"):
            print("frames displayed:",count,flush=True)
        now = time.monotonic()
        if now-start >= 1:
            status.configure(text=f"LIVE  |  YOLO11n  |  {count/(now-start):.1f} fps  |  threshold 35%")
            count,start = 0,now
        window.after(40,refresh)

    window.after(50,refresh)
    window.mainloop()

