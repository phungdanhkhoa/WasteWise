"""Coordinator-only, pre-annotation alias and cross-review preparation (draft).

No inference, auto-labeling, or screening. Outputs are local; keep private keys
and original identifiers away from annotators. Approval references are records
of human decisions, not digital signatures.
"""
from pathlib import Path
import argparse
import csv
import json
import os
import random
import re
import secrets

from agreement import LABELS, ROLES, digest, require, token

ROOT = Path(__file__).resolve().parent
KEY_COLS = ('alias', 'file', 'relative_path', 'width', 'height', 'sha256',
            'first_role', 'group_id')
CROSS_COLS = ('file', 'width', 'height', 'first_role', 'group_id')
ALIAS = re.compile(r'^(img_[0-9a-f]{32})(?:[._-](?:jpg|jpeg|png))?(?:\.rf\.[a-zA-Z0-9]+)?\.(jpg|jpeg|png)$', re.I)


def rows(path):
    with Path(path).open(encoding='utf-8-sig', newline='') as file:
        return list(csv.DictReader(file))


def save(path, cols, records):
    with path.open('x', newline='', encoding='utf-8') as file:
        writer = csv.DictWriter(file, fieldnames=cols, extrasaction='ignore')
        writer.writeheader()
        writer.writerows(records)


def json_save(path, data):
    with path.open('x', encoding='utf-8') as file:
        json.dump(data, file, indent=2)
        file.write('\n')


def validated_assignment(review, assignment, approval, *, screening=None):
    """Check an explicit human approval and freeze eligible first-role roster."""
    screening = ROOT/'screening.csv' if screening is None else Path(screening)
    a = json.loads(Path(approval).read_text(encoding='utf-8'))
    require(a.get('approved_by_supervisor') is True
            and isinstance(a.get('approval_reference'), str)
            and a['approval_reference'].strip(), 'Supervisor approval required')
    inputs = {'screening_sha256': digest(screening), 'review_sha256': digest(review),
              'assignment_sha256': digest(assignment)}
    require(all(a.get(k) == v for k, v in inputs.items()), 'Approval hash mismatch')

    canonical = {r['id']: r for r in rows(screening)}
    decisions = {}
    for r in rows(review):
        k = r['id']
        require(k in canonical and k not in decisions, 'Unknown or repeated review ID')
        require(all(r[f] == canonical[k][f] for f in ('group_id', 'license', 'source')),
                'Reviewed provenance differs from locked screening queue')
        require(r['decision'] in ('keep', 'drop') and r['reason'].strip()
                and r['reviewer'].strip(), 'Incomplete human screening decision')
        classes = r['classes'].split('|') if r['classes'] else []
        require(all(c in LABELS for c in classes) and len(set(classes)) == len(classes),
                'Unexpected screening class')
        require(r['decision'] == 'drop' or classes, 'Missing keep classes')
        decisions[k] = r
    require(set(decisions) == set(canonical), 'Incomplete human screening export')

    seen, roster = set(), []
    for r in rows(assignment):
        f = r['file']
        k = token(f)
        require(k not in seen and k in decisions and decisions[k]['decision'] == 'keep',
                'Assignment must use unique human-approved keep rows')
        require(Path(f).name == f and re.fullmatch(k + r'\.(?:jpg|jpeg|png)', f, re.I),
                'Use original file basename')
        require(decisions[k]['group_id'] == r['group_id'], 'Assignment group mismatch')
        require(r['first_role'] in ROLES and int(r['width']) > 0 and int(r['height']) > 0
                and re.fullmatch('[0-9a-f]{64}', r['sha256']), 'Invalid first-pass assignment')
        rel = r.get('relative_path') or f
        rp = Path(rel)
        require(not rp.is_absolute() and '..' not in rp.parts and rp.name == f,
                'Invalid relative source path')
        seen.add(k)
        roster.append(dict(r, relative_path=rel))
    require(all(sum(r['first_role'] == role for r in roster) >= 50 for role in ROLES),
            'Need at least 50 eligible originals per first annotator')
    require(inputs == {'screening_sha256': digest(screening), 'review_sha256': digest(review),
                       'assignment_sha256': digest(assignment)}, 'Inputs changed')
    return roster, inputs, a['approval_reference']


