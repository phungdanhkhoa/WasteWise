"""Prepare paired A–E draws from the exact PNGs used for a CITA rehearsal."""
import argparse
from collections import Counter
import gzip
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import zipfile
from PIL import Image

from cita_background import candidate, training_pool
from cita_crops import POLICY
from cita_yolo import ROUNDS, MATERIALS
from crops import draws, clip, BG, CLASSES, iou, size_band


def load(archive):
    images, targets, backgrounds, groups = {}, [], [], {}
    with zipfile.ZipFile(archive) as z:
        for r in json.loads(z.read('smoke.json')):
            k,p,g = r['id'], r['part'], r['group']
            if not k.isdecimal() or k in images or p not in range(3) or groups.setdefault(g,p)!=p:
                raise ValueError('Invalid image or split group')
            image = Image.open(BytesIO(z.read(f'images/{p}/{k}.png'))).convert('RGB')
            images[k] = image
            w,h = image.size
            base = dict(image_id=k,part=p,group_id=g,size=image.size)
            boxes = []
            for j,(c,x,y,u,v) in enumerate(r['labels']):
                box=clip(((x-u/2)*w,(y-v/2)*h,(x+u/2)*w,(y+v/2)*h),image.size)
                if box is None or not 0<=c<len(MATERIALS):
                    raise ValueError('Invalid box or category')
                boxes.append(box)
                if c<5:
                    targets.append(dict(base,gt_box=box,object_id=j,label=MATERIALS[c]))
            bg = candidate(k,image.size,boxes)
            if bg:
                backgrounds.append(dict(base,gt_box=bg,object_id='bg_'+k,label=BG,
                                        source_type='random_window',review_status='geometry_only'))
    if len(images)!=24:
        raise ValueError('Expected 24 PNGs')
    return images,targets,backgrounds


def paired(path, rnd, gt):
    a,b,t=ROUNDS[rnd-1]
    expected={(r['image_id'],r['object_id']):r for r in gt}
    matched=[]
    seen=set()
    with path.open() as f:
        for line in f:
            r=json.loads(line)
            p=r['part']
            if (r['round']!=rnd or r['split']!='train' or p not in (a,b)
                    or r['detector']!='det'+str(b if p==a else a)):
                raise ValueError('Invalid training prediction route')
            if r['label'] not in CLASSES:
                continue
            key=(r['image_id'],r['gt_index'])
            ref=expected.pop(key,None)
            if (not ref or ref['label']!=r['label'] or ref['part']!=p or
                ref['group_id']!=r['group_id'] or tuple(r['gt_box'])!=ref['gt_box']):
                raise ValueError('Ground truth mismatch')
            if r['status']=='missed':
                continue
            proposal=(r['image_id'],r['det_index'])
            if (r['status']!='matched' or proposal in seen or r['det_index'] is None
                or iou(ref['gt_box'],r['det_box'])<POLICY['match_iou']):
                raise ValueError('Invalid or repeated detection')
            seen.add(proposal)
            matched.append(dict(ref,det_box=r['det_box'],fold=p,held_out_fold=p,status='matched'))
    if expected:
        raise ValueError('Incomplete ground truth')
    return matched


def stream(rows,bg,seed,baseline,steps):
    budget='baseline_updates' if baseline else 'continuation_updates'
    if not 1<=steps<=POLICY[budget]:
        raise ValueError('Invalid update count')
    missing=set(CLASSES)-{r['label'] for r in rows}
    if missing:
        raise ValueError('Missing training materials: '+', '.join(sorted(missing)))
    return draws(rows,bg,seed,baseline=baseline,rehearsal=dict(POLICY,**{budget:steps}))


def prepare(archive, output, crops=None, steps=2):
    digest=sha256(archive.read_bytes()).hexdigest()
    if crops:
        report=json.loads((crops/'report.json').read_text())
        if report.get('input_sha256')!=digest or report.get('smoke_only') is not True:
            raise ValueError('Wrong detector input')
    images,targets,backgrounds=load(archive)
    plans=[]
    for rnd,(a,b,t) in enumerate(ROUNDS,1):
        gt=[dict(r,split='train') for r in training_pool(targets,rnd)]
        bg=[dict(r,split='train') for r in training_pool(backgrounds,rnd)]
        test_ids={r['image_id'] for r in targets if r['part']==t}
        if any(r['image_id'] in test_ids for r in gt+bg):
            raise ValueError('Test image used for training')
        modes=[('A',gt)]
        if crops:
            modes.append(('BCDE',paired(crops/f'round{rnd}/train/manifest.jsonl',rnd,gt)))
        for name,rows in modes:
            for seed in POLICY['classifier_seeds']:
                batch=list(stream(rows,bg,seed,name=='A',steps))
                plans.append((f'r{rnd}-{seed}-{name}',batch))
    output.mkdir(parents=True,exist_ok=False)
    summary=dict(smoke_only=True,background_review='geometry_only',input_sha256=digest,
                 parts=[],schedules={})
    for p in range(3):
        rows=[r for r in targets if r['part']==p]
        summary['parts'].append(dict(part=p,counts=dict(Counter(r['label'] for r in rows)),
            bg=sum(r['part']==p for r in backgrounds),
            groups_by_band=[len({r['group_id'] for r in rows if size_band(r)==s}) for s in range(3)]))
    for name,batch in plans:
        payload=''.join(json.dumps(r,allow_nan=False)+'\n' for r in batch).encode()
        (output/(name+'.jsonl.gz')).write_bytes(gzip.compress(payload,mtime=0))
        summary['schedules'][name]=dict(slots=len(batch),replacements=sum(x['replace'] for x in batch),
            backgrounds=sum(x['label']==BG for x in batch),sha256=sha256(payload).hexdigest())
    (output/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    return summary


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--crops',type=Path,help='Run BCDE only with cross-predicted train crops')
    parser.add_argument('--steps',type=int,default=2)
    args=parser.parse_args()
    result=prepare(args.archive,args.output,args.crops,args.steps)
    print(result['parts'],len(result['schedules']),'schedules, no model fitting')

