"""Recount TACO for CITA without changing the historical rehearsal or source files."""
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import csv
import json

ROOT = Path(__file__).resolve().parent
DATA = Path.home()/'Final-Year-Project-PDK/data/conference_v2/dev_datasets/taco_official'
LABELS = ('plastic', 'glass', 'metal', 'paper', 'cardboard', 'ignore')


def read(name):
    with (ROOT/name).open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def write(path, rows):
    with path.open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=rows[0], lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def build(source=DATA, dest=ROOT/'cita'):
    raw = json.loads((source/'annotations.json').read_bytes())
    mapping = {r['category']: r['proposed'] for r in read('mapping.csv')}
    names = {r['id']:r['name'] for r in raw['categories']}
    files = {r['id']:r['file_name'] for r in raw['images']}
    counts = defaultdict(Counter)
    for ann in raw['annotations']:
        counts[ann['image_id']][mapping[names[ann['category_id']]]] += 1
    rows, groups, hashes = [], {}, set()
    for r in read('taco-candidate.csv'):
        i = int(r['image_id'])
        if i == 1173:
            continue
        part, group = int(r['fold']), r['group_id']
        if files[i] != r['file'] or groups.setdefault(group, part) != part:
            raise ValueError('Inconsistent source file or split group')
        digest = sha256((source/'images'/files[i]).read_bytes()).hexdigest()
        if digest in hashes or not set(counts[i]) <= set(LABELS):
            raise ValueError('Duplicate file or unmapped category')
        hashes.add(digest)
        rows.append(dict(image_id=i, file=r['file'], group_id=group, part=part,
                         sha256=digest, **{c:counts[i][c] for c in LABELS}))
    if len(rows) != 1388 or 1305 not in {r['image_id'] for r in rows}:
        raise ValueError('Unexpected TACO inventory')
    summary = []
    for p in (0, 1, 2, 'total'):
        subset = [r for r in rows if p == 'total' or r['part'] == p]
        summary.append(dict(part=p, images=len(subset), groups=len({r['group_id'] for r in subset}),
                            **{c:sum(r[c] for r in subset) for c in LABELS}))
    dest.mkdir(exist_ok=True)
    write(dest/'images.csv', rows)
    write(dest/'counts.csv', summary)
    inputs = [ROOT/'mapping.csv', ROOT/'taco-candidate.csv', source/'annotations.json',
              dest/'images.csv', dest/'counts.csv']
    (dest/'inventory.json').write_text(json.dumps(dict(
        status='provisional', excluded=[1173], retained_duplicate=1305,
        license_1305={'title':'000000','credit':'pedro proenza',
                      'source':'https://www.flickr.com/photos/161647545@N08/46958400482/',
                      'terms':'https://creativecommons.org/licenses/by/2.0/'},
        pending=['Metal lid review', 'scene group review'],
        sha256={p.name:sha256(p.read_bytes()).hexdigest() for p in inputs}), indent=2)+'\n')
    return summary


if __name__ == '__main__':
    print(build())
