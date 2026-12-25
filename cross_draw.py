"""Draw blind cross-review assignments from an approved first-pass roster."""
import argparse
import csv
import json
from pathlib import Path
import random
from agreement import ROLES,digest,require,token


def draw(path,out,seed):
    with path.open(encoding='utf-8-sig') as f:
        rows=list(csv.DictReader(f))
    with Path(__file__).with_name('screening.csv').open() as f:
        field={r['id']:r['group_id'] for r in csv.DictReader(f)}
    by_id={}
    for r in rows:
        k=token(r['file'])
        require(k not in by_id and k in field and field[k]==r['group_id'],'Invalid ID or group')
        require(r['first_role'] in ROLES and r['status']=='complete','Missing first pass')
        require(int(r['width'])>0 and int(r['height'])>0,'Invalid dimensions')
        by_id[k]=r
    rng=random.Random(seed)
    picks=[]
    for role in ROLES:
        pool=sorted(k for k,r in by_id.items() if r['first_role']==role)
        require(len(pool)>=50,'Too few originals for '+role)
        picks.extend(by_id[k] for k in rng.sample(pool,50))
    rng.shuffle(picks)
    out.mkdir(parents=True,exist_ok=False)
    def save(file,cols,records):
        with (out/file).open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=cols,extrasaction='ignore')
            w.writeheader()
            w.writerows(records)
    save('cross.csv',['file','width','height','first_role','group_id'],picks)
    for role in ROLES:
        save(role+'.csv',['file'],[r for r in picks if r['first_role']!=role])
    meta=dict(seed=seed,original_images=len(rows),source_sha256=digest(path),
              roster_sha256=digest(out/'cross.csv'),unit='image')
    (out/'draw.json').write_text(json.dumps(meta,indent=2)+'\n')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('roster',type=Path)
    p.add_argument('directory',type=Path)
    p.add_argument('--seed',type=int,required=True)
    a=p.parse_args()
    draw(a.roster,a.directory,a.seed)
