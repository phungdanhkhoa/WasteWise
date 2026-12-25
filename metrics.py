"""Paired classification analysis. No scores are inferred from rounded paper tables."""
import json
import math
import statistics
from collections import defaultdict
from pathlib import Path

import numpy as np
from crops import CFG, CLASSES, BG, area, iou

LABELS = [*CLASSES, BG]
K = len(CLASSES)
ARMS = 'ABCDE'
VIEWS = ('GT','DET')


def predicted(row):
    p = row['probabilities']
    if (len(p) != K+1 or any(not 0 <= v <= 1 for v in p)
            or not math.isclose(sum(p),1,abs_tol=1e-5)):
        raise ValueError('Invalid probabilities')
    winner = LABELS[p.index(max(p))]
    if winner != row['prediction']:
        raise ValueError('Prediction does not match probabilities')
    return winner


def paired(rows, seeds):
    """Build aligned group confusion tensors. Never silently intersect arm samples."""
    if list(seeds) not in [CFG['classifier_seeds'], CFG['classifier_seeds'][:3]]:
        raise ValueError('Seed plan is not registered')
    buckets = {(a,s,v):{} for a in ARMS for s in seeds for v in VIEWS}
    image_meta = {}
    gt_meta = {}
    proposals = {}
    splits = set()
    for r in rows:
        if r['status'] != 'matched' or r['label'] not in CLASSES:
            raise ValueError('Only matched objects in paired analysis')
        key = r['image_id'],r['object_id']
        splits.add(r['split'])
        meta = (r['group_id'],r['source'],r['split'])
        if image_meta.setdefault(key[0],meta)!=meta:
            raise ValueError('Inconsistent image grouping')
        pk = r['image_id'],r['proposal_id']
        if proposals.setdefault(pk,key)!=key:
            raise ValueError('Proposal reused')
        overlap = iou(r['gt_box'],r['det_box'])
        if (overlap<CFG['match_iou'] or not math.isclose(overlap,r['iou'],abs_tol=1e-6)
                or not CFG['confidence']<=r['det_conf']<=1):
            raise ValueError('Invalid match')
        shared = (r['label'],r['gt_box'],r['det_box'],pk,r['det_conf'])
        if gt_meta.setdefault(key,shared)!=shared:
            raise ValueError('Different target or box across arms')
        bucket = buckets.get((r['arm'],r['seed'],r['view']))
        if bucket is None or key in bucket:
            raise ValueError('Unexpected or repeated prediction')
        bucket[key] = (CLASSES.index(r['label']),LABELS.index(predicted(r)),overlap)
    if len(splits)!=1 or not gt_meta:
        raise ValueError('Need one nonempty evaluation split')
    groups = {g:i for i,g in enumerate(sorted({m[0] for m in image_meta.values()}))}
    counts = np.zeros((len(groups),len(seeds),len(ARMS),2,3,K,K+1),np.int64)
    for (a,s,v),bucket in buckets.items():
        if bucket.keys()!=gt_meta.keys():
            raise ValueError(f'Missing paired samples for {a}, seed {s}, {v}')
        for key,(y,p,t) in bucket.items():
            g=groups[image_meta[key[0]][0]]
            band=0 if t<0.70 else (1 if t<0.85 else 2)
            counts[g,seeds.index(s),ARMS.index(a),VIEWS.index(v),band,y,p]+=1
    return counts


def scores(cm):
    truth=cm.sum(axis=-1)
    guess=cm.sum(axis=-2)[...,:K]
    correct=np.diagonal(cm,axis1=-2,axis2=-1)
    with np.errstate(invalid='ignore',divide='ignore'):
        accuracy=correct.sum(axis=-1)/truth.sum(axis=-1)
        f1=2*correct/(truth+guess)
        macro=np.where((truth>0).all(axis=-1),f1.mean(axis=-1),np.nan)
        return accuracy,macro,correct/guess,correct/truth,np.where(truth>0,f1,np.nan)


def finite(v):
    return float(v) if math.isfinite(v) else None


