"""Stage runner. The template and all development data are intentionally ineligible."""
import argparse,os,sys,json,platform
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from time import time_ns
from importlib.metadata import version
from locked import PATH,locked,require,sha,dump,write_rows,jobs,SPLITS,CFG
from analyze import load,run,align
from distribution import distribution,compare,plot


def record(path):
    return json.loads(path.read_text())


def lock_info(root):
    return dict(approval=sha(root/'approval.json'),code={p.name:sha(p) for p in sorted(PATH.glob('*.py'))},
                python=platform.python_version(),platform=platform.system(),
                versions={p:version(p) for p in ['torch','torchvision','ultralytics','numpy',
                    'pillow','opencv-python','reportlab']})


def verify_rows(path,expected):
    require(sha(path)==expected,'Artifact changed: '+path.name)
    return list(load(path))


def checked_scenes(rows,source):
    a={r['image_id']:r for r in rows}
    require(len(a)==len(rows)==len(source),'Missing or repeated detector scenes')
    for scene in source:
        actual=a[scene['image_id']]
        require(all(actual[k]==v for k,v in scene.items()),'Manifest mismatch')
    return rows


def import_review(scenes,path,split):
    """Independent adjudication. No flags inherited from raw detector predictions."""
    _,ledger,_,_=align(scenes,split)
    expected={(r['image_id'],r['proposal_id']) for r in ledger.values() if r['status']=='unmatched'}
    review={}
    for row in load(path):
        key=row['image_id'],row['proposal_id']
        require(key in expected and key not in review and row['review_reference'].strip()
                and row['decision'] in ('verified_fp','ambiguous','annotation_issue'),'Invalid review')
        require(row['decision']!='annotation_issue','Resolve incomplete annotation before scoring')
        review[key]=row['decision']
    require(review.keys()==expected,'Incomplete FP review')
    for r in scenes:
        for p in r['proposals']:
            d=review.get((r['image_id'],p['proposal_id']))
            p['verified_fp']=d=='verified_fp'
    return {k:sum(v==k for v in review.values()) for k in ('ambiguous','verified_fp')}


def confirm_audit(run):
    info=record(run/'iou.json')
    if info['needs_review']:
        decision=record(run/'iou-review.json')
        require(decision.get('approved') is True and decision['reference'].strip() and
                decision['iou_sha256']==sha(run/'iou.json'),'IoU shift requires review')
    return info


def check_models(run,seed,metadata):
    folder=run/f'seed-{seed}'
    require(set(metadata)==set('ABCDE'),'Incomplete set of arms')
    for arm,m in metadata.items():
        require(m['seed']==seed and m['arm']==arm,'Seed or arm mismatch')
        require(m['steps']==CFG['baseline_updates' if arm=='A' else 'continuation_updates'],'Update mismatch')
        require(m['sha256']==sha(folder/(arm+'.pth')),'Weights changed')
        if arm!='A':
            require(m['start_sha256']==metadata['A']['sha256'],'A mismatch')
            require(m['schedule_sha256']==metadata['B']['schedule_sha256'],'Schedule mismatch')
    require(metadata['C']['substitutions']==metadata['D']['substitutions']==metadata['E']['substitutions'],'Replacement mismatch')


def read_models(out,seeds,plan):
    models={}
    for seed in seeds:
        folder=out/f'seed-{seed}'
        history=record(folder/'models.json')
        check_models(out,seed,history)
        require(history['A']['start_sha256']==plan['input_sha256']['convnext.pth'],
                'Baseline initialization changed')
        for schedule in ('A','BCDE'):
            require(sha(folder/(schedule+'.jsonl.gz'))==history[schedule[0]]['schedule_sha256'],
                    'Draw schedule changed')
        models[seed]=history
    return models


def training_freeze(out,models,audit):
    return dict(classifiers={str(seed):history for seed,history in models.items()},
                detector_artifacts_sha256=sha(out/'artifacts.json'),
                environment_sha256=sha(out/'environment.json'),
                iou_review_sha256=sha(out/'iou-review.json') if audit['needs_review'] else None)


@contextmanager
def results_directory(destination):
    """Publish a complete set of predictions, metrics and tables together."""
    if destination.exists():
        raise FileExistsError(destination)
    with TemporaryDirectory(dir=destination.parent,prefix='.'+destination.name+'-') as temp:
        pending=Path(temp)
        yield pending
        pending.rename(destination)


