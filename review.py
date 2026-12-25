import csv,json
from pathlib import Path
D=Path.home()/'Final-Year-Project-PDK/data/conference_v2'
images={r['candidate_id']:Path.home()/'Final-Year-Project-PDK'/r['clean_image_relpath'] for r in csv.DictReader((D/'field_review/all_candidates_review.csv').open())}
rows=sorted(csv.DictReader(open('screening.csv')),key=lambda r:(r['id']!='wc_org_36544443',r['group_id']))
assert len({r['id'] for r in rows})==688 and all(images[r['id']].exists() for r in rows)
for r in rows:r['path']=images[r['id']].as_uri()
ref=D/'dev_datasets/taco_official/images/batch_5/000100.JPG'
assert ref.exists()
Path('Review.html').write_text(Path('review.template').read_text().replace('DATA_HERE',json.dumps(rows).replace('</','<\\/')).replace('REF_HERE',ref.as_uri()))