def describe(cm):
    accuracy,macro,precision,recall,f1=scores(cm)
    return dict(n=int(cm.sum()),accuracy=finite(accuracy),macro_f1=finite(macro),
                confusion=cm.tolist(),classes={c:dict(n=int(cm[j].sum()),
                precision=finite(precision[j]),recall=finite(recall[j]),f1=finite(f1[j]))
                for j,c in enumerate(CLASSES)})


def contrasts(cm):
    # Last five axes are seed, arm, view, truth and prediction.
    acc,f1,*_=scores(cm)
    return {'C-B_DET_macro_f1':f1[...,2,1]-f1[...,1,1],
            'C-D_DET_macro_f1':f1[...,2,1]-f1[...,3,1],
            'C-E_DET_macro_f1':f1[...,2,1]-f1[...,4,1],
            'B-A_DET_macro_f1':f1[...,1,1]-f1[...,0,1],
            'A_GT-DET_accuracy':acc[...,0,0]-acc[...,0,1],
            'A_GT-DET_macro_f1':f1[...,0,0]-f1[...,0,1],
            'C-B_GT_accuracy':acc[...,2,0]-acc[...,1,0],
            'C-A_GT_accuracy':acc[...,2,0]-acc[...,0,0]}


def summarize(values):
    return dict(per_seed=[finite(x) for x in values],mean=finite(np.mean(values)),
                sd=finite(np.std(values,ddof=1)))


def bootstrap(groups, repeats, seed):
    """Resample whole groups synchronously. Missing support invalidates fixed-class F1."""
    n=len(groups)
    if n<2 or repeats<1:
        raise ValueError('Insufficient groups or replicates')
    rng=np.random.default_rng(seed)
    point=contrasts(groups.sum(axis=0))
    values=defaultdict(list)
    # Chunk the resampling to avoid allocating repetitions x groups x seeds x arms.
    matrix=groups.reshape(n,-1).astype(float)
    for start in range(0,repeats,128):
        weights=rng.multinomial(n,np.full(n,1/n),size=min(128,repeats-start))
        batch=(weights@matrix).reshape((-1,*groups.shape[1:]))
        for name,delta in contrasts(batch).items():
            values[name].extend(delta.mean(axis=-1))
    result={}
    for name,dist in values.items():
        valid=np.asarray(dist)[np.isfinite(dist)]
        bounds=np.percentile(valid,[2.5,97.5]).tolist() if len(valid)>1 else None
        result[name]=dict(**summarize(point[name]),invalid=repeats-len(valid),
                          invalid_fraction=1-len(valid)/repeats,
                          ci95=bounds if len(valid)==repeats else None,
                          conditional_ci95=bounds if len(valid)<repeats else None)
    return result


def evaluate(rows,seeds,repeats=CFG['bootstrap_replicates']):
    tensor=paired(rows,seeds)
    bands=tensor.sum(axis=0)
    totals=bands.sum(axis=3)
    report=dict(seeds=seeds,groups=len(tensor),labels=LABELS,units='fraction',
                repeats=repeats,arms={},bootstrap_seed=CFG['bootstrap_seed'])
    for j,arm in enumerate(ARMS):
        report['arms'][arm]={}
        for v,view in enumerate(VIEWS):
            counts=totals[:,j,v]
            accuracy,f1,*_=scores(counts)
            entries=[]
            for k,cm in enumerate(counts):
                entries.append(dict(seed=seeds[k],overall=describe(cm),
                    by_iou={name:describe(bands[k,j,v,b]) for b,name in enumerate(
                        ['[0.50,0.70)','[0.70,0.85)','[0.85,1]'])}))
            report['arms'][arm][view]=dict(accuracy=summarize(accuracy),
                macro_f1=summarize(f1),runs=entries)
    report['contrasts']=bootstrap(tensor.sum(axis=4),repeats,CFG['bootstrap_seed'])
    report['missing_material_support']=bool((totals[0,0,0].sum(axis=1)==0).any())
    return report