def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('stage',choices=['verify','detectors','quality','fit','validation','test'])
    ap.add_argument('root',type=Path)
    ap.add_argument('run',type=Path)
    ap.add_argument('--seed',type=int)
    args=ap.parse_args(argv)
    root=args.root.resolve()
    out=args.run.resolve()
    plan,parts,images,negatives=locked(root)
    stage=args.stage
    if stage=='fit':
        require(args.seed in plan['seeds'],'Choose one registered seed')
    elif stage=='validation' and args.seed is not None:
        require(args.seed==plan['seeds'][0],'Pilot must use the first seed')
    else:
        require(args.seed is None,'Seed is only for fit or pilot validation')
    info=lock_info(root)
    if stage=='verify':
        print(json.dumps(dict(info=info,jobs=[(j['held_out'],len(j['fit']),len(j['predict']))
            for j in jobs(parts)],backgrounds=len(negatives)),indent=2))
        return
    if stage=='detectors':
        out.mkdir(parents=True,exist_ok=False)
        dump(out/'environment.json',info)
    require(record(out/'environment.json')==info,'Different approval, code or environment')
    os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
    os.environ.setdefault('YOLO_CONFIG_DIR',str(out/'ultralytics'))
    tag=stage+('-'+str(args.seed) if stage=='fit' else '')
    dump(out/(tag+f'-command-{time_ns()}.json'),dict(argv=sys.argv[1:] if argv is None else argv))
    if stage=='detectors':
        import detector
        detector.fit(root,out,plan,parts)
        return
    if stage=='quality':
        import detector
        from locked import paired_training
        by_split={}
        for s in ('train','validation'):
            scenes=checked_scenes(list(detector.generate(root,out,plan,parts,s)),parts[s])
            by_split[s]=scenes
            write_rows(out/(s+'.jsonl'),scenes)
            if s!='train':
                _,ledger,_,_=align(scenes,s)
                write_rows(out/(s+'-review-template.jsonl'),(
                    dict(image_id=r['image_id'],proposal_id=r['proposal_id'],det_box=r['det_box'],
                         decision='',review_reference='') for r in ledger.values() if r['status']=='unmatched'))
        models=record(out/'jobs.json')
        train=distribution(by_split['train'],'train',models)
        validation=distribution(by_split['validation'],'validation')
        quality=compare(train,validation)
        plot(quality,out/'iou.pdf')
        dump(out/'iou.json',quality)
        paired_training(by_split['train'])
        dump(out/'artifacts.json',{p:sha(out/p) for p in ['jobs.json','iou.json','train.jsonl',
                                                             'validation.jsonl']})
        return
    import classify
    digests=record(out/'artifacts.json')
    for name in ['jobs.json','iou.json']:
        require(sha(out/name)==digests[name],'Detector audit changed')
    audit=confirm_audit(out)
    if stage=='fit':
        seed=args.seed
        require(seed in plan['seeds'],'Choose one registered seed')
        tr=checked_scenes(verify_rows(out/'train.jsonl',digests['train.jsonl']),parts['train'])
        distribution(tr,'train',record(out/'jobs.json'))
        history=classify.fit_seed(root,out,plan,images,tr,negatives,seed)
        check_models(out,seed,history)
        from triplet import make
        make(root,out,images,seed)
        return
    if stage=='test':
        decision=record(out/'test-release.json')
        require(decision['approved'] is True and decision['reference'].strip()
                and decision['validation_sha256']==sha(out/'results-validation'/'metrics.json')
                and decision['approval_sha256']==info['approval'],'Missing validation freeze')
    pilot=stage=='validation' and args.seed is not None
    use_seeds=[args.seed] if pilot else plan['seeds']
    record_cache=read_models(out,use_seeds,plan)
    freeze=training_freeze(out,record_cache,audit)
    if stage=='test':
        validation=record(out/'results-validation'/'metrics.json')
        require(validation.get('split')=='validation' and validation.get('approval_sha256')==info['approval']
                and validation.get('training_freeze')==freeze,
                'Training artifacts differ from the validation freeze')
        require(sha(out/'results-validation'/'predictions.jsonl')==validation['prediction_sha256']
                and sha(out/'validation-review.jsonl')==validation['review_sha256'],
                'Validation predictions or review changed')
        from locked import open_test
        open_test(root,plan,parts)
        if not (out/'test.jsonl').exists():
            import detector
            scenes=checked_scenes(list(detector.generate(root,out,plan,parts,'test')),parts['test'])
            write_rows(out/'test.jsonl',scenes)
            _,ledger,_,_=align(scenes,'test')
            write_rows(out/'test-review-template.jsonl',(
                dict(image_id=r['image_id'],proposal_id=r['proposal_id'],det_box=r['det_box'],
                     decision='',review_reference='') for r in ledger.values() if r['status']=='unmatched'))
            dump(out/'test-hash.json',{'test.jsonl':sha(out/'test.jsonl')})
            print('Complete test-review.jsonl then resume test')
            return
        digests.update(record(out/'test-hash.json'))
    scenes=checked_scenes(verify_rows(out/(stage+'.jsonl'),digests[stage+'.jsonl']),parts[stage])
    review=out/(stage+'-review.jsonl')
    reviewed=import_review(scenes,review,stage)
    with results_directory(out/('pilot-validation' if pilot else 'results-'+stage)) as dest:
        path=dest/'predictions.jsonl'
        write_rows(path,classify.predict(root,out,dict(plan,seeds=use_seeds),scenes,stage))
        if pilot:
            from metrics import pilot_counts
            dump(dest/'smoke.json',pilot_counts(scenes,load(path),args.seed))
            return
        report,crops,ledger=run(scenes,load(path),stage,plan['seeds'],CFG['bootstrap_replicates'])
        for row in crops:
            row['checkpoint_sha256']=record_cache[row['seed']][row['arm']]['sha256']
        report.update(reviewed=reviewed,review_sha256=sha(review),prediction_sha256=sha(path),
                      approval_sha256=info['approval'],training_freeze=freeze)
        write_rows(dest/'crops.jsonl',crops)
        write_rows(dest/'ledger.jsonl',ledger)
        dump(dest/'metrics.json',report)
        from tables import export
        export(report,dest/'tables')


if __name__=='__main__':
    main()
