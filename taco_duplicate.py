"""Read-only adjudication evidence for the TACO pixel duplicate."""
from collections import Counter
from hashlib import sha256
from math import ceil
from pathlib import Path
import csv, json
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent
DATA = Path.home()/'Final-Year-Project-PDK/data/conference_v2/dev_datasets/taco_official'


def box_iou(a, b):
    w, h = (max(0, min(a[i]+a[i+2], b[i]+b[i+2])-max(a[i], b[i])) for i in (0,1))
    return w*h / (a[2]*a[3]+b[2]*b[3]-w*h)


def mask(polygons, scale=8):
    """Even-odd scan lines per polygon, union of subpixel sample centers."""
    spans = {}
    for poly in polygons:
        if len(poly)<6 or len(poly)%2:
            raise ValueError("Malformed polygon")
        points = list(zip(poly[::2],poly[1::2]))
        edges = list(zip(points, points[1:]+points[:1]))
        for j in range(ceil(min(poly[1::2])*scale-.5), ceil(max(poly[1::2])*scale-.5)):
            y = (j+.5)/scale
            xs = sorted(x1+(y-y1)*(x2-x1)/(y2-y1)
                        for (x1,y1),(x2,y2) in edges if (y1>y)!=(y2>y))
            for a,b in zip(xs[::2],xs[1::2]):
                lo, hi = ceil(scale*a-.5), ceil(scale*b-.5)
                spans[j] = spans.get(j,0) | (((1<<(hi-lo))-1)<<lo)
    return spans


def mask_iou(m,n):
    keys = m.keys() | n.keys()
    intersection = sum((m.get(j,0) & n.get(j,0)).bit_count() for j in keys)
    union = sum((m.get(j,0) | n.get(j,0)).bit_count() for j in keys)
    return intersection / union


def audit():
    doc = json.loads((DATA/'annotations.json').read_text())
    ids = (1173,1305)
    images = {r['id']:r for r in doc['images'] if r['id'] in ids}
    def load(name):
        with (ROOT/name).open() as f:
            return {int(r['image_id']):r for r in csv.DictReader(f)}
    rows, meta = load('taco-candidate.csv'), load('metadata/images.csv')
    cuts = Counter()
    for id_,row in rows.items():
        cuts[meta[id_]['pixel'],row['fold']] += 1
    if len({p for p,f in cuts}) != len(cuts):
        raise ValueError("Pixel duplicate across folds")
    for i in ids:
        path = DATA/'images'/images[i]['file_name']
        with Image.open(path) as im:
            rgb = ImageOps.exif_transpose(im).convert('RGB')
        digest = sha256(f'RGB:{rgb.width}x{rgb.height}:'.encode()+rgb.tobytes()).hexdigest()
        if (digest!=meta[i]['pixel'] or sha256(path.read_bytes()).hexdigest()!=meta[i]['sha256']
                or path.name!=Path(rows[i]['file']).name or rgb.size!=(6000,4000)):
            raise ValueError(f"Changed source {i}")
    if meta[1173]['pixel']!=meta[1305]['pixel'] or rows[1173]['group_id']!=rows[1305]['group_id']:
        raise ValueError("Recheck duplicate membership")
    anns = {a['id']:a for a in doc['annotations'] if a['image_id'] in ids}
    cats = {r['id']:r['name'] for r in doc['categories']}
    if {k:(v['image_id'],cats[v['category_id']]) for k,v in anns.items()} != {
            3636:(1173,'Other plastic wrapper'),4049:(1305,'Other plastic wrapper'),
            4050:(1305,'Unlabeled litter')}:
        raise ValueError("Recheck source annotations")
    a,b = anns[3636],anns[4049]
    m,n = (mask(r['segmentation']) for r in (a,b))
    print(len(rows),len(cuts),rows[1173]['fold'],meta[1173]['pixel'])
    return images,anns,box_iou(a['bbox'],b['bbox']),mask_iou(m,n)


if __name__=='__main__':
    print('box IoU, polygon IoU (8x sampling)',audit()[2:])
