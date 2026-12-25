import csv,json,statistics,random
from collections import defaultdict
from crops import CLASSES
rows=list(csv.DictReader(open('metadata/images.csv')))
from scene_groups import build
build(rows)
groups=defaultdict(list)
for r in rows:groups[r['group_id']].append(r)
def counts(ids):
 rs=sum([groups[g] for g in ids],[])
 return dict(images=len(rs),groups=len(ids),**{k:sum(int(r[k]) for r in rs) for k in CLASSES},ignore=sum(int(r['ignored'])+int(r['organic']) for r in rs))
tot=counts(groups)
ids=sorted(groups)
rng=random.Random(17)
best=float('inf')
# Score image counts, five class counts and number of groups jointly.
keys=['images',*CLASSES,'groups']
shares={g:[counts([g])[k]/tot[k] for k in keys] for g in ids}
for _ in range(1200):
 rng.shuffle(ids)
 trial=[set() for _ in range(3)]
 weight=[[0.0]*len(keys) for _ in range(3)]
 for g in ids:
  k=min(range(3),key=lambda i:sum(a*b for a,b in zip(weight[i],shares[g])))
  trial[k].add(g)
  weight[k]=[a+b for a,b in zip(weight[k],shares[g])]
 v=sum((x-1/3)**2 for part in weight for x in part)
 if v<best:
  best=v
  folds=trial
def save(p,rs):
 with open(p,'w') as f:
  w=csv.DictWriter(f,fieldnames=rs[0]);w.writeheader();w.writerows(rs)
save('fold-counts.csv',[dict(split='train',**tot)]+[dict(split='OOF'+str(i),**counts(g)) for i,g in enumerate(folds)])
save('taco-candidate.csv',[dict(image_id=r['image_id'],file=r['file'],group_id=r['group_id'],fold=next(i for i,g in enumerate(folds) if r['group_id'] in g),preview_index=r['preview_index'],preview_block=r['preview_block'],scene_review='ai_preview_human_pending',**{k:r[k] for k in CLASSES},ignore=int(r['ignored'])+int(r['organic'])) for r in rows])
print('Wrote candidate counts. Diagnostics below use the grouped rehearsal.')
import os
if not os.path.exists('trial-grouped.json'):
 raise SystemExit(0)
t=json.load(open('trial-grouped.json'))
rows=list(csv.DictReader(open('taco-candidate.csv')))
for k,f in enumerate(t['folds']):
 assert len(f)==24 and all(r['fold']==str(k) for r in rows if r['image_id'] in f)
assert len(set(sum(t['folds'],[])))==72
rs=t['reports']
for r in rs:
 a=r['iou'];print(r['gt'],len(a),round(r['seconds'],2),[sum(l<=x<h for x in a) for l,h in [(.5,.7),(.7,.85),(.85,1.01)]])
a=sum([r['iou'] for r in rs],[])
print(statistics.mean(a),statistics.median(a))
