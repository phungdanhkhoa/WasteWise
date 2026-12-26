"""Common inputs for the post-approval run. No model or data access at import."""
from pathlib import Path
import hashlib
import json
import re
from collections import Counter
from PIL import Image,ImageOps
from analyze import load,align,unique
from crops import CFG,CLASSES,BG,iou,padded,clip

PATH=Path(__file__).resolve().parent
SPLITS=('train','validation','test')
FILES=tuple(k+'.jsonl' for k in SPLITS)+('test-index.jsonl','backgrounds.jsonl','protocol.json','detector.pt','convnext.pth')


def require(value,message):
    if not value:
        raise ValueError(message)


def sha(p):
    with Path(p).open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def dump(p,obj):
    with Path(p).open('x') as f:
        json.dump(obj,f,indent=2,allow_nan=False)


def write_rows(p,rows):
    with Path(p).open('x') as f:
        for r in rows:
            print(json.dumps(r,allow_nan=False),file=f)


def clean_id(v):
    return isinstance(v,str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]*',v) is not None


def approval(plan):
    for field in ['approved_by_supervisor','part_a_reviewed','provenance_reviewed','split_locked']:
        require(plan.get(field) is True,'STOP before training: '+field)
    require(isinstance(plan.get('approval_reference'),str) and plan['approval_reference'].strip(),'Approval reference missing')
    require(plan['seeds'] in [CFG['classifier_seeds'],CFG['classifier_seeds'][:3]],'Unregistered seeds')
    require(type(plan['ap_confidence']) in (float,int) and 0<plan['ap_confidence']<CFG['confidence'],
            'Freeze the low-confidence AP threshold before running')
    require(set(plan['input_sha256'])==set(FILES),'Incomplete lock')
    for name,digest in plan['input_sha256'].items():
        require(re.fullmatch('[0-9a-f]{64}',digest),f'Invalid digest for {name}')


INDEX_FIELDS = set('image_id origin_id group_id source license file split policy size sha256 pixel_sha256'.split())


def test_index_row(image):
    row = {key: image[key] for key in INDEX_FIELDS}
    if 'fold' in image:
        row['fold'] = image['fold']
    return row


def validate_manifest(parts, *, withheld=False):
    identity={}
    groups={}
    for split in SPLITS:
        images=parts[split]
        require(images,'Empty '+split)
        classes=set()
        for image in images:
            im=image['image_id']
            require(clean_id(im) and im not in identity,'Invalid or repeated image ID')
            identity[im]=split
            require(image['split']==split and image['policy']=='approved_'+split,'Ineligible image '+im)
            require(image['source'] and image['license'] and image['group_id'] and image['origin_id'],'Missing provenance')
            require('proposals' not in image,'Predictions in input manifest')
            require(isinstance(image['size'],list) and len(image['size'])==2 and
                    all(type(i) is int and i>0 for i in image['size']),'Invalid dimensions')
            fold=image.get('fold')
            if split=='train':
                require(type(fold) is int and fold in (0,1,2),'Invalid fold')
            else:
                require(fold is None,'Evaluation image assigned a training fold')
            for field in ['sha256','pixel_sha256']:
                digest=image[field]
                require(re.fullmatch('[0-9a-f]{64}',digest),'Invalid hash')
                require((field,digest) not in identity,'Repeated content')
                identity[field,digest]=im
            for k in ('group_id','origin_id'):
                require(groups.setdefault((k,image[k]),(split,fold))==(split,fold),'Leakage via '+k)
            if withheld and split == 'test':
                require(image == test_index_row(image), 'Extra fields in test index')
                require(all(isinstance(image[k], str) and image[k].strip()
                            for k in INDEX_FIELDS - {'size'}), 'Invalid test index metadata')
                continue
            objs=unique(image['objects'],'object_id')
            for oid,r in objs.items():
                require(clean_id(oid) and r['label'] in CLASSES+['ignore'],'Invalid object')
                box=r['gt_box']
                require(clip(box,image['size'])==tuple(box),'Unclipped box')
                classes.add(r['label'])
        if withheld and split == 'test':
            continue
        require(set(CLASSES)<=classes,'Missing class in '+split)
    train=parts['train']
    for k in (0,1,2):
        require(any(r['fold']==k for r in train),'Empty training fold')
        seen={b['label'] for r in train if r['fold']!=k for b in r['objects']}
        require(set(CLASSES)<=seen,f'OOF model {k} lacks material support')
    return {r['image_id']:r for s in SPLITS for r in parts[s]}


