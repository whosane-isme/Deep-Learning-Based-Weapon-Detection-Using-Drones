"""Deduplicate the two later exports by source name and decoded pixels."""
from collections import Counter
from pathlib import Path
from zipfile import ZipFile
import yaml
from prepare_azhar import root, digest, splits, box

base = [root/'guns',root/'guns_azhar']
out = root/'guns_extra'


def source_id(name):
    return Path(name).name.split('.rf.')[0].lower()


def build():
    ids, pixels = set(), set()
    for folder in base:
        for p in folder.glob('*/images/*.jpg'):
            pixels.add(digest(p.read_bytes()))
            ids.add(source_id(p))
    out.mkdir()
    for split in splits:
        for sub in ('images','labels'):
            (out/split/sub).mkdir(parents=True)
    with ZipFile(root/'threat2.zip') as threat, ZipFile(root/'udg3.zip') as udg:
        archives = {'threat':threat, 'udg':udg}
        classes = {k:yaml.safe_load(z.read('data.yaml'))['names'] for k,z in archives.items()}
        for split in reversed(splits):
            prefix = ('valid' if split=='val' else split)+'/images/'
            for src,archive in archives.items():
                stats = Counter()
                for n in sorted(archive.namelist()):
                    if not n.startswith(prefix) or not n.endswith('.jpg'):
                        continue
                    key = source_id(n)
                    if key in ids:
                        stats['repeated_id'] += 1
                        continue
                    label = n.replace('/images/','/labels/')[:-4]+'.txt'
                    labels = set()
                    for line in archive.read(label).decode().splitlines():
                        if not line.strip():
                            continue
                        c,coords = line.split(maxsplit=1)
                        if classes[src][int(c)] in ('Rifle','Handgun','Shotgun'):
                            try:
                                labels.add(box('0 '+coords,['guns']))
                            except ValueError:
                                stats['bad_box'] += 1
                    if not labels:
                        stats['no_target'] += 1
                        continue
                    raw = archive.read(n)
                    h = digest(raw)
                    if h in pixels:
                        stats['duplicate_pixels'] += 1
                        continue
                    pixels.add(h)
                    ids.add(key)
                    stats['images'] += 1
                    stats['boxes'] += len(labels)
                    stem = src+'_'+Path(n).stem
                    (out/split/'images'/(stem+'.jpg')).write_bytes(raw)
                    (out/split/'labels'/(stem+'.txt')).write_text('\n'.join(sorted(labels)))
                print(split,src,dict(stats),flush=True)
    for name,folders in [('data',[out]),('merged',base+[out])]:
        cfg = dict(path=out.as_posix(),names=['gun'])
        for split in splits:
            cfg[split] = [(f/split/'images').as_posix() for f in folders]
        (out/(name+'.yaml')).write_text(yaml.safe_dump(cfg))


if __name__ == '__main__':
    build()
