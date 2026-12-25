"""Post-approval image-only classifier and matched prediction export."""
import random, gzip, json, math
from functools import lru_cache
import numpy as np
from PIL import Image
from crops import view,draws,CFG,BG
from locked import sha,require,dump,open_image,paired_training,align
from metrics import LABELS


def input_tensor(rgb,box,flip=False):
    import torch
    crop=view(rgb,box)
    if flip:
        crop=crop.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    x=torch.from_numpy(np.array(crop,dtype=np.float32)).permute(2,0,1)/255
    return (x-torch.tensor([.485,.456,.406])[:,None,None])/torch.tensor([.229,.224,.225])[:,None,None]


def classifier(checkpoint,generic):
    import torch
    from torchvision.models import convnext_tiny
    model=convnext_tiny(weights=None,num_classes=1000 if generic else len(LABELS))
    model.load_state_dict(torch.load(checkpoint,map_location='cpu',weights_only=True),strict=True)
    if generic:
        model.classifier[-1]=torch.nn.Linear(model.classifier[-1].in_features,len(LABELS))
    return model


def seed_all(seed):
    import torch
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.use_deterministic_algorithms(True)


def schedule(matched,backgrounds,seed,baseline):
    iterator=draws(matched,backgrounds,seed,baseline=baseline)
    for step in range(CFG['baseline_updates' if baseline else 'continuation_updates']):
        batch=[next(iterator) for _ in range(CFG['batch'])]
        require(all(r['step']==step and r['slot']==i for i,r in enumerate(batch)),'Nonaligned draws')
        yield batch
    require(next(iterator,None) is None,'Budget mismatch')


def fit_seed(root,run,plan,images,scenes,backgrounds,seed):
    import torch
    device=plan['run_device']
    matched=paired_training(scenes)
    all_gt=[dict(b,image_id=r['image_id'],size=r['size'],group_id=r['group_id'],split='train')
            for r in scenes for b in r['objects'] if b['label']!= 'ignore']
    target=run/f'seed-{seed}'
    target.mkdir()
    history={}
    @lru_cache(maxsize=8)
    def read(im):
        return open_image(root,images[im])
    # Materialize a single shared schedule, so all continuations use identical draws.
    for baseline in [True,False]:
        name='A' if baseline else 'BCDE'
        stream=target/(name+'.jsonl.gz')
        total=swaps=0
        with gzip.open(stream,'xt') as log:
            for batch in schedule(all_gt if baseline else matched,backgrounds,seed,baseline):
                total+=sum(r['label']!=BG for r in batch)
                swaps+=sum(r['replace'] for r in batch)
                print(json.dumps(batch,allow_nan=False),file=log)
        digest=sha(stream)
        for arm in name:
            seed_all(seed)
            start=root/'convnext.pth' if baseline else target/'A.pth'
            start_hash=sha(start)
            require(start_hash==(plan['input_sha256']['convnext.pth'] if baseline else
                                  history['A']['sha256']),'Initial state changed')
            require(sha(stream)==digest,'Draw schedule changed')
            model=classifier(start,baseline).to(device)
            opt=torch.optim.AdamW(model.parameters(),lr=.0001,weight_decay=.01)
            steps=CFG['baseline_updates' if baseline else 'continuation_updates']
            cosine=torch.optim.lr_scheduler.CosineAnnealingLR(opt,T_max=steps-1,eta_min=.000001)
            model.train()
            with gzip.open(stream,'rt') as draws_in,(target/(arm+'.csv')).open('x') as trace:
                print('step,loss,lr',file=trace)
                for step,line in enumerate(draws_in,1):
                    batch=json.loads(line)
                    x=torch.stack([input_tensor(read(r['image_id']),r['boxes'][arm],r['flip'])
                                   for r in batch]).to(device)
                    y=torch.tensor([LABELS.index(r['label']) for r in batch],device=device)
                    opt.zero_grad(set_to_none=True)
                    loss=torch.nn.functional.cross_entropy(model(x),y)
                    if not math.isfinite(loss.item()):
                        raise ValueError('Non-finite loss')
                    loss.backward()
                    opt.step()
                    print(step,loss.item(),opt.param_groups[0]['lr'],sep=',',file=trace)
                    if step<steps:
                        cosine.step()
            require(step==steps,'Update count mismatch')
            dest=target/(arm+'.pth')
            torch.save(model.state_dict(),dest)
            history[arm]=dict(seed=seed,arm=arm,start_sha256=start_hash,sha256=sha(dest),
                              steps=steps,schedule_sha256=digest,objects=total,
                              substitutions=swaps if arm in 'CDE' else 0)
            del model,opt,cosine,loss,x,y
    dump(target/'models.json',history)
    return history


def eval_boxes(scenes,split):
    images,ledger,_,_=align(scenes,split)
    selected={im:[] for im in images}
    for r in ledger.values():
        if r['status']=='matched':
            selected[r['image_id']].append((dict(view='GT',object_id=r['object_id']),r['gt_box']))
    for im,scene in images.items():
        selected[im].extend((dict(view='DET',proposal_id=p['proposal_id']),p['det_box'])
                            for p in scene['proposals'])
    return selected


def predict(root,run,plan,scenes,split):
    import torch
    device=plan['run_device']
    pairs=eval_boxes(scenes,split)
    for seed in plan['seeds']:
        folder=run/f'seed-{seed}'
        metadata=json.loads((folder/'models.json').read_text())
        for arm in 'ABCDE':
            ckpt=folder/(arm+'.pth')
            require(sha(ckpt)==metadata[arm]['sha256'],'Classifier changed')
            net=classifier(ckpt,False).to(device).eval()
            with torch.inference_mode():
                for r in scenes:
                    im=r['image_id']
                    image=open_image(root,r)
                    for start in range(0,len(pairs[im]),CFG['batch']):
                        batch=pairs[im][start:start+CFG['batch']]
                        x=torch.stack([input_tensor(image,box) for _,box in batch]).to(device)
                        probs=net(x).softmax(dim=1).cpu().tolist()
                        for (ids,_),p in zip(batch,probs,strict=True):
                            yield dict(ids,image_id=im,seed=seed,arm=arm,
                                       prediction=LABELS[p.index(max(p))],probabilities=p,
                                       checkpoint_sha256=metadata[arm]['sha256'])
            del net
