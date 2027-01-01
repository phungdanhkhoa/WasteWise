"""Sensitivity check on previously retrieved pairs, not a scene classifier."""
from collections import defaultdict
from functools import lru_cache
import csv
import json
import numpy as np
from scene_search import ROOT, ROWS, features, geometry, cv2


def outside(points, boxes, margin=.05):
    keep = np.ones(len(points), dtype=bool)
    x,y = points.T
    for a,b,w,h in boxes:
        keep &= (x<a-margin)|(x>a+w+margin)|(y<b-margin)|(y>b+h+margin)
    return keep


def evaluate():
    doc = json.loads((ROOT.parent/'annotations.json').read_text())
    images = {r['file_name']:r for r in doc['images']}
    meta = {r['file']:r for r in ROWS}
    boxes = defaultdict(list)
    for r in doc['annotations']:
        boxes[r['image_id']].append(r['bbox'])

    @lru_cache(None)
    def get(name):
        im = images[name]
        w,h = im['width'],im['height']
        if cv2.imread(str(ROOT/name),cv2.IMREAD_REDUCED_COLOR_2).shape[:2] != ((h+1)//2,(w+1)//2):
            raise ValueError('Orientation mismatch '+name)
        pts,des,hist = features(meta[name])
        size = np.array([w,h])
        half = (size+1)//2
        shape = np.rint(480*half/max(half))
        norm = np.asarray(boxes[im['id']],float).reshape(-1,4)/np.tile(size,2)
        result = [(pts,des,hist)]
        for margin in (0,.025,.05):
            keep = outside(pts/shape,norm,margin)
            result.append((pts[keep],des[keep],hist))
        return result

    with open('scene-candidates.csv') as f:
        for i,pair in enumerate(csv.DictReader(f),1):
            a,b = get(pair['left']),get(pair['right'])
            full = geometry(a[0],b[0])
            row = dict(pair=i,left=pair['left'],right=pair['right'],
                       saved_inliers=int(pair['inliers']),full_inliers=full[1])
            for tag,left,right in zip(('m0','m025','m05'),a[1:],b[1:]):
                n,k = len(left[0]),len(right[0])
                matches,inliers,area = geometry(left,right)
                ok = min(n,k)>=4
                state = ('flag' if inliers>=5 or matches>=14 else 'below') if ok else 'insufficient'
                for key,value in zip(('left','right','matches','inliers','area','state'),
                                     (n,k,matches if ok else '',inliers if ok else '',area if ok else '',state)):
                    row[tag+'_'+key] = value
            yield row


if __name__=='__main__':
    rows = list(evaluate())
    with open('scene-background.csv','w',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
