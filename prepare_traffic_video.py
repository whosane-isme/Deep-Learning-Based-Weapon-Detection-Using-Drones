"""Prepare small verified ranges of UA-DETRAC. Reads local ZIP records, never extracts paths."""
import csv
import hashlib
import io
import re
import struct
import subprocess
import zlib
from pathlib import Path
from collections import defaultdict

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "runs" / "detrac"
URL = "https://huggingface.co/datasets/abhineet123/ua_detrac/resolve/main/ua_detrac_{}_set.zip"
# file, scene, split, byte offset, bytes, SHA256
PARTS = [
    ("trainfirst",63563,"train",0,13000000,"5cc4ffc56d21c273bc69405d7dff89c1df7c6b9af4d45c94b20621613064b33c"),
    ("20011",20011,"train",100671499,15000000,"2ee2c66b091c8a5f306dcadde76cf40db65ae28b27177b92586f00319716259d"),
    ("39821",39821,"train",1129291851,15000000,"a4a7f1ceac612b4af728993319da702d39693bc56c43cca92b5ab276f5427312"),
    ("40152",40152,"train",1575063810,15000000,"d8e0642fbc133d56c94bcd14d6f129ab99a8a836691d332f0ff1db3a72f4ce7f"),
    ("40752",40752,"val",3858596626,15000000,"1574e892630ee410ec4d1e27631d28ec4ba00285565e5fcc662df9be2cae70ed"),
    ("start",40905,"test",0,29000000,"997c052b4b8e61b9058241ca8aadb9d3f4b188dc7a213f4c6dd3f27b51ed3643"),
]

def records(raw):
    pos = 0
    while pos + 30 <= len(raw):
        sig, _, flags, method, _, _, crc, size, full, nl, el = struct.unpack_from("<4s5H3I2H",raw,pos)
        if sig != b"PK\x03\x04" or flags & 9 or method not in (0,8) or full > 32000000:
            raise ValueError("Unexpected ZIP record")
        name = raw[pos+30:pos+30+nl].decode().split("/")[-1]
        begin = pos+30+nl+el
        pos = begin+size
        if pos>len(raw):
            break
        if name=="annotations.csv" or re.fullmatch(r"(?:img|image)\d+\.jpg",name):
            data = raw[begin:pos]
            if method==8:
                data = zlib.decompress(data,-15)
            if len(data)!=full or zlib.crc32(data)!=crc:
                raise ValueError(name)
            yield name, data

def prepare():
    OUT.mkdir(parents=True,exist_ok=True)
    for stem,scene,split,offset,size,digest in PARTS:
        cache=ROOT/"runs"/(stem+".bin")
        if not cache.exists() or cache.stat().st_size!=size:
            url=URL.format("test" if split=="test" else "training")
            subprocess.run(["curl.exe","-fsSL","--retry","2","--max-time","150","-r",
                            f"{offset}-{offset+size-1}",url+"?scene="+str(scene),"-o",str(cache)],check=True)
        raw=cache.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=digest:
            raise ValueError("Unexpected content for "+stem)
        labels=defaultdict(list)
        ignored=defaultdict(list)
        images={}
        for name,data in records(raw):
            if name=="annotations.csv":
                for row in csv.DictReader(io.StringIO(data.decode())):
                    if row["class"]=="ignored":
                        ignored[row["filename"]].append(" ".join(row[k] for k in ("xmin","ymin","xmax","ymax")))
                        continue
                    if row["class"]!="vehicle":
                        raise ValueError(row["class"])
                    w,h=float(row["width"]),float(row["height"])
                    x,y,x2,y2=[float(row[k]) for k in ("xmin","ymin","xmax","ymax")]
                    x,y,x2,y2=max(x,0),max(y,0),min(x2,w),min(y2,h)
                    if x2>x and y2>y:
                        labels[row["filename"]].append(f"0 {(x+x2)/(2*w):.7f} {(y+y2)/(2*h):.7f} {(x2-x)/w:.7f} {(y2-y)/h:.7f}")
            else:
                images[int(re.search(r"\d+",name)[0])]=(name,data)
        chosen=range(1,301) if split=="test" else range(1,161,5)
        total=0
        for kind in ("images","labels","ignored"):
            (OUT/kind/split).mkdir(parents=True,exist_ok=True)
        for idx in chosen:
            name,data=images[idx]
            key=f"{scene}_{idx:05d}"
            (OUT/"images"/split/(key+".jpg")).write_bytes(data)
            (OUT/"labels"/split/(key+".txt")).write_text("\n".join(labels[name]),encoding="ascii")
            (OUT/"ignored"/split/(key+".txt")).write_text("\n".join(ignored[name]),encoding="ascii")
            total+=len(labels[name])
        if not total:
            raise ValueError("No matching boxes")
        print(split, scene, len(chosen), "frames", total, "vehicles across frames")
    (OUT/"traffic.yaml").write_text(f"path: '{OUT.as_posix()}'\ntrain: images/train\nval: images/val\ntest: images/test\nnames:\n  0: vehicle\n",encoding="utf8")

if __name__=="__main__":
    prepare()

