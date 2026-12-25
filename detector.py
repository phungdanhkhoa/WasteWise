"""Detector stages for the approved five-material study."""
from pathlib import Path
import json,os,shutil
from locked import CLASSES,CFG,open_image,require,sha,dump,write_rows,jobs
from crops import clip


def export_image(root,folder,scene):
    """Do not copy unrotated JPEG headers into the YOLO dataset."""
    name=scene['image_id']
    rgb=open_image(root,scene)
    w,h=rgb.size
    rows=[]
    for r in scene['objects']:
        if r['label']=='ignore':
            continue
        x,y,rgt,bot=r['gt_box']
        coords=((x+rgt)/(2*w),(y+bot)/(2*h),(rgt-x)/w,(bot-y)/h)
        rows.append(str(CLASSES.index(r['label']))+' '+' '.join(f'{v:.12f}' for v in coords))
    p=folder/'images'/(name+'.png')
    p.parent.mkdir(parents=True,exist_ok=True)
    (folder/'labels').mkdir(parents=True,exist_ok=True)
    rgb.save(p,format='PNG')
    (folder/'labels'/(name+'.txt')).write_text(''.join(line+'\n' for line in rows))
    return p


def detector_config(run,job,paths,validation):
    name='yolo_'+job['held_out']
    folder=run/name
    folder.mkdir()
    for tag,ids in [('train',job['fit']),('val',validation)]:
        require(ids and set(ids)<=set(paths),'Unstaged input')
        (folder/(tag+'.txt')).write_text(''.join(str(paths[k].resolve())+'\n' for k in ids))
    spec=dict(path=str(folder.resolve()),train='train.txt',val='val.txt',names=CLASSES)
    (folder/'data.yaml').write_text(json.dumps(spec))
    return dict(data=str((folder/'data.yaml').resolve()),epochs=100,imgsz=640,batch=8,nbs=8,
        optimizer='SGD',lr0=.01,momentum=.937,cos_lr=True,seed=CFG['detector_seed'],
        patience=0,deterministic=True,project=str(folder.resolve()),name='fit',
        workers=0,plots=False,amp=False,cache=False,save=True,exist_ok=False)


def fit(root,run,plan,parts):
    from ultralytics import YOLO
    paths={r['image_id']:export_image(root,run/'staged',r)
           for split in ['train','validation'] for r in parts[split]}
    validation=[r['image_id'] for r in parts['validation']]
    records=[]
    for job in jobs(parts):
        opts=detector_config(run,job,paths,validation)
        opts['device']=plan['run_device']
        folder=Path(opts['project'])
        dump(folder/'requested.json',opts)
        detector=YOLO(str(root/'detector.pt'),task='detect')
        detector.train(**opts)
        trainer=detector.trainer
        require(trainer.epoch+1==100 and trainer.last.is_file(),'Incomplete detector fit')
        actual={Path(p).stem for p in trainer.train_loader.dataset.im_files}
        require(actual==set(job['fit']),'Loader did not use the locked IDs')
        require(list(detector.names.values())==CLASSES,'Detector class mismatch')
        path=folder/'frozen.pt'
        shutil.copyfile(trainer.last,path)
        record=dict(job,fit=sorted(actual),detector_sha256=sha(path),checkpoint=str(path.relative_to(run)))
        dump(folder/'job.json',record)
        records.append(record)
        del detector,trainer
    dump(run/'jobs.json',records)


def proposals(model,image,threshold,device):
    result=model.predict(source=image,imgsz=640,conf=threshold,iou=.55,max_det=80,
                         nms=True,agnostic_nms=False,device=device,verbose=False,save=False)[0]
    require(not model.predictor.model.end2end,'External NMS expected')
    require(tuple(result.orig_shape)==(image.height,image.width),'Detector pixel frame mismatch')
    boxes=result.boxes
    output=[]
    for i,(box,conf,label) in enumerate(zip(boxes.xyxy.tolist(),boxes.conf.tolist(),boxes.cls.tolist(),strict=True)):
        raw=clip(box,image.size)
        require(raw is not None,'Invalid detector box')
        output.append(dict(proposal_id=f'p{i:03d}',det_box=raw,det_conf=conf,det_class=CLASSES[int(label)]))
    return output


def generate(root,run,plan,parts,split):
    from ultralytics import YOLO
    models=json.loads((run/'jobs.json').read_text())
    expected=list(jobs(parts))
    require(len(models)==4,'Need four detector logs')
    for model,job in zip(models,expected,strict=True):
        require(model['held_out']==job['held_out'] and model['fit']==sorted(job['fit'])
                and model['predict']==job['predict'],'Changed detector assignment')
        require(sha(run/model['checkpoint'])==model['detector_sha256'],'Changed detector weights')
    for record in models:
        if (split=='train')==(record['held_out']=='final'):
            continue
        network=YOLO(str(run/record['checkpoint']),task='detect')
        ids=set(record['predict'])
        for r in parts[split]:
            if r['image_id'] not in ids:
                continue
            image=open_image(root,r)
            det=proposals(network,image,plan['ap_confidence'],plan['run_device'])
            yield dict(r,proposals=det,detector_sha256=record['detector_sha256'],
                       held_out_fold=record['held_out'])
        del network
