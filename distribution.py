"""Aggregate-only detector quality audit. No classifier predictions required."""
import argparse
import json
from collections import Counter
from pathlib import Path
import numpy as np
from analyze import align,load
from crops import CFG


def distribution(scenes, split, folds=None):
    images,ledger,_,_=align(scenes,split)
    if split=='train':
        if not folds:
            raise ValueError('Need detector fit logs')
        models={j['held_out']:j for j in folds if j['held_out']!='final'}
        if set(models)!={'0','1','2'}:
            raise ValueError('Missing OOF model')
        parts={}
        for image_id,s in images.items():
            k=str(s['fold'])
            if k not in models or parts.setdefault(s['group_id'],k)!=k:
                raise ValueError('Group leakage')
            if s['detector_sha256']!=models[k]['detector_sha256']:
                raise ValueError('Checkpoint mismatch')
        if len({j['detector_sha256'] for j in models.values()})!=3:
            raise ValueError('Repeated checkpoint')
        for k,j in models.items():
            expected={i for i,s in images.items() if str(s['fold'])==k}
            if not expected or set(j['fit'])!=set(images)-expected or set(j['predict'])!=expected:
                raise ValueError('OOF manifest mismatch')
    scores=[r['iou'] for r in ledger.values() if r['status']=='matched']
    if not scores:
        raise ValueError('No matched objects')
    # Exact decimal boundaries prevent .70 or .85 moving to the preceding bin.
    bins=np.histogram(scores,bins=[n/100 for n in range(50,101,5)])[0]
    return dict(images=len(images),n=len(scores),median=float(np.median(scores)),
                counts=bins.tolist(),fractions=(bins/len(scores)).tolist(),
                statuses=dict(Counter(r['status'] for r in ledger.values())))


def compare(train,validation):
    median=abs(train['median']-validation['median'])
    gap=max(abs(x-y) for x,y in zip(train['fractions'],validation['fractions'],strict=True))
    return dict(train=train,validation=validation,median_gap=median,max_bin_gap=gap,
                needs_review=round(median,12)>.05 or round(gap,12)>.10)


def plot(result,path,synthetic=False):
    from reportlab.pdfgen import canvas
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    import reportlab
    fontdir=Path(reportlab.__file__).parent/'fonts'
    pdfmetrics.registerFont(TTFont('Vera',str(fontdir/'Vera.ttf')))
    pdfmetrics.registerFont(TTFont('VeraBold',str(fontdir/'VeraBd.ttf')))
    c=canvas.Canvas(str(path),pagesize=(510,285),initialFontName='Vera')
    c.setAuthor('')
    c.setTitle('IoU audit')
    c.setFont('VeraBold',14)
    c.drawString(30,257,'SYNTHETIC CHECK ONLY' if synthetic else 'Detector localization before padding')
    c.setFont('Vera',10)
    for j,split in enumerate(['train','validation']):
        r=result[split]
        c.setFillGray(0.15 if j==0 else .92)
        c.rect(30+j*235,232,11,10,fill=1)
        c.setFillGray(0)
        c.drawString(47+j*235,233,f"{'OOF train' if not j else 'Validation'}   n = {r['n']}    median = {r['median']:.3f}")
    for y in range(0,101,25):
        c.drawRightString(42,57+1.55*y,f'{y}%')
        c.setStrokeGray(.82)
        c.line(48,60+1.55*y,478,60+1.55*y)
    c.setStrokeGray(.1)
    for i in range(11):
        x=48+43*i
        c.drawCentredString(x,44,f'{(50+5*i)/100:.2f}')
        if i<10:
            for j,s in enumerate(['train','validation']):
                c.setFillGray(.15 if not j else .92)
                c.rect(x+4+j*17,60,16,result[s]['fractions'][i]*155,fill=1)
                c.setFillGray(0)
    c.drawCentredString(255,26,'IoU of matched objects. Each bin includes its left edge. The final bin includes 1.00.')
    c.setFont('VeraBold',9)
    c.drawCentredString(255,10,'Review shift before training' if result['needs_review'] else 'No shift flag under proposed thresholds')
    c.save()


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for field in ['train','validation','jobs','output']:
        p.add_argument(field,type=Path)
    args=p.parse_args()
    train=list(load(args.train))
    validation=list(load(args.validation))
    jobs=json.loads(args.jobs.read_text())
    final=[j for j in jobs if j['held_out']=='final']
    if len(final)!=1 or set(final[0]['fit'])!={r['image_id'] for r in train}:
        raise ValueError('Expected detector trained on all training groups')
    for key in ['image_id','group_id']:
        if {r[key] for r in train}&{r[key] for r in validation}:
            raise ValueError('Leakage')
    if any(s['detector_sha256']!=final[0]['detector_sha256'] for s in validation):
        raise ValueError('Wrong evaluation detector')
    report=compare(distribution(train,'train',jobs),distribution(validation,'validation'))
    args.output.mkdir(parents=True,exist_ok=False)
    plot(report,args.output/'iou.pdf')
    (args.output/'audit.json').write_text(json.dumps(report,indent=2))
