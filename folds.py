import csv,json,itertools,statistics
from collections import defaultdict
from pathlib import Path
from crops import CLASSES
rows=list(csv.DictReader(open('metadata/images.csv')))
# Conservative union of temporally adjacent same-model batches.
byfile={r['file']:r for r in rows}
links=list(csv.DictReader(open('scene-links.csv')))
for pair in links:
 a,b=sorted(byfile[pair[k]]['group_id'] for k in ('left','right'))
 for r in rows:
  if r['group_id']==b:r['group_id']=a
for n in ['scene-links.csv','metadata/review_pairs.csv']:
 for pair in csv.DictReader(open(n)):
  assert byfile[pair['left']]['group_id']==byfile[pair['right']]['group_id']
groups=defaultdict(list)
for r in rows:groups[r['group_id']].append(r)
def counts(ids):
 rs=sum([groups[g] for g in ids],[])
 return dict(images=len(rs),groups=len(ids),**{k:sum(int(r[k]) for r in rs) for k in CLASSES},ignore=sum(int(r['ignored'])+int(r['organic']) for r in rs))
tot=counts(groups)
def cost(c):return sum((c[k]/tot[k]-1/3)**2 for k in ['images',*CLASSES])
ids=sorted(groups)
opts={frozenset(s):counts(s) for n in range(1,len(ids)) for s in itertools.combinations(ids,n)}
score={s:cost(c) for s,c in opts.items()}
best=100
for a in opts:
 if ids[0] not in a or score[a]>=best:continue
 rest=sorted(set(ids)-a)
 for n in range(len(rest)-1):
  for other in itertools.combinations(rest[1:],n):
   b=frozenset([rest[0],*other]);c=frozenset(rest)-b
   v=score[a]+score[b]+score[c]
   if v<best:best=v;folds=[a,b,c]
def save(p,rs):
 with open(p,'w') as f:
  w=csv.DictWriter(f,fieldnames=rs[0]);w.writeheader();w.writerows(rs)
save('fold-counts.csv',[dict(split='train',**tot)]+[dict(split='OOF'+str(i),**counts(g)) for i,g in enumerate(folds)])
save('taco-candidate.csv',[dict(image_id=r['image_id'],file=r['file'],group_id=r['group_id'],fold=next(i for i,g in enumerate(folds) if r['group_id'] in g),scene_review='pending',**{k:r[k] for k in CLASSES},ignore=int(r['ignored'])+int(r['organic'])) for r in rows])
t=json.load(open('trial.json'))
for k,f in enumerate(t['folds']):
 assert len(f)==24 and all(r['fold']==str(k) for r in rows if r['image_id'] in f)
assert len(set(sum(t['folds'],[])))==72
rs=t['reports']
for r in rs:
 a=r['iou'];print(r['gt'],len(a),round(r['seconds'],2),[sum(l<=x<h for x in a) for l,h in [(.5,.7),(.7,.85),(.85,1.01)]])
a=sum([r['iou'] for r in rs],[])
print(statistics.mean(a),statistics.median(a))
