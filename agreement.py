"""First-pass agreement from two complete COCO exports, without opening images."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
import math
from pathlib import Path
import re

from crops import CLASSES,CFG,match

LABELS=(*CLASSES,'ignore')
ROLES=('student','supervisor')
FILE=re.compile(r'^(ww_\d+|wc_[a-z]+_\d+)(?:[._-](?:jpg|jpeg|png))?(?:\.rf\.[a-zA-Z0-9]+)?\.(?:jpg|jpeg|png)$',re.I)


def require(condition,message):
    if not condition:
        raise ValueError(message)


def token(filename):
    m=FILE.fullmatch(Path(filename).name)
    require(m is not None,f'Unexpected image name: {filename}')
    return m[1].lower()


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_roster(path,phase):
    with path.open(encoding='utf-8-sig') as f:
        rows=list(csv.DictReader(f))
    roster={}
    for r in rows:
        k=token(r['file'])
        require(k not in roster,'Repeated roster ID')
        w,h=int(r['width']),int(r['height'])
        require(w>0 and h>0,'Invalid roster dimensions')
        role=r.get('first_role','student')
        require(role in ROLES,'Unknown first annotator')
        roster[k]=(w,h,role)
    if phase=='pilot':
        with Path(__file__).with_name('pilot-status.csv').open() as f:
            expected={r['pilot_id'] for r in csv.DictReader(f) if r['calibration']=='1'}
        require(len(roster)==30 and set(roster)==expected,'Expected the same 30 calibration images')
        with Path(__file__).with_name('calibration-roster.csv').open(encoding='utf-8-sig') as f:
            calibration={token(r['file']):(int(r['width']),int(r['height']),r['sha256'])
                         for r in csv.DictReader(f)}
        for r in rows:
            k=token(r['file'])
            require((*roster[k][:2],r.get('sha256'))==calibration.get(k),
                    f'Calibration dimensions or SHA-256 differ: {k}')
        require(all(v[2]=='student' for v in roster.values()),'Use student export first for pilot')
    else:
        with Path(__file__).with_name('screening.csv').open() as f:
            eligible={r['id']:r['group_id'] for r in csv.DictReader(f)}
        require(roster.keys()<=eligible.keys() and all('first_role' in r for r in rows),'Unexpected cross-review roster')
        for r in rows:
            k=token(r['file'])
            require(r.get('group_id')==eligible[k],f'Cross-review group differs from screening: {k}')
        require(Counter(r[2] for r in roster.values())==dict.fromkeys(ROLES,50),'Need 50 originals per reviewer')
    return roster


def parse(data,roster,allow_extra=False):
    categories={}
    for r in data['categories']:
        name=r['name'].strip().lower()
        require(r['id'] not in categories,'Duplicate category ID')
        categories[r['id']]=name
    images={}
    seen=set()
    for r in data['images']:
        k=token(r['file_name'])
        require(k not in seen and r['id'] not in images,'Duplicate image')
        seen.add(k)
        images[r['id']]=k
        if k in roster:
            require((r['width'],r['height'])==roster[k][:2],f'Dimensions changed: {k}')
    require(seen>=roster.keys() and (allow_extra or seen==roster.keys()),'Incomplete or unexpected image set')
    out={k:{} for k in roster}
    ids=set()
    for a in data['annotations']:
        i=a['id']
        require(type(i) is int and i not in ids and a['image_id'] in images,'Invalid annotation ID or image')
        ids.add(i)
        k=images[a['image_id']]
        if k not in roster:
            continue
        label=categories.get(a['category_id'])
        require(label in LABELS and a.get('iscrowd',0)==0,'Unexpected class or crowd region')
        w,h,_=roster[k]
        x,y,bw,bh=a['bbox']
        require(all(type(v) in (int,float) and math.isfinite(v) for v in (x,y,bw,bh))
                and bw>0 and bh>0 and x>=0 and y>=0 and x+bw<=w+1e-6 and y+bh<=h+1e-6,
                f'Invalid bbox {k}/{i}')
        out[k][i]=(label,(x,y,x+bw,y+bh))
    return out


def compare(roster,first,second):
    require(CFG['match_iou']==.5,'Unexpected match threshold')
    pairs=[]
    cm=Counter()
    totals=Counter()
    empty=[]
    for k in sorted(roster):
        left,right=first[k],second[k]
        if roster[k][2]=='supervisor':
            left,right=right,left
        totals.update(student=len(left),supervisor=len(right))
        if not left and not right:
            empty.append(k)
        a={i:r[1] for i,r in left.items()}
        b={i:r[1] for i,r in right.items()}
        for _,i,j,t in match(a,b):
            one=left[i][0] if i is not None else ''
            two=right[j][0] if j is not None else ''
            if one and two:
                cm[one,two]+=1
                status='agree' if one==two else 'class_disagreement'
            else:
                status='student_only' if one else 'supervisor_only'
            pairs.append(dict(image_id=k,student_id=i,supervisor_id=j,student=one,supervisor=two,
                              iou=t if one and two else None,status=status))
    n=sum(cm.values())
    diag=sum(cm[c,c] for c in LABELS)
    expected=sum(sum(cm[c,d] for d in LABELS)*sum(cm[d,c] for d in LABELS) for c in LABELS)
    kappa=(n*diag-expected)/(n*n-expected) if n*n!=expected else None
    rate=2*n/sum(totals.values()) if sum(totals.values()) else None
    confused=Counter()
    for (a,b),count in cm.items():
        if a!=b:
            confused[tuple(sorted([a,b]))]+=count
    result=dict(images=len(roster),both_empty=empty,boxes=dict(totals),matched=n,
                unmatched={role:totals[role]-n for role in ROLES},
                symmetric_match_rate=rate,
                directional_match_rate={r:n/totals[r] if totals[r] else None for r in ROLES},
                mean_matched_iou=sum(p['iou'] for p in pairs if p['iou'] is not None)/n if n else None,
                observed_label_agreement=diag/n if n else None,first_pass_kappa=kappa,
                confusion_student_rows={c:{d:cm[c,d] for d in LABELS} for c in LABELS},
                confused_pairs=[dict(labels=list(ab),count=v) for ab,v in confused.most_common()],
                check_matching=rate is None or rate<.85,check_labels=kappa is None or kappa<.8)
    return result,pairs


def run(phase,roster_path,first_path,second_path,out):
    require(not first_path.samefile(second_path),'Two separate exports required')
    sources={'roster':roster_path,'first':first_path,'second':second_path}
    hashes={k:digest(v) for k,v in sources.items()}
    roster=load_roster(roster_path,phase)
    first=parse(json.loads(first_path.read_text(encoding='utf-8-sig')),roster,phase=='cross')
    second=parse(json.loads(second_path.read_text(encoding='utf-8-sig')),roster)
    report,pairs=compare(roster,first,second)
    require(hashes=={k:digest(v) for k,v in sources.items()},'Inputs changed')
    report.update(phase=phase,sha256=hashes,identical_exports=hashes['first']==hashes['second'],
                  provenance='independence and completion need human confirmation')
    out.mkdir(parents=True,exist_ok=False)
    (out/'first-pass.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    with (out/'pairs.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames='image_id student_id supervisor_id student supervisor iou status'.split())
        writer.writeheader()
        writer.writerows(pairs)
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase',choices=['pilot','cross'])
    for arg in ['roster','first','second','output']:
        parser.add_argument(arg,type=Path)
    args=parser.parse_args()
    print(json.dumps(run(args.phase,args.roster,args.first,args.second,args.output),indent=2))
