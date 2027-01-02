"""Post-process the private 24-image Colab rehearsal. Never select on the held-out part."""
from pathlib import Path
from collections import Counter
from hashlib import sha256
from io import BytesIO
import argparse
import json
import math
import zipfile

from PIL import Image
from cita_yolo import ROUNDS, MATERIALS
from crops import CFG, clip, match, view

POLICY = json.loads(Path(__file__).with_name('cita').joinpath('protocol.json').read_text())
if POLICY['rounds'] != [list(r) for r in ROUNDS] or any(
        POLICY[k] != CFG[k] for k in ('match_iou', 'pad_px', 'input_px')):
    raise ValueError('Inconsistent geometry or rotations')


def read_part(logs, train, part, records, sizes):
    if part in train:
        raise ValueError('Detector saw prediction part')
    name = 'det'+''.join(map(str, train))
    meta = json.loads((logs/(name+'.json')).read_text())
    if meta['train'] != list(train) or part not in meta['predict']:
        raise ValueError('Detector provenance mismatch')
    preds = json.loads((logs/f'{name}-on-{part}.json').read_text())
    if set(preds) != {i for i,r in records.items() if r['part']==part}:
        raise ValueError('Incorrect prediction IDs')
    for i,pred in preds.items():
        w,h = sizes[i]
        if pred['shape'] != [h,w]:
            raise ValueError('Prediction size mismatch')
        gt,det = {},{}
        for j,(c,x,y,u,v) in enumerate(records[i]['labels']):
            box = clip(((x-u/2)*w,(y-v/2)*h,(x+u/2)*w,(y+v/2)*h),(w,h))
            if box is None or not 0 <= c < len(MATERIALS):
                raise ValueError('Invalid label')
            gt[j] = (box, MATERIALS[c])
        for j,(x,y,r,b,score,c) in enumerate(pred['xyxy_conf_class']):
            box = clip((x,y,r,b),(w,h))
            if c != 0 or box is None or not math.isfinite(score) or not 0 <= score <= 1:
                raise ValueError('Invalid prediction')
            det[j] = (box,score)
        yield i,name,gt,det


def pairs(gt, det, threshold):
    return match({k:v[0] for k,v in gt.items()},
                 {k:v[0] for k,v in det.items() if v[1]>=threshold})


def calibrate(train):
    scores = []
    for threshold in POLICY['threshold_grid']:
        counts = Counter(status for _,_,gt,det in train
                         for status,*_ in pairs(gt,det,threshold))
        tp = counts['matched']
        scores.append(dict(threshold=threshold, matched=tp,
                           f1=2*tp/max(1,tp+sum(counts.values()))))
    best = max(scores,key=lambda s:(s['f1'],s['threshold']))
    return best['threshold'] if best['matched'] else None, scores


def process(archive, logs, out):
    if (logs/'input.sha256').read_text().strip()!=sha256(archive.read_bytes()).hexdigest():
        raise ValueError('Wrong input archive')
    if json.loads((logs/'completed.json').read_text()) != dict(smoke_only=True,runs=9):
        raise ValueError('Expected completed smoke run')
    with zipfile.ZipFile(archive) as z:
        rows = json.loads(z.read('smoke.json'))
        records = {r['id']:r for r in rows}
        if len(records)!=24 or Counter(r['part'] for r in rows)!={0:8,1:8,2:8}:
            raise ValueError('Expected 24 distinct inputs')
        if len({(r['group'],r['part']) for r in rows}) != len({r['group'] for r in rows}):
            raise ValueError('Scene leakage')
        images = {i:Image.open(BytesIO(z.read('images/%s/%s.png'%(r['part'],i)))).convert('RGB')
                  for i,r in records.items()}
    sizes = {i:im.size for i,im in images.items()}
    out.mkdir(parents=True,exist_ok=False)
    report = []
    for rnd,(a,b,t) in enumerate(ROUNDS,1):
        train = [item for x,y in ((a,b),(b,a))
                 for item in read_part(logs,(x,),y,records,sizes)]
        threshold,grid = calibrate(train)
        summary = dict(round=rnd, train_parts=[a,b],test_part=t,threshold=threshold,grid=grid)
        report.append(summary)
        if threshold is None:
            summary['status'] = 'no training matches; test not evaluated'
            continue
        test = list(read_part(logs,(a,b),t,records,sizes))
        for split,source in [('train',train),('test',test)]:
            folder = out/f'round{rnd}'/split
            folder.mkdir(parents=True)
            counts = Counter()
            with (folder/'manifest.jsonl').open('x') as manifest:
                for i,name,gt,det in source:
                    for status,g,d,overlap in pairs(gt,det,threshold):
                        counts[status]+=1
                        label = gt[g][1] if g is not None else None
                        row = dict(round=rnd,split=split,image_id=i,group_id=records[i]['group'],
                                   part=records[i]['part'],detector=name,status=status,
                                   label=label,gt_index=g,det_index=d,iou=overlap,
                                   gt_box=gt[g][0] if g is not None else None,
                                   det_box=det[d][0] if d is not None else None,
                                   det_conf=det[d][1] if d is not None else None)
                        if label and label!='other':
                            counts['material_gt']+=1
                            for kind in ('gt','det'):
                                if row[kind+'_box'] is not None:
                                    file = f'{i}-{g}-{kind}.png'
                                    view(images[i],row[kind+'_box']).save(folder/file)
                                    row[kind+'_crop']=file
                            if d is not None:
                                counts['material_matched']+=1
                        manifest.write(json.dumps(row)+'\n')
            summary[split]=dict(counts)
    (out/'report.json').write_text(json.dumps(dict(smoke_only=True,input_sha256=sha256(archive.read_bytes()).hexdigest(),policy=POLICY,rounds=report),indent=2))
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for arg in ('archive','logs','output'):
        parser.add_argument(arg,type=Path)
    args=parser.parse_args()
    for row in process(args.archive,args.logs,args.output):
        print({k:v for k,v in row.items() if k!='grid'})
