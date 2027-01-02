"""Colab GPU rehearsal only. Withheld parts are never used for epoch selection."""
from pathlib import Path
from collections import Counter
from itertools import combinations
import hashlib
import json
import zipfile
import sys

ROUNDS = [(0,1,2), (0,2,1), (1,2,0)]
MATERIALS = ['plastic','glass','metal','paper','cardboard','other']


def jobs():
    for size in (1,2):
        for parts in combinations(range(3),size):
            yield 'det', parts, tuple(i for i in range(3) if i not in parts)
            if size == 2:
                yield 'direct', parts, tuple(i for i in range(3) if i not in parts)


def prepare(archive, root):
    with zipfile.ZipFile(archive) as z:
        rows = json.loads(z.read('smoke.json'))
        if Counter(r['part'] for r in rows) != {0:8,1:8,2:8} or len({r['id'] for r in rows}) != 24:
            raise ValueError('Expected 24 distinct rehearsal images')
        groups = {}
        for r in rows:
            i,p = r['id'],r['part']
            if not i.isdecimal() or groups.setdefault(r['group'],p) != p:
                raise ValueError('Invalid ID or scene leakage')
            for mode in ['det','direct']:
                dest = root/mode
                for kind in ['images','labels']:
                    (dest/kind/str(p)).mkdir(parents=True,exist_ok=True)
                image = f'images/{p}/{i}.png'
                (dest/image).write_bytes(z.read(image))
                lines = [' '.join(map(str,[0 if mode=='det' else c,*box])) for c,*box in r['labels']]
                (dest/f'labels/{p}/{i}.txt').write_text('\n'.join(lines)+'\n')
    for mode,parts,test in jobs():
        train = [f'images/{p}' for p in parts]
        spec = dict(path=str(root/mode),train=train,val=train,
                    names=['waste'] if mode=='det' else MATERIALS)
        (root/(mode+''.join(map(str,parts))+'.yaml')).write_text(json.dumps(spec))
    return rows


def run(root, logs, rows):
    import torch, ultralytics
    from ultralytics import YOLO
    if not torch.cuda.is_available():
        raise RuntimeError('Chọn GPU trong Runtime của Colab.')
    info = dict(mode='smoke_only', gpu=torch.cuda.get_device_name(), pytorch=torch.__version__,
                ultralytics=ultralytics.__version__, rounds=ROUNDS, python=sys.version)
    (logs/'environment.json').write_text(json.dumps(info,indent=2))
    for mode,parts,predict in jobs():
        name = mode+''.join(map(str,parts))
        print('START',name,flush=True)
        model = YOLO('yolo26m.pt')
        assert len(model.names) == 80
        spec = root/(name+'.yaml')
        meta = dict(train=parts,predict=predict,weights_sha256=hashlib.sha256(Path('yolo26m.pt').read_bytes()).hexdigest(),
                    data=json.loads(spec.read_text()))
        (logs/(name+'.json')).write_text(json.dumps(meta,indent=2))
        model.train(data=str(spec), epochs=1, imgsz=640, batch=8, nbs=8, workers=0,
                    device=0, seed=17, optimizer='SGD', momentum=.937, lr0=.01,
                    cos_lr=True, warmup_epochs=0, val=False, save=True, save_period=1,
                    project=str(logs),name=name,plots=False,amp=False)
        trained = {Path(f).stem for f in model.trainer.train_loader.dataset.im_files}
        assert trained == {r['id'] for r in rows if r['part'] in parts}
        assert (logs/name/'weights/last.pt').is_file()
        for p in predict:
            output = {}
            for result in model.predict(str(root/mode/'images'/str(p)), conf=.001, imgsz=640,
                                        device=0, stream=True, verbose=False):
                output[Path(result.path).stem] = dict(shape=result.orig_shape,
                    xyxy_conf_class=result.boxes.data.cpu().tolist())
            assert set(output) == {r['id'] for r in rows if r['part']==p}
            (logs/f'{name}-on-{p}.json').write_text(json.dumps(output))
        print('DONE',name,flush=True)
    (logs/'completed.json').write_text(json.dumps(dict(smoke_only=True,runs=9)))
