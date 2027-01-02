"""CITA TACO windows and a private, reproducible spot-check sample."""
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import argparse
import csv
import json
import random

from PIL import Image, ImageOps
from cita_data import DATA, ROOT, read
from cita_crops import POLICY
from cita_yolo import ROUNDS
from crops import clip, iou, padded, view
from scene_readiness import SOURCES

BG = POLICY['background']


def audit_scenes(rows):
    by_file = {r['file']:r for r in rows}
    if len(rows)!=len(by_file) or len({r['image_id'] for r in rows})!=len(rows):
        raise ValueError('Repeated filename or ID')
    groups = {}
    for r in rows:
        if r['part'] not in ('0','1','2') or not r['group_id'] or groups.setdefault(
                r['group_id'],r['part'])!=r['part']:
            raise ValueError('Group crosses parts or invalid part')
    removed = {r['file'] for r in read('taco-candidate.csv') if r['image_id']=='1173'}
    if removed & by_file.keys():
        raise ValueError('Excluded duplicate still present')
    checks, edges = {}, set()
    for name in SOURCES:
        count=0
        for pair in read(name):
            ends = tuple(sorted([pair['left'],pair['right']]))
            if removed.intersection(ends):
                continue
            if any(x not in by_file for x in ends):
                raise ValueError('Unknown endpoint')
            if len({by_file[x]['group_id'] for x in ends})!=1:
                raise ValueError('Separated suspected pair')
            count+=1
            edges.add(ends)
        checks[name]=count
    return dict(groups=len(groups),pairs_per_source=checks,distinct_pairs=len(edges))


def candidate(image_id, size, boxes):
    rng = random.Random(str(BG['seed'])+'/'+str(image_id))
    w,h=size
    for _ in range(BG['attempts']):
        side = max(1,round(rng.choice(BG['side_at_640'])*max(size)/640))
        if side>min(size):
            continue
        x,y = rng.randint(0,w-side),rng.randint(0,h-side)
        box = (x,y,x+side,y+side)
        window = padded(box,size)
        if not any(iou(window,b)>0 for b in boxes):
            return box
    return None


def training_pool(rows, rnd):
    a,b,t = ROUNDS[rnd-1]
    test_groups = {r['group_id'] for r in rows if r['part']==t}
    pool = [r for r in rows if r['part'] in (a,b)]
    if not pool or any(r['group_id'] in test_groups for r in pool):
        raise ValueError('Empty pool or test scene in background')
    return pool


def render(sample, files, dest):
    cards=[]
    with (dest/'review.csv').open('x', newline='') as stream:
        w=csv.writer(stream)
        w.writerow(['image_id','part','window','decision','notes'])
        for r in sample:
            k=r['image_id']
            with Image.open(files[k]) as raw:
                im=ImageOps.exif_transpose(raw).convert('RGB')
                if list(im.size)!=list(r['size']):
                    raise ValueError('Unexpected orientation')
                view(im,r['gt_box']).save(dest/(k+'.png'))
            w.writerow([k,r['part'],json.dumps(r['padded']),'',''])
            cards.append(f'<figure><img src="{k}.png" width="224" alt="Mẫu {k}">'
                         f'<figcaption>Ảnh {k} · Phần {r["part"]}</figcaption></figure>')
    (dest/'review.html').write_text("""<!doctype html><meta charset="utf-8" lang="vi">
<title>WasteWise · Kiểm tra mẫu nền</title>
<style>body{font:16px system-ui;margin:4%;background:#f3f7f7;color:#143442}
main{display:grid;grid-template-columns:repeat(auto-fit,minmax(248px,1fr));gap:12px}
figure{margin:0;padding:10px;background:white;text-align:center}figcaption{padding:6px}</style>
<h1>Kiểm tra 100 mẫu nền TACO</h1>
<p>Ảnh đã tính cả lề 10 px. Ghi vào review.csv theo mã ảnh. Dùng keep nếu chỉ có nền,
reject nếu thấy rác, unsure nếu chưa rõ. Chưa có quyết định nào được điền sẵn.</p>
<main>"""+''.join(cards)+'</main>')


def build(dest, source=DATA):
    inventory=json.loads((ROOT/'cita/inventory.json').read_text())
    for p in (ROOT/'cita/images.csv',source/'annotations.json',ROOT/'mapping.csv'):
        if sha256(p.read_bytes()).hexdigest()!=inventory['sha256'][p.name]:
            raise ValueError('Stale inventory: '+p.name)
    rows=read('cita/images.csv')
    stats=audit_scenes(rows)
    raw=json.loads((source/'annotations.json').read_bytes())
    sizes={str(r['id']):(r['width'],r['height']) for r in raw['images']}
    boxes=defaultdict(list)
    for r in raw['annotations']:
        k=str(r['image_id'])
        x,y,w,h=r['bbox']
        box=clip((x,y,x+w,y+h),sizes[k])
        if box is None:
            raise ValueError('Empty annotation')
        boxes[k].append(box)
    windows,skipped,files=[],[],{}
    swapped=0
    for r in rows:
        k=r['image_id']
        path=source/'images'/r['file']
        if sha256(path.read_bytes()).hexdigest()!=r['sha256']:
            raise ValueError('Stale image '+k)
        files[k]=path
        with Image.open(path) as im:
            rotate=im.getexif().get(274,1) in (5,6,7,8)
            swapped+=int(rotate)
            if (im.size[::-1] if rotate else im.size)!=sizes[k]:
                raise ValueError('COCO size mismatch '+k)
        box=candidate(k,sizes[k],boxes[k])
        if not box:
            skipped.append(k)
            continue
        windows.append(dict(image_id=k,object_id='bg_'+k,group_id=r['group_id'],part=int(r['part']),
                            source_type='random_window',label='Background',size=sizes[k],
                            gt_box=box,padded=padded(box,sizes[k])))
    sample=random.Random(BG['review_seed']).sample(windows,BG['review_count'])
    stats.update(images=len(rows),swapped_dimensions=swapped,windows=len(windows),skipped=skipped,
                 sample_size=len(sample),review='pending',official_training=False,
                 inventory_sha256=inventory['sha256']['images.csv'],
                 by_part=dict(Counter(r['part'] for r in windows)),
                 sample_by_part=dict(Counter(r['part'] for r in sample)),
                 train_by_round=[len(training_pool(windows,i)) for i in (1,2,3)])
    dest.mkdir(parents=True,exist_ok=False)
    (dest/'windows.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in windows))
    render(sample,files,dest)
    stats['windows_sha256']=sha256((dest/'windows.jsonl').read_bytes()).hexdigest()
    (dest/'summary.json').write_text(json.dumps(stats,indent=2)+'\n')
    return stats


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    print(json.dumps(build(parser.parse_args().output),indent=2))
