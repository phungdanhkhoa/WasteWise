"""Geometry uses continuous xyxy in the EXIF-corrected original image."""
import json
import math
import random
from pathlib import Path

CFG = json.loads(Path(__file__).with_name('protocol.json').read_text())
CLASSES = CFG['classes']
BG = CFG['rejection']


def area(box):
    x, y, r, b = box
    if not all(map(math.isfinite, box)) or r <= x or b <= y:
        raise ValueError(f'Invalid box {box}')
    return (r - x) * (b - y)


def iou(a, b):
    overlap = math.prod(max(0, min(a[k+2], b[k+2]) - max(a[k], b[k])) for k in (0, 1))
    return overlap / (area(a) + area(b) - overlap)


def clip(box, size):
    area(box)
    w, h = size
    out = (max(0, box[0]), max(0, box[1]), min(w, box[2]), min(h, box[3]))
    if out[0] >= out[2] or out[1] >= out[3]:
        return None
    return out


def padded(box, size):
    box = clip(box, size)
    if not box:
        raise ValueError('Outside image')
    x, y, r, b = box
    p = CFG['pad_px']
    return clip((math.floor(x)-p, math.floor(y)-p, math.ceil(r)+p, math.ceil(b)+p), size)


def view(image, box):
    from PIL import Image
    n = CFG['input_px']
    return image.crop(padded(box, image.size)).resize((n,n), Image.Resampling.BILINEAR)


def match(gt, det, ignored=()):
    """One image. Dicts from string ID to unpadded xyxy. Filter confidence upstream."""
    threshold = CFG['match_iou']
    links = []
    best = {d: 0 for d in det}
    for box in (*gt.values(), *det.values(), *ignored):
        area(box)
    for g, a in gt.items():
        for d, b in det.items():
            overlap = iou(a, b)
            best[d] = max(best[d], overlap)
            if overlap >= threshold:
                links.append((-overlap, g, d))
    seen_g, seen_d = set(), set()
    for neg, g, d in sorted(links):
        if g not in seen_g and d not in seen_d:
            seen_g.add(g)
            seen_d.add(d)
            yield ('matched', g, d, -neg)
    for g in sorted(set(gt) - seen_g):
        yield ('missed', g, None, None)
    for d in sorted(set(det) - seen_d):
        reason = 'unmatched'
        if best[d] >= threshold:
            reason = 'duplicate'
        elif any(iou(det[d], b) > 0 for b in ignored):
            reason = 'ignore_overlap'
        yield (reason, None, d, best[d])


def residual(gt, det):
    area(gt)
    area(det)
    shift, log_scale = [], []
    for k in (0,1):
        side = gt[k+2]-gt[k]
        shift.append((det[k]+det[k+2]-gt[k]-gt[k+2])/(2*side))
        log_scale.append(math.log((det[k+2]-det[k])/side))
    return (*shift, *log_scale)


def simulate(gt, error, size):
    area(gt)
    lo, hi = [], []
    for k in (0,1):
        length = gt[k+2]-gt[k]
        mid = (gt[k]+gt[k+2])/2 + error[k]*length
        half = math.exp(error[k+2])*length/2
        lo.append(mid-half)
        hi.append(mid+half)
    return clip((*lo, *hi), size)


def cycle(pool, rng):
    items = list(pool)
    if not items:
        raise ValueError('Empty sample pool')
    while True:
        rng.shuffle(items)
        yield from items


def size_band(row):
    side=math.sqrt(area(row['gt_box']))*640/max(row['size'])
    return sum(side>=cut for cut in CFG['size_breaks_640'])


def balanced(rows,stream):
    pools={c:cycle([r for r in rows if r['label']==c],random.Random(stream+c)) for c in CLASSES}
    for label in cycle(CLASSES,random.Random(stream+'labels')):
        yield next(pools[label])


def draws(matched, backgrounds, seed, *, baseline=False, rehearsal=None):
    """Emit one shared slot per draw. D and C use the same substitution flag."""
    config=CFG if rehearsal is None else rehearsal
    if rehearsal is not None:
        if config.get('status')!='smoke_only' or config.get('official_training') is not False:
            raise ValueError('Restricted to CITA rehearsal')
        for key in ('size_breaks_640','pad_px','input_px','match_iou'):
            if config[key]!=CFG[key]:
                raise ValueError('Geometry mismatch')
    if seed not in config['classifier_seeds']:
        raise ValueError('Unregistered seed')
    for r in matched:
        if r['split']!='train' or r['label'] not in CLASSES: raise ValueError('Bad target')
        if baseline: continue
        if (r['status'] != 'matched' or r['label'] not in CLASSES
                or r['fold'] not in range(3) or r['fold'] != r['held_out_fold']
                or iou(r['gt_box'], r['det_box']) < CFG['match_iou']):
            raise ValueError('Expected paired out-of-fold train boxes')
    if len({(r['image_id'], r['object_id']) for r in matched}) != len(matched):
        raise ValueError('Repeated target')
    for r in backgrounds:
        if (r['split'] != 'train' or r['source_type'] != 'random_window'
                or r['review_status'] != ('approved' if rehearsal is None else 'geometry_only')
                or r['label'] != BG):
            raise ValueError('Unapproved background')
    if len({r['group_id'] for r in matched}) < 2 and not baseline:
        raise ValueError('No independent donor group')
    stream = f'{seed}-{baseline}-'
    obj = balanced(matched,stream)
    random_box=random.Random(stream+'E')
    bands={i:[r for r in matched if size_band(r)==i] for i in range(3)}
    if not baseline and any(v and len({r['group_id'] for r in v})<2 for v in bands.values()):
        raise ValueError('Need two donor groups in each occupied size band')
    bg = cycle(backgrounds, random.Random(stream+'background'))
    mix = random.Random(stream+'flags')
    aug = random.Random(stream+'augmentation')
    donors = random.Random(stream+'donors')
    steps = config['baseline_updates' if baseline else 'continuation_updates']
    for step in range(steps):
        if rehearsal is not None and not baseline:
            slots=range(config['background_slots'],config['batch'])
            selected=set(mix.sample(slots,round(len(slots)*config['mix'])))
        for slot in range(config['batch']):
            is_bg = slot < config['background_slots']
            r = next(bg if is_bg else obj)
            box = r['gt_box']
            boxes = {'A':box} if baseline else dict.fromkeys('BCDE',box)
            donor_id, retries = None, 0
            flag = not baseline and not is_bg and (mix.random() < config['mix'] if rehearsal is None else slot in selected)
            if flag:
                for _ in range(1000):
                    donor = donors.choice(bands[size_band(r)])
                    if donor['group_id'] == r['group_id']:
                        continue
                    err = residual(donor['gt_box'],donor['det_box'])
                    jitter = simulate(box,err,r['size'])
                    if jitter:
                        bound=config['jitter_bound']
                        e=simulate(box,[random_box.uniform(-bound,bound) for _ in range(4)],r['size'])
                        if e is None: raise ValueError('Empty E')
                        boxes.update(C=r['det_box'],D=jitter,E=e)
                        donor_id = (donor['image_id'],donor['object_id'])
                        break
                    retries += 1
                else:
                    raise ValueError('No valid donor')
            yield dict(step=step, slot=slot, seed=seed, image_id=r['image_id'],
                       object_id=r['object_id'], label=r['label'], group_id=r['group_id'],
                       flip=aug.random()<0.5, replace=flag, donor=donor_id, retries=retries,
                       boxes=boxes, padded={a:padded(b,r['size']) for a,b in boxes.items()},
                       jitter_iou=iou(box, boxes['D']) if flag else None)
