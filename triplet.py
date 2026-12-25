"""Build the paired example from a recorded D substitution in an approved run."""
import gzip,json
from pathlib import Path
from crops import padded,iou
from locked import require,sha,open_image,dump


def render(image,draw,path,synthetic=False):
    from reportlab.pdfgen.canvas import Canvas
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    import reportlab
    font=Path(reportlab.__file__).parent/'fonts'/'Vera.ttf'
    pdfmetrics.registerFont(TTFont('Vera',str(font)))
    canvas=Canvas(str(path),pagesize=(252,110),initialFontName='Vera',invariant=1)
    canvas.setAuthor('')
    canvas.setTitle('Synthetic check' if synthetic else 'Paired crop views')
    canvas.setFont('Vera',8.5)
    for j,(arm,label) in enumerate([('B','GT'),('C','Detector'),('D','Simulated')]):
        b=draw['boxes'][arm]
        box=padded(b,image.size)
        require(tuple(draw['padded'][arm])==box,'Unmatched crop bounds')
        # Same 224 px input geometry and resampling as the classifier, before flip.
        from crops import view
        crop=view(image,b)
        canvas.drawImage(ImageReader(crop),j*84+2,17,width=80,height=80)
        canvas.drawCentredString(j*84+42,100,label)
        canvas.drawCentredString(j*84+42,5,'IoU %.2f'%iou(draw['boxes']['B'],b))
    if synthetic:
        canvas.drawCentredString(126,53,'SYNTHETIC')
    canvas.save()


def make(root,run,images,seed):
    folder=run/f'seed-{seed}'
    hist=json.loads((folder/'models.json').read_text())
    src=folder/'BCDE.jsonl.gz'
    require(sha(src)==hist['D']['schedule_sha256'],'Changed training schedule')
    with gzip.open(src,'rt') as f:
        row=next(d for line in f for d in json.loads(line) if d['replace'])
    scene=images[row['image_id']]
    require(scene['split']=='train','Only training examples allowed')
    im=open_image(root,scene)
    render(im,row,folder/'triplet.pdf')
    dump(folder/'triplet-source.json',dict(draw=row,seed=seed,source=scene['source'],
          license=scene['license'],file_sha256=scene['sha256'],release='internal_review_only'))