def open_image(root,r):
    base=(root/'images').resolve()
    path=(base/r['file']).resolve()
    require(path.is_relative_to(base) and path.is_file(),'Image path outside locked root')
    require(sha(path)==r['sha256'],'Image bytes changed')
    with Image.open(path) as im:
        rgb=ImageOps.exif_transpose(im).convert('RGB')
    require(list(rgb.size)==r['size'],'Check EXIF orientation')
    h=hashlib.sha256(f'RGB:{rgb.width}x{rgb.height}:'.encode())
    h.update(rgb.tobytes())
    require(h.hexdigest()==r['pixel_sha256'],'Decoded pixels changed')
    return rgb


def approved_negatives(rows,images):
    out=[]
    occupied={(im,b['object_id']) for im,r in images.items() if r['split']=='train' for b in r['objects']}
    used=set()
    for row in rows:
        im=row['image_id']
        info=images[im]
        b=row['gt_box']
        key=im,row['object_id']
        require(clean_id(key[1]) and key not in occupied and (im,tuple(b)) not in used,
                'Duplicate negative or object ID')
        used.add((im,tuple(b)))
        occupied.add(key)
        require(info['split']=='train' and row['source_type']=='random_window'
                and row['review_status']=='approved' and row['review_reference'].strip(),
                'Negative pool not approved or not from training')
        require(clip(b,info['size'])==tuple(b),'Negative outside image')
        window=padded(b,info['size'])
        require(not any(iou(window,g['gt_box'])>0 for g in info['objects']),'Background overlaps annotation')
        out.append(dict(row,split='train',label=BG,group_id=info['group_id'],size=info['size']))
    require(out,'No approved background')
    return out


def locked(root):
    plan=json.loads((root/'approval.json').read_text())
    approval(plan)
    for name in FILES:
        if name == 'test.jsonl':
            continue
        p=PATH/name if name=='protocol.json' else root/name
        require(sha(p)==plan['input_sha256'][name],'Lock mismatch '+name)
    parts={s:list(load(root/(s+'.jsonl'))) for s in ('train','validation')}
    parts['test'] = list(load(root/'test-index.jsonl'))
    images=validate_manifest(parts, withheld=True)
    negatives=approved_negatives(load(root/'backgrounds.jsonl'),images)
    return plan,parts,images,negatives


def open_test(root, plan, parts):
    # Called by study.py only after the validation release checks.
    path = root / 'test.jsonl'
    require(sha(path) == plan['input_sha256']['test.jsonl'], 'Lock mismatch test.jsonl')
    rows = list(load(path))
    require([test_index_row(row) for row in rows] == parts['test'], 'Test index mismatch')
    validate_manifest(dict(parts, test=rows))
    parts['test'] = rows


def jobs(parts):
    tr=parts['train']
    for k in (0,1,2,'final'):
        fit=[r['image_id'] for r in tr if r['fold']!=k]
        pred=[r['image_id'] for r in tr if r['fold']==k] if k!='final' else [
                r['image_id'] for s in ('validation','test') for r in parts[s]]
        yield dict(held_out=str(k),fit=fit,predict=pred)


def paired_training(scenes):
    images,ledger,_,_=align(scenes,'train')
    result=[]
    for row in ledger.values():
        if row['status']!='matched':
            continue
        image=images[row['image_id']]
        result.append(dict(row,fold=image['fold'],held_out_fold=int(image['held_out_fold']),size=image['size']))
    require(set(r['label'] for r in result)==set(CLASSES),'No matched training data for a material')
    return result