def prepare(review, assignment, approval, output, *, screening=None):
    output = Path(output)
    roster, provenance, ref = validated_assignment(review, assignment, approval,
                                                  screening=screening)
    keys = [dict(r, alias='img_' + secrets.token_hex(16) + Path(r['file']).suffix.lower())
            for r in roster]
    require(len({r['alias'] for r in keys}) == len(keys), 'Alias collision')
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    private = output/'private'
    private.mkdir(mode=0o700)
    save(private/'key.csv', KEY_COLS, keys)
    os.chmod(private/'key.csv', 0o600)
    keys.sort(key=lambda row: row['alias'])
    save(private/'aliases.csv', ('alias',), keys)
    for role in ROLES:
        save(output/(role+'.csv'), ('alias',), (r for r in keys if r['first_role'] == role))

    json_save(private/'lock.json', dict(provenance, key_sha256=digest(private/'key.csv'),
              approval_reference=ref, rosters=roster_hashes(output)))


def roster_hashes(folder):
    files = ['private/aliases.csv'] + [role+'.csv' for role in ROLES]
    return {name: digest(folder/name) for name in files}


def verify_roster(private, path, *, cross=False):
    private, path = Path(private).resolve(), Path(path).resolve()
    base = path.parent.parent if path.name == 'aliases.csv' else path.parent
    require((base/'private' == private) != cross, 'Wrong assignment phase')
    lock = base/'private'/('draw.json' if cross else 'lock.json')
    record = json.loads(lock.read_text())
    require(record['key_sha256'] == digest(private/'key.csv'), 'Wrong assignment key')
    if cross:
        require(record['cross_sha256'] == digest(base/'private/cross.csv'), 'Cross list changed')
    name = path.relative_to(base).as_posix()
    require(record['rosters'].get(name) == digest(path), 'Alias roster changed')
    return record


def load_key(private):
    private = Path(private)
    lock = json.loads((private/'lock.json').read_text())
    key_path = private/'key.csv'
    require(digest(key_path) == lock['key_sha256'], 'Private alias key changed')
    out, ids = {}, set()
    for r in rows(key_path):
        alias, k = r['alias'], token(r['file'])
        m = ALIAS.fullmatch(alias)
        require(m is not None and alias == m[1]+'.'+m[2]
                and m[1] not in ids and alias not in out, 'Invalid/repeated alias')
        ids.add(m[1]); out[alias] = r
    require(len({token(r['file']) for r in out.values()}) == len(out), 'Repeated original')
    return out


def coco_aliases(data, key):
    seen, ids = set(), set()
    for image in data['images']:
        require(type(image.get('id')) is int and image['id'] not in ids, 'Invalid or repeated image ID')
        ids.add(image['id'])
        m = ALIAS.fullmatch(Path(image['file_name']).name)
        require(m is not None, 'Unexpected COCO alias')
        a = m[1].lower()+'.'+m[2].lower()
        require(a in key and a not in seen, 'Unknown or repeated COCO alias')
        row = key[a]
        require((image['width'], image['height']) == (int(row['width']), int(row['height'])),
                'COCO dimensions changed')
        seen.add(a)
    return seen


def draw(private, complete, first_coco, output, seed):
    """Draw 50 independently completed images from each approved first role."""
    key = load_key(private)
    complete_sha = digest(complete)
    observed, done = set(), set()
    for r in rows(complete):
        alias = r['alias']
        require(alias in key and alias not in observed, 'Unknown or repeated completion ID')
        require(r['status'] in ('complete', 'pending'), 'Invalid first-pass completion status')
        observed.add(alias)
        if r['status'] == 'complete':
            done.add(alias)
    require(observed == set(key), 'Completion log must cover frozen assignment')
    first_sha = digest(first_coco)
    first_data = json.loads(first_coco.read_text(encoding='utf-8-sig'))
    exported = coco_aliases(first_data, key)
    require(done <= exported, 'First COCO missing completed images')
    require(digest(first_coco) == first_sha, 'First COCO changed')
    rng = random.Random(seed)
    picks = []
    for role in ROLES:
        pool = sorted(a for a in done if key[a]['first_role'] == role)
        require(len(pool) >= 50, 'Too few completed originals for '+role)
        picks.extend(rng.sample(pool, 50))
    rng.shuffle(picks)
    require(digest(complete) == complete_sha and digest(first_coco) == first_sha,
            'Completion log or first COCO changed')
    output = Path(output)
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    restricted = output/'private'
    restricted.mkdir(mode=0o700)
    save(restricted/'cross.csv', CROSS_COLS, (key[a] for a in picks))
    save(restricted/'aliases.csv', ('alias',), (key[a] for a in picks))
    for role in ROLES:
        save(output/(role+'.csv'), ('alias',),
             (key[a] for a in picks if key[a]['first_role'] != role))
    json_save(restricted/'draw.json', dict(seed=seed, unit='image', rosters=roster_hashes(output),
              first_aliases=sorted(exported),
              eligible=len(key), completed=len(done), sampled=len(picks),
              completion_sha256=complete_sha, first_coco_sha256=first_sha,
              key_sha256=digest(Path(private)/'key.csv'),
              cross_sha256=digest(restricted/'cross.csv')))


