"""Build a separate human-only field-review page from the existing metadata."""
import json
from collections import defaultdict
from pathlib import Path
from pilot_audit import ROOT, P, read


def build():
    project = Path.home()/'Final-Year-Project-PDK'
    data = project/'data/conference_v2'
    images = {r['candidate_id']: project/r['clean_image_relpath']
              for r in read(data/'field_review/all_candidates_review.csv')}
    rows = sorted(read(ROOT/'screening.csv'),
                  key=lambda r: (r['id'] != 'wc_org_36544443', r['group_id']))
    assert len(rows) == len({r['id'] for r in rows}) == 688
    refs = defaultdict(list)
    def add(k, label, path):
        if not path.is_file():
            raise FileNotFoundError(path)
        refs[k].append([label, path.as_uri()])
    add('wc_org_36544443', 'TACO · batch_5/000100.JPG · dHash 6',
        data/'dev_datasets/taco_official/images/batch_5/000100.JPG')
    for pair in read(ROOT/'field-neighbors.csv'):
        a, b = pair['left'], pair['right']
        group = 'cùng nhóm' if pair['same_group'] == '1' else 'khác nhóm'
        for k, j in ((a, b), (b, a)):
            add(k, f"{j} · {group} · dHash {pair['distance']}", images[j])
    warnings = {}
    for r in read(ROOT/'source-review.csv'):
        k = r['field_id']
        warnings[k] = len(r['same_author_pilot'].split('|'))
        if r['same_author_calibration']:
            for ref in r['same_author_calibration'].split('|'):
                add(k, f'{ref} · cùng tên tác giả với ảnh gán thử', P/'images'/(ref+'.jpg'))
    for row in rows:
        path = images[row['id']]
        if not path.is_file():
            raise FileNotFoundError(path)
        row['path'] = path.as_uri()
    assert set(refs) | set(warnings) <= {r['id'] for r in rows}
    template = (ROOT/'review-ai-draft.template').read_text()
    for key, value in [('DATA_HERE', rows), ('REFERENCES_HERE', refs), ('WARNINGS_HERE', warnings)]:
        template = template.replace(key, json.dumps(value).replace('</', '<\\/'))
    # Separate file. Never open or replace either human-only review page.
    (ROOT/'Review-ai-draft.html').write_text(template)
    print(len(rows), 'AI-assisted draft candidate rows;', len(warnings), 'author flags;',
          len(refs), 'rows with comparisons; no source images opened.')


if __name__ == '__main__':
    build()
