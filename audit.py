from pathlib import Path
import csv,json,collections,itertools
R=Path(__file__).resolve().parent
F=Path.home()/'Final-Year-Project-PDK'
M=F/'runs/conference_v2/20261220_001500_v2/manifests'
def read(p):return list(csv.DictReader(p.open()))
def records(n):return json.loads((M/(n+'_manifest.json')).read_text())['records']
def write(n,rows):
 with (R/n).open('w') as f:
  w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
status=read(R/'metadata/field-status.csv')
meta={x['candidate_id']:x for x in read(F/'data/conference_v2/field_review/all_candidates_review.csv')}
field=records('field_holdout')
byid={r['sample_id']:r for r in field}
def ref(r):return (r['sample_id'],{r['file_sha256']},r['exif_pixel_sha256'],int(r['dhash64_hex'],16))
pilot=[json.loads(s) for s in (R.parent/'WasteWise-pilot/pilot400/manifest.jsonl').read_text().splitlines()]
# Recompute pilot signatures with the same EXIF orientation and dHash bit order as field.

import json,csv,hashlib,itertools
from collections import defaultdict,Counter
from PIL import Image,ImageOps
def fingerprint(p,expected):
    if hashlib.sha256(p.read_bytes()).hexdigest()!=expected:
        raise ValueError(f'File changed: {p.name}')
    with Image.open(p) as im:
        rgb=ImageOps.exif_transpose(im).convert('RGB')
    w,h=rgb.size
    px=hashlib.sha256(f'RGB:{w}x{h}:'.encode()+rgb.tobytes()).hexdigest()
    z=rgb.convert('L').resize((9,8),Image.Resampling.LANCZOS).tobytes()
    dh=0
    for j in range(72):
        if j%9!=8:
            dh=(dh<<1)|int(z[j+1]>z[j])
    return px,dh


p=[(r['id'],{r['sha256'],r['source_sha256']},*fingerprint(R.parent/'WasteWise-pilot/pilot400/images'/r['file'],r['sha256'])) for r in pilot]
sources={'TACO':list(map(ref,records('dev_train')+records('dev_val'))),'pilot':p,'arm_a_train':list(map(ref,records('arm_a_train'))),'arm_a_val':list(map(ref,records('arm_a_val')))}
hits=[];stats=[]
for key,source in sources.items():
 for subset in ['all','unverified']:
  rows=[r for r in status if subset=='all' or r['action']==subset]
  counts=collections.Counter()
  for r in rows:
   sid,sha,px,dh=ref(byid[r['sample_id']])
   for j,b,c,d in source:
    dist=(dh^d).bit_count()
    flags=dict(byte_sha=int(not sha.isdisjoint(b)),pixel_sha=int(px==c),dh0=int(dist==0),dh4=int(dist<=4),dh6=int(dist<=6),same_page=int(key=='pilot' and j==r['page_id']))
    if any(flags.values()):
     counts.update(flags);counts['union']+=1
     if subset=='all':hits.append(dict(field=sid,action=r['action'],target=key,id=j,distance=dist,**flags))
  stats.append(dict(source=key,n=len(source),field=len(rows),pairs=len(rows)*len(source),**{k:counts[k] for k in [*flags,'union']}))
write('pairs.csv',hits);write('audit.csv',stats)
out=[]
for r in status:
 f=byid[r['sample_id']];k=Path(f['filename']).stem;m=meta[k]
 assert (F/m['clean_image_relpath']).is_file() and m['license']
 out.append(dict(id=k,group_id=r['group_id'],license=m['license'],source=m['source_page_url'],decision='' if r['action']=='unverified' else 'drop',reason='' if r['action']=='unverified' else r['action'],classes='',reviewer=''))
write('excluded.csv',[r for r in out if r['decision']])
queue=[r for r in out if not r['decision']]
assert len(queue)==688 and len(set(r['group_id'] for r in queue))==402
write('screening.csv',queue)
print(collections.Counter(r['license'] for r in queue))
