"""Merge the local firearm data and the Al Azhar v4 YOLO export."""
from collections import Counter
from pathlib import Path
from zipfile import ZipFile
import hashlib
import cv2
import numpy as np
import yaml
from prepare_guns import box

root = Path(__file__).resolve().parent / 'private'
old = root / 'guns'
out = root / 'guns_azhar'
splits = ('train', 'val', 'test')


def digest(raw):
    pixels = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
    if pixels is None:
        raise ValueError('Invalid JPEG')
    return hashlib.sha256(pixels).digest()


def convert(text, names):
    kept = set()
    ambiguous = False
    for line in text.splitlines():
        if not line.strip():
            continue
        idx, coords = line.split(maxsplit=1)
        cls = names[int(idx)]
        if cls in ('Pistol', 'Rifle'):
            kept.add(box('0 ' + coords, ['guns']))
        elif cls == 'armed man':
            ambiguous = True
    if not kept and (ambiguous or not text.strip()):
        return None
    return sorted(kept)


def prepare():
    seen = {digest(p.read_bytes()) for p in old.glob('*/images/*.jpg')}
    out.mkdir()
    with ZipFile(root / 'azhar4.zip') as archive:
        names = yaml.safe_load(archive.read('data.yaml'))['names']
        images = sorted(n for n in archive.namelist() if n.endswith('.jpg'))
        if len(images) != 6230:
            raise ValueError('Unexpected archive')
        for split in reversed(splits):
            for folder in ('images', 'labels'):
                (out/split/folder).mkdir(parents=True)
            stats = Counter()
            for name in images:
                if name.split('/')[0] != ('valid' if split == 'val' else split):
                    continue
                label = name.replace('/images/', '/labels/')[:-4] + '.txt'
                rows = convert(archive.read(label).decode(), names)
                if rows is None:
                    stats['ambiguous'] += 1
                    continue
                raw = archive.read(name)
                key = digest(raw)
                if key in seen:
                    stats['duplicate'] += 1
                    continue
                seen.add(key)
                stats['positive' if rows else 'background'] += 1
                stats['boxes'] += len(rows)
                (out/split/'images'/Path(name).name).write_bytes(raw)
                (out/split/'labels'/Path(label).name).write_text('\n'.join(rows))
            print(split, dict(stats), flush=True)
    for combined in (False, True):
        cfg = {'path': out.as_posix(), 'names': ['gun']}
        for split in splits:
            paths = [(p/split/'images').as_posix() for p in (old,out)]
            cfg[split] = paths if combined else paths[1]
        (out/('merged.yaml' if combined else 'data.yaml')).write_text(yaml.safe_dump(cfg))


if __name__ == '__main__':
    prepare()
