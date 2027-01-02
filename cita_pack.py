"""Build a small private Colab smoke package. No training or uploads."""
from cita_data import DATA, ROOT, LABELS, read, sha256, json
from collections import Counter, defaultdict
from PIL import Image, ImageOps
import io
import zipfile


def pack():
    inventory = json.loads((ROOT/'cita/inventory.json').read_text())
    for path in (ROOT/'mapping.csv', ROOT/'cita/images.csv', DATA/'annotations.json'):
        if sha256(path.read_bytes()).hexdigest() != inventory['sha256'][path.name]:
            raise ValueError(f'Rebuild inventory for {path.name}')
    source = json.loads((DATA/'annotations.json').read_bytes())
    previous = json.loads((ROOT/'trial-grouped.json').read_bytes())['folds']
    images = {r['id']:r for r in source['images']}
    mapping = {r['category']:r['proposed'] for r in read('mapping.csv')}
    cats = {r['id']:r['name'] for r in source['categories']}
    objects = defaultdict(list)
    for box in source['annotations']:
        objects[str(box['image_id'])].append(box)
    rows = {r['image_id']:r for r in read('cita/images.csv')}
    manifest = []
    target = ROOT/'local/WasteWise-smoke.zip'
    target.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(target, 'w') as z:
        for part, ids in enumerate(previous):
            n = 0
            for k in ids:
                if k not in rows or any(cats[a['category_id']]=='Metal lid' for a in objects[k]):
                    continue
                row = rows[k]
                assert int(row['part']) == part
                path = DATA/'images'/row['file']
                assert sha256(path.read_bytes()).hexdigest() == row['sha256']
                im = ImageOps.exif_transpose(Image.open(path)).convert('RGB')
                w,h = im.size
                assert (w,h) == (images[int(k)]['width'],images[int(k)]['height'])
                labels = []
                for a in objects[k]:
                    label = mapping[cats[a['category_id']]]
                    x,y,u,v = a['bbox']
                    x2,y2 = min(x+u,w),min(y+v,h)
                    x,y = max(0,x),max(0,y)
                    assert x2>x and y2>y
                    labels.append([LABELS.index(label), (x+x2)/(2*w), (y+y2)/(2*h),
                                   (x2-x)/w, (y2-y)/h])
                assert Counter(LABELS[a[0]] for a in labels) == Counter({c:int(row[c]) for c in LABELS})
                im.thumbnail((640,640))
                buf = io.BytesIO()
                im.save(buf, format='PNG')
                z.writestr(zipfile.ZipInfo(f'images/{part}/{k}.png'), buf.getvalue())
                manifest.append(dict(id=k, group=row['group_id'], part=part, labels=labels))
                n += 1
                if n == 8:
                    break
            assert n == 8
        z.writestr(zipfile.ZipInfo('smoke.json'), json.dumps(manifest))
    print(target, target.stat().st_size, sha256(target.read_bytes()).hexdigest())


if __name__ == '__main__':
    pack()