def package(private, alias_csv, source_root, output, *, cross=False):
    """Copy unchanged bytes to opaque names only; no labels are copied."""
    key = load_key(private)
    require(Path(alias_csv).name in {r+'.csv' for r in ROLES}, 'Need a role roster')
    verify_roster(private, alias_csv, cross=cross)
    aliases = rows(alias_csv)
    verify_roster(private, alias_csv, cross=cross)
    source_root, output = Path(source_root).resolve(), Path(output)
    seen, sources = set(), []
    for r in aliases:
        require(set(r) == {'alias'}, 'Share only a one-column alias roster')
        a = r['alias']
        require(a in key and a not in seen, 'Unknown/repeated package alias')
        seen.add(a)
        p = (source_root/key[a]['relative_path']).resolve()
        require(p.is_relative_to(source_root) and p.is_file(), 'Source unavailable/outside root')
        require(digest(p) == key[a]['sha256'], 'Original bytes changed')
        sources.append((a, p))
    require(sources, 'Empty package')
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    for a, p in sources:
        target = output/a
        with target.open('xb') as file:
            file.write(p.read_bytes())
        require(digest(target) == key[a]['sha256'], 'Copied bytes changed')


def restore(private, coco, aliases, output):
    """Coordinator-only restore to original file names for agreement.py."""
    key = load_key(private)
    source = Path(coco)
    original_sha = digest(source)
    data = json.loads(source.read_text(encoding='utf-8-sig'))
    seen = coco_aliases(data, key)
    if Path(aliases).name == 'draw.json':
        draw_path = Path(aliases)
        record = verify_roster(private, draw_path.parent/'aliases.csv', cross=True)
        require(draw_path.resolve() == draw_path.parent.resolve()/'draw.json', 'Wrong draw file')
        require(original_sha == record['first_coco_sha256'], 'First COCO changed since draw')
        expected = set(record['first_aliases'])
    else:
        expected = {r['alias'] for r in rows(aliases)}
        verify_roster(private, aliases, cross=Path(aliases).name == 'aliases.csv')
    require(seen == expected, 'COCO export missing expected images or contains extras')
    for image in data['images']:
        m = ALIAS.fullmatch(Path(image['file_name']).name)
        require(m is not None, 'Unexpected COCO alias')
        a = m[1].lower()+'.'+m[2].lower()
        image['file_name'] = key[a]['file']
    require(digest(source) == original_sha, 'Original COCO changed')
    json_save(Path(output), data)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='command', required=True)
    for cmd, names in {
        'prepare': ['review', 'assignment', 'approval', 'output'],
        'draw': ['private', 'complete', 'first_coco', 'output'],
        'package': ['private', 'aliases', 'source', 'output'],
        'restore': ['private', 'coco', 'aliases', 'output'],
    }.items():
        parser = sub.add_parser(cmd)
        for name in names:
            parser.add_argument(name, type=Path)
        if cmd == 'package':
            parser.add_argument('--cross', action='store_true')
        if cmd == 'draw':
            parser.add_argument('--seed', type=int, required=True)
    a = p.parse_args()
    if a.command == 'prepare':
        prepare(a.review, a.assignment, a.approval, a.output)
    elif a.command == 'draw':
        draw(a.private, a.complete, a.first_coco, a.output, a.seed)
    elif a.command == 'package':
        package(a.private, a.aliases, a.source, a.output, cross=a.cross)
    else:
        restore(a.private, a.coco, a.aliases, a.output)


if __name__ == '__main__':
    main()
