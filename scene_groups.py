"""Conservative grouping from numbered TACO previews plus independent links."""
import csv
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from PIL import Image

# Zero-based block starts in scene_grid.py, sorted by filename within each batch.
# Keep uncertain sequences together. These are AI preview judgments only.
CUTS={
 1:[0,5,8,28,51,67,70,75,80,89],
 2:[0,14,22,30,46,59,72],
 3:[0,8,16,28,33,40,47,51,61,66,75,82],
 4:[0,27,29,76,80],
 5:[0,12,20,30,43,52,60,80,85,95,101],
 6:[0], # repeated tabletop, bottles, paths and lake views interleaved
 7:[0,11,22,27,40,58,72,79,82,89,108],
 8:[0,10,17,23,33,50,60,74,89],
 9:[0,10,46,63,73,84],
 10:[0,10,18,24,37,41,76,84,90],
 11:[0,19,27,34,43,81],
 12:[0,15,20,35,40,50,60,67],
 13:[0,14,24,41,53,65,70,78],
 14:[0,18,29,44,51,69,83],
 15:[0,14,25,40,57,72]
}
def build(rows):
    bybatch=defaultdict(list)
    byname={r['file']:r for r in rows}
    assert len(byname)==len(rows)==1389
    parent={k:k for k in byname}
    def root(k):
        while k!=parent[k]:
            parent[k]=parent[parent[k]]
            k=parent[k]
        return k
    def join(a,b):
        lo,hi=sorted([root(a),root(b)])
        parent[hi]=lo
    for r in rows:
        bybatch[int(r['batch'])].append(r['file'])
    for batch,files in bybatch.items():
        files.sort()
        assert max(CUTS[batch])<len(files)
        for i,k in enumerate(files):
            if i in CUTS[batch]:
                start=k
            join(start,k)
            byname[k]['preview_index']=i
            byname[k]['preview_block']=start
    for path in ['metadata/review_pairs.csv','scene-links.csv','scene-candidates.csv','metadata/time-pairs.csv']:
        with open(path) as f:
            pairs=list(csv.DictReader(f))
        for pair in pairs:
            join(pair['left'],pair['right'])
    # Non-contiguous returns to the same setting seen on the contact sheets.
    for batch,anchors in [(1,[28,67,78]),(3,[8,29,40,82]),(4,[0,29]),(5,[60,80,85,101]),
                           (7,[40,66]),(10,[41,84])]:
        for j in anchors[1:]:
            join(bybatch[batch][anchors[0]],bybatch[batch][j])
    for name,r in byname.items():
        r['group_id']='scene_'+byname[root(name)]['image_id']


def times():
    base=Path.home()/'Final-Year-Project-PDK/data/conference_v2/dev_datasets/taco_official/images'
    devices=defaultdict(list)
    for row in csv.DictReader(open('metadata/images.csv')):
        with Image.open(base/row['file']) as im:
            meta=im.getexif()
            try:
                dt=datetime.strptime(meta[306],'%Y:%m:%d %H:%M:%S')
            except (KeyError,ValueError,TypeError):
                continue
            if meta.get(272):
                devices[meta[272]].append((dt,row['file']))
    with open('metadata/time-pairs.csv','w') as f:
        w=csv.writer(f)
        w.writerow(['left','right','seconds'])
        for group in devices.values():
            group.sort()
            for (a,left),(b,right) in zip(group,group[1:]):
                gap=int((b-a).total_seconds())
                if gap<600:
                    w.writerow([left,right,gap])

if __name__=='__main__':
    times()
