"""Numbered TACO previews for reviewing boundaries in the candidate folds."""
from scene_search import ROOT,ROWS
from PIL import Image,ImageDraw,ImageOps
from itertools import groupby
for batch,it in groupby(ROWS,lambda r:r['batch']):
    rows=list(it)
    out=Image.new('RGB',(1000,108*((len(rows)+9)//10)))
    d=ImageDraw.Draw(out)
    for i,r in enumerate(rows):
        x,y=i%10*100,i//10*108
        d.text((x,y),str(i))
        with Image.open(ROOT/r['file']) as im:
            im.draft('RGB',(190,190))
            z=ImageOps.exif_transpose(im)
            z.thumbnail((98,95))
            out.paste(z,(x,y+13))
    out.save(f'/tmp/ww-batch-{batch}.jpg',quality=84)
