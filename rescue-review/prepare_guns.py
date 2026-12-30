"""Prepare local YOLO11 detection data from the two Roboflow exports."""
from pathlib import Path
from collections import Counter, defaultdict
import hashlib, random, re, shutil

root = Path(__file__).resolve().parent / "private"
out = root / "guns"
splits = ["train", "val", "test"]

def box(line, classes):
    idx, *v = line.split()
    if not 0 <= int(idx) < len(classes) or classes[int(idx)] not in ("0", "Handgun", "guns"):
        raise ValueError(f"Unexpected class {idx}")
    v = list(map(float, v))
    if len(v) == 4:
        x,y,w,h = v
        xs,ys = [x-w/2,x+w/2],[y-h/2,y+h/2]
    else:
        if len(v) < 6 or len(v) % 2:
            raise ValueError(line)
        xs,ys = v[::2],v[1::2]
    if not all(-.01 <= n <= 1.01 for n in xs+ys):
        raise ValueError(line)
    l,r,t,b = max(0,min(xs)), min(1,max(xs)), max(0,min(ys)), min(1,max(ys))
    if r <= l or b <= t:
        raise ValueError(line)
    return f"0 {(l+r)/2:.8f} {(t+b)/2:.8f} {r-l:.8f} {b-t:.8f}"

def prepare():
    from PIL import Image, ImageChops, ImageStat
    import yaml
    groups = defaultdict(list)
    frames = []
    seen = set()
    for source in ("guns1","guns2"):
        folder = root/source
        classes = yaml.safe_load((folder/"data.yaml").read_text())["names"]
        paths = sorted(folder.glob("*/images/*.jpg"))
        if len(paths) != {"guns1":1773,"guns2":298}[source]:
            raise ValueError(f"Check {folder}: found {len(paths)} JPEGs")
        for p in paths:
            label = p.parent.parent/"labels"/(p.stem+".txt")
            labels = sorted(set(box(s,classes) for s in label.read_text().splitlines() if s.strip()))
            with Image.open(p) as im:
                digest = hashlib.sha256(im.tobytes()).hexdigest()
                thumb = im.convert("L").resize((32,32))
            if digest in seen:
                continue
            seen.add(digest)
            item = (p,labels)
            frame = re.match(r"mgd_custom_frame(\d+)",p.name)
            if frame:
                frames.append((int(frame[1]),thumb,item))
            else:
                key = p.name.split(".rf.")[0]
                key = re.split(r"-mp4_|_CAM|_Cam-|\d+_jpg$",key)[0]
                groups[source,key].append(item)
    # The numbered MGD frames have no clip IDs. Cut at the strongest visual
    # transitions near 70% and 85%, keeping each range contiguous.
    frames.sort(key=lambda row:row[0])
    def change(i):
        return ImageStat.Stat(ImageChops.difference(frames[i-1][1],frames[i][1])).mean[0]
    cuts = [0]
    for frac in (.7,.85):
        i = round(frac*len(frames))
        cuts.append(max(range(i-35,i+36),key=change))
    cuts.append(len(frames))
    sets = {s:[row[2] for row in frames[a:b]] for s,a,b in zip(splits,cuts,cuts[1:])}
    for source in ("guns1","guns2"):
        chunks = [v for (src,k),v in groups.items() if src==source]
        random.Random(42).shuffle(chunks)
        n = sum(map(len,chunks))
        remaining = dict(zip(splits,[.7*n,.15*n,.15*n]))
        for chunk in sorted(chunks,key=len,reverse=True):
            s = max(remaining,key=remaining.get)
            sets[s].extend(chunk)
            remaining[s] -= len(chunk)
    out.mkdir()
    for s,items in sets.items():
        for d in ("images","labels"):
            (out/s/d).mkdir(parents=True)
        print(s,len(items),sum(len(v) for _,v in items),Counter(p.parents[2].name for p,_ in items))
        for p,labels in items:
            shutil.copyfile(p,out/s/"images"/p.name)
            (out/s/"labels"/(p.stem+".txt")).write_text("\n".join(labels))
    cfg = dict(path=out.as_posix(),names=["gun"],**{s:s+"/images" for s in splits})
    (out/"data.yaml").write_text(yaml.safe_dump(cfg))

if __name__ == "__main__":
    prepare()
