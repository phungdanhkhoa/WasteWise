"""Retrieve possible shared scenes on TACO alone. No automatic annotation decisions."""
import csv
import hashlib
from collections import Counter
from pathlib import Path

import cv2
import numpy as np

ROOT = Path.home()/'Final-Year-Project-PDK/data/conference_v2/dev_datasets/taco_official/images'
ROWS = sorted(csv.DictReader(open('metadata/images.csv')), key=lambda x:(int(x['batch']),x['file']))
cv2.setNumThreads(3)
cv2.setRNGSeed(17)


def features(row):
    path = ROOT / row['file']
    assert path.resolve().is_relative_to(ROOT.resolve())
    data = path.read_bytes()
    assert hashlib.sha256(data).hexdigest() == row['sha256']
    rgb = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_REDUCED_COLOR_2)
    scale = 480/max(rgb.shape[:2])
    rgb = cv2.resize(rgb,None,fx=scale,fy=scale,interpolation=cv2.INTER_AREA)
    gray = cv2.cvtColor(rgb,cv2.COLOR_BGR2GRAY)
    pts,des = cv2.SIFT_create(nfeatures=300).detectAndCompute(gray, None)
    if des is None:
        raise ValueError(row['file'])
    des = np.sqrt(des / np.maximum(des.sum(axis=1,keepdims=True),1))
    hsv = cv2.cvtColor(rgb,cv2.COLOR_BGR2HSV)
    hist = cv2.calcHist([hsv],[0,1,2],None,[12,4,5],[0,180,0,256,0,256]).ravel()
    return np.float32([k.pt for k in pts]),des,np.sqrt(hist/hist.sum())


def search(items):
    pairs = set()
    def add(i,j):
        if i != j:
            pairs.add(tuple(sorted((int(i),int(j)))))
    # Capture neighbors plus color neighbors and nearest-neighbor votes for local features.
    hist = np.stack([x[2] for x in items])
    similarity = hist @ hist.T
    for i,row in enumerate(ROWS):
        for j in range(i+1,min(len(items),i+6)):
            add(i,j)
        for j in np.argsort(-similarity[i])[:11]:
            add(i,j)
    db = np.vstack([x[1][:80] for x in items])
    owner = np.concatenate([np.full(len(x[1][:80]),i) for i,x in enumerate(items)])
    tree = cv2.flann_Index(db,dict(algorithm=1,trees=4))
    for i,(_,desc,_) in enumerate(items):
        idx,_ = tree.knnSearch(desc[:80],4,params=dict(checks=48))
        votes = Counter(int(j) for j in owner[idx.ravel()] if j!=i)
        for j,n in votes.most_common(8):
            if n>=3:
                add(i,j)
    return sorted(pairs)


def geometry(a,b):
    p,d,_ = a
    q,e,_ = b
    if min(len(d),len(e))<4:
        return 0,0,0
    matches = cv2.BFMatcher().knnMatch(d,e,k=2)
    good = {m.trainIdx:m.queryIdx for m,n in reversed(matches) if m.distance<.75*n.distance}
    if len(good)<4:
        return len(good),0,0
    left = p[list(good.values())]
    right = q[list(good)]
    _,mask = cv2.estimateAffinePartial2D(left,right,method=cv2.RANSAC,ransacReprojThreshold=4)
    if mask is None:
        return len(good),0,0
    keep = mask.ravel()>0
    spread = min(cv2.contourArea(cv2.convexHull(z[keep])) for z in (left,right))
    return len(good),int(keep.sum()),round(spread,1)


if __name__=='__main__':
    items=[]
    for i,row in enumerate(ROWS):
        items.append(features(row))
        if i%200==0:print(i,flush=True)
    pairs = search(items)
    print('candidates',len(pairs),flush=True)
    flags = []
    for i,j in pairs:
        good,n,spread=geometry(items[i],items[j])
        if n>=5 or good>=14:
            flags.append((ROWS[i]['file'],ROWS[j]['file'],good,n,spread))
    with open('scene-candidates.csv','w') as f:
        w=csv.writer(f)
        w.writerow(['left','right','ratio_matches','inliers','area_px2'])
        w.writerows(sorted(flags,key=lambda r:(-r[3],-r[4],r[:2])))
    print('flags',len(flags))