def system_ap50(ground_truth, proposals):
    """One seed and arm, low-confidence stream. Include GT without predictions."""
    gt=defaultdict(dict)
    ignored=defaultdict(list)
    seen=set()
    for r in ground_truth:
        k=r['image_id'],r['object_id']
        if k in seen:
            raise ValueError('Duplicate ground truth')
        seen.add(k)
        area(r['gt_box'])
        if r['label']=='ignore':
            ignored[k[0]].append(r['gt_box'])
        elif r['label'] in CLASSES:
            gt[r['label'],k[0]][k[1]]=r['gt_box']
        else:
            raise ValueError('Unknown label')
    streams=defaultdict(list)
    seen=set()
    runs=set()
    fp=reject=0
    for r in proposals:
        runs.add((r['seed'],r['arm'],r['split']))
        k=r['image_id'],r['proposal_id']
        area(r['det_box'])
        if k in seen or not 0<=r['det_conf']<=1:
            raise ValueError('Invalid detector stream')
        seen.add(k)
        p=predicted(r)
        if r.get('verified_fp') and r['det_conf']>=CFG['confidence']:
            if r['status']!='unmatched':
                raise ValueError('Only verified unmatched proposals enter rejection rate')
            fp+=1
            reject+=int(p==BG)
        if p!=BG:
            score=r['det_conf']*r['probabilities'][CLASSES.index(p)]
            streams[p].append((-score,k,r['det_box']))
    if len(runs)>1:
        raise ValueError('Mixed system streams')
    result={}
    for c in CLASSES:
        n=sum(len(items) for (label,_),items in gt.items() if label==c)
        matched=set()
        hits=[]
        skipped=0
        for _,(im,_),box in sorted(streams[c]):
            candidates=[(-iou(box,g),oid) for oid,g in gt[c,im].items() if (im,oid) not in matched]
            if candidates and min(candidates)[0]<=-0.5:
                matched.add((im,min(candidates)[1]))
                hits.append(1)
            elif (not any(iou(box,g)>=.5 for g in gt[c,im].values())
                  and any(iou(box,g)>=.5 for g in ignored[im])):
                skipped+=1
            else:
                hits.append(0)
        ap=None
        if n:
            tp=np.cumsum(hits)
            precision=tp/np.arange(1,len(tp)+1)
            ap=float(np.mean([precision[100*tp>=t*n].max(initial=0) for t in range(101)]))
        result[c]=dict(n_gt=n,n_ranked=len(hits),n_ignored=skipped,tp=sum(hits),ap50=ap)
    return dict(materials=result,verified_fp=fp,rejected_fp=reject,
                rejection_rate=reject/fp if fp else None)


def pilot_counts(scenes, predictions, seed):
    """Report validation-only diagnostics without manufacturing replicate seeds."""
    from analyze import align
    images,ledger,_,stream=align(scenes,'validation')
    gt={(im,g):r['label'] for (im,g,d),r in ledger.items() if r['status']=='matched'}
    det={(im,d):r['label'] for (im,g,d),r in ledger.items() if r['status']=='matched'}
    expected={(a,'GT',*k) for k in gt for a in ARMS}|{(a,'DET',*k) for k in stream for a in ARMS}
    cm={(a,v):np.zeros((K,K+1),dtype=int) for a in ARMS for v in VIEWS}
    for p in predictions:
        if p['seed']!=seed:
            raise ValueError('Mixed pilot seeds')
        view=p['view']
        k=p['image_id'],p['object_id' if view=='GT' else 'proposal_id']
        key=(p['arm'],view,*k)
        if key not in expected:
            raise ValueError('Repeated or unknown pilot row')
        expected.remove(key)
        winner=predicted(p)
        target=(gt if view=='GT' else det).get(k)
        if target is not None:
            cm[p['arm'],view][CLASSES.index(target),LABELS.index(winner)]+=1
    if expected or not gt:
        raise ValueError('Incomplete pilot')
    return dict(stage='validation_only',seed=seed,n_images=len(images),matched=len(gt),
                n_proposals=len(stream),arms={a:{v:describe(cm[a,v]) for v in VIEWS} for a in ARMS})
