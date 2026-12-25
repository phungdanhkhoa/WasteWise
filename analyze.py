"""Analyze exported predictions without access to models, pixels or training data."""
import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
from crops import CFG, CLASSES, clip, match, padded
from metrics import evaluate, system_ap50


def load(path):
    with path.open() as f:
        for line in f:
            if line.strip():
                yield json.loads(line)


def unique(rows, key):
    result={}
    for r in rows:
        if r[key] in result:
            raise ValueError(f'Duplicate {key}')
        result[r[key]]=r
    return result


def align(scenes, split):
    """Scenes must include all GT, even if the detector returned no boxes."""
    ledger,gt,stream={},{},{}
    by_image=unique(scenes,'image_id')
    for image_id,scene in by_image.items():
        if scene['split']!=split or not scene['group_id'] or not scene['source']:
            raise ValueError('Missing source/group or wrong split')
        if split=='test' and scene['policy']!='approved_test':
            raise ValueError('Development data cannot serve as test')
        meta={k:scene[k] for k in ['image_id','group_id','source','split']}
        objects=unique(scene['objects'],'object_id')
        proposals=unique(scene['proposals'],'proposal_id')
        active={}
        ignored=[]
        for k,r in objects.items():
            b=r['gt_box']
            if clip(b,scene['size'])!=tuple(b):
                raise ValueError('GT outside frame')
            gt[image_id,k]=dict(**meta,object_id=k,gt_box=b,label=r['label'])
            if r['label'] in CLASSES:
                active[k]=b
            elif r['label']=='ignore':
                ignored.append(b)
            else:
                raise ValueError('Unknown label')
        filtered={}
        for k,r in proposals.items():
            box=r['det_box']
            if clip(box,scene['size'])!=tuple(box) or not 0<=r['det_conf']<=1:
                raise ValueError('Invalid proposal')
            if r['det_conf']>=CFG['confidence']:
                filtered[k]=box
            if type(r.get('verified_fp',False)) is not bool:
                raise ValueError('Expected boolean review flag')
            stream[image_id,k]=dict(**meta,proposal_id=k,det_box=box,det_conf=r['det_conf'],
                status='below_threshold',verified_fp=r.get('verified_fp',False))
        for status,g,d,t in match(active,filtered,ignored):
            row=dict(**meta,status=status,object_id=g,proposal_id=d,iou=t,
                     label=objects[g]['label'] if g is not None else None,
                     gt_box=active.get(g),det_box=filtered.get(d),
                     det_conf=proposals[d]['det_conf'] if d is not None else None)
            if d is not None:
                stream[image_id,d]['status']=status
            ledger[image_id,g,d]=row
    if not by_image:
        raise ValueError('Missing scenes')
    return by_image,ledger,gt,stream


def run(scenes, predictions, split, seeds, repeats):
    images,ledger,gt,stream=align(scenes,split)
    matched={(im,d):r for (im,g,d),r in ledger.items() if r['status']=='matched'}
    index_gt={(im,r['object_id']):r for (im,_),r in matched.items()}
    streams=defaultdict(dict)
    paired=[]
    exports=[]
    for p in predictions:
        im=p['image_id']
        base={k:p[k] for k in ['arm','seed','prediction','probabilities','view']}
        if p['arm'] not in 'ABCDE' or len(p['arm'])!=1 or p['seed'] not in seeds:
            raise ValueError('Unplanned run')
        if p['view']=='GT':
            r=index_gt[im,p['object_id']]
            box=r['gt_box']
        elif p['view']=='DET':
            key=im,p['proposal_id']
            run_stream=streams[p['arm'],p['seed']]
            if key in run_stream:
                raise ValueError('Repeated detection')
            run_stream[key]={**stream[key],**base}
            r=matched.get(key,stream[key])
            box=r['det_box']
        else:
            raise ValueError('Invalid view')
        record={**r,**base,'padded_box':padded(box,images[im]['size'])}
        for k in ['gt_box','det_box','proposal_id','object_id','label','det_conf','iou']:
            record.setdefault(k,None)
        exports.append(record)
        if r['status']=='matched':
            paired.append(record)
    system={}
    for a in 'ABCDE':
        system[a]={}
        for s in seeds:
            proposals=streams[a,s]
            if proposals.keys()!=stream.keys():
                raise ValueError('Low-confidence prediction missing')
            system[a][s]=system_ap50(list(gt.values()),proposals.values())
    result=evaluate(paired,seeds,repeats)
    result.update(split=split,system=system,images=len(images),
        status_counts=dict(Counter(r['status'] for r in ledger.values())),
        missed_by_source_class=dict(Counter(f"{r['source']} / {r['label']}"
             for r in ledger.values() if r['status']=='missed')))
    return result,exports,list(ledger.values())


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('scenes',type=Path)
    parser.add_argument('predictions',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--split',choices=['synthetic','validation','test'],required=True)
    parser.add_argument('--seeds',choices=[3,5],type=int,default=5)
    args=parser.parse_args()
    report,crops,ledger=run(load(args.scenes),load(args.predictions),args.split,
                           CFG['classifier_seeds'][:args.seeds],CFG['bootstrap_replicates'])
    args.output.mkdir(parents=True,exist_ok=False)
    for name,records in [('crops',crops),('ledger',ledger)]:
        with (args.output/f'{name}.jsonl').open('w') as f:
            for r in records:
                print(json.dumps(r,allow_nan=False),file=f)
    (args.output/'metrics.json').write_text(json.dumps(report,indent=2,allow_nan=False))
