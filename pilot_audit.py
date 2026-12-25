"""Metadata-only check for possible shared source groups. No field pixels."""
from pathlib import Path
from collections import Counter,defaultdict
import csv,json,re,itertools

ROOT=Path(__file__).resolve().parent
P=ROOT.parent/'WasteWise-pilot/pilot400'
F=Path.home()/'Final-Year-Project-PDK/runs/conference_v2/20261220_001500_v2/manifests'


def read(path):
    with path.open(encoding='utf-8-sig') as stream:
        return list(csv.DictReader(stream))


def write(path,rows):
    with path.open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


def author(name):
    key=re.sub(r'\s+',' ',name.strip()).lower()
    return '' if key in {'','anonymous','unknown','none','n/a'} else 'author:'+key


def extract():
    # Record opaque shared keys, not author names. Unknowns must not match.
    names={}
    def key(n):
        return names.setdefault(n,f'a{len(names):04d}') if n else ''
    status={r['sample_id']:r for r in read(ROOT/'metadata/field-status.csv')}
    field=json.loads((F/'field_holdout_manifest.json').read_text())['records']
    pilot=[json.loads(s) for s in (P/'manifest.jsonl').read_text().splitlines()]
    screen={r['filename']:r for r in read(P/'review.csv')}
    calibration={r['id'] for r in read(P/'calibration30.csv')}
    assert len(calibration)==30 and len(screen)==len(pilot)==400 and len(field)==len(status)==861
    rows=[]
    for r in field:
        s=status[r['sample_id']]
        assert r['group_id']==s['group_id']
        rows.append(dict(id=Path(r['filename']).stem,role='field',page=s['page_id'],
                         author_key=key(r['author_id']),group_hint=s['group_id'],status=s['action']))
    for r in pilot:
        s=screen[r['file']]
        assert (r['id'] in calibration)==(s['screen_suggestion']=='calibration_pending')
        rows.append(dict(id=Path(r['file']).stem,role='pilot',page=r['id'],
                         author_key=key(author(r['author'])),group_hint=s['group_hint'],status=s['screen_suggestion']))
    write(ROOT/'metadata/source-keys.csv',rows)
    active=[r for r in field if status[r['sample_id']]['action']=='unverified']
    assert len(active)==len({x['file_sha256'] for x in active})==len({x['exif_pixel_sha256'] for x in active})==688
    pairs=[]
    for a,b in itertools.combinations(active,2):
        distance=(int(a['dhash64_hex'],16)^int(b['dhash64_hex'],16)).bit_count()
        if distance<=6:
            pairs.append(dict(left=Path(a['filename']).stem,right=Path(b['filename']).stem,
                              distance=distance,same_group=int(a['group_id']==b['group_id']),
                              human_review='pending'))
    write(ROOT/'field-neighbors.csv',pairs)


def groups(rows):
    owner={}
    parent={r['id']:r['id'] for r in rows}
    def root(k):
        while k!=parent[k]:
            parent[k]=parent[parent[k]]
            k=parent[k]
        return k
    for r in rows:
        for attr in ['author_key','page','group_hint']:
            if r[attr]:
                k=owner.setdefault((attr,r[attr]),r['id'])
                a,b=sorted([root(k),root(r['id'])])
                parent[b]=a
    return {k:root(k) for k in parent}


def audit(rows):
    comp=groups(rows)
    pilot=[r for r in rows if r['role']=='pilot']
    field=[r for r in rows if r['status']=='unverified']
    calibration=[r for r in pilot if r['status']=='calibration_pending']
    assert len(field)==688 and len(pilot)==400 and len(calibration)==30
    covered={comp[r['id']] for r in field}
    pilot_by_author=defaultdict(list)
    for r in pilot:
        if r['author_key']:
            pilot_by_author[r['author_key']].append(r['id'])
    cal={r['id'] for r in calibration}
    pilot_components={comp[r['id']] for r in pilot}
    cal_components={comp[k] for k in cal}
    flagged=[]
    for r in field:
        c=comp[r['id']]
        if c not in pilot_components:
            continue
        ids=sorted(pilot_by_author[r['author_key']])
        flagged.append(dict(field_id=r['id'],group_id=r['group_hint'],component=c,
                            same_author_pilot='|'.join(ids),same_author_calibration='|'.join(sorted(cal.intersection(ids))),
                            calibration_link=int(c in cal_components),action='review_only'))
    pools=[]
    for r in pilot:
        c=comp[r['id']]
        pools.append(dict(pilot_id=r['id'],component=c,screen=r['status'],field_link=int(c in covered),
                          calibration=int(r['id'] in cal),human_approved=0))
    return flagged,pools


if __name__=='__main__':
    import sys
    if '--extract' in sys.argv:
        extract()
    flags,pools=audit(read(ROOT/'metadata/source-keys.csv'))
    write(ROOT/'source-review.csv',flags)
    write(ROOT/'pilot-status.csv',pools)
    for name,rr in [('all',flags),('direct',[r for r in flags if r['same_author_pilot']]),
                    ('calibration',[r for r in flags if r['calibration_link']])]:
        print(name,len(rr),len({r['group_id'] for r in rr}))
    print(Counter((r['screen'],r['field_link']) for r in pools))
