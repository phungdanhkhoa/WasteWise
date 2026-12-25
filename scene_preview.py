"""Local TACO pair review sheets. Images are kept outside the repository."""
from PIL import Image,ImageOps,ImageDraw
import csv
from pathlib import Path
from scene_search import ROOT,ROWS
valid={x['file'] for x in ROWS}
pairs=list(csv.DictReader(open('scene-candidates.csv')))
for k in range(0,len(pairs),24):
    sheet=Image.new('RGB',(1212,6*180))
    draw=ImageDraw.Draw(sheet)
    for j,pair in enumerate(pairs[k:k+24]):
        x,y=(j%4)*303,(j//4)*180
        draw.text((x,y),f"{k+j+1}  ({pair['inliers']})")
        for col,name in enumerate([pair['left'],pair['right']]):
            assert name in valid and (ROOT/name).resolve().is_relative_to(ROOT.resolve())
            with Image.open(ROOT/name) as im:
                im.draft('RGB',(300,300))
                img=ImageOps.exif_transpose(im)
                img.thumbnail((148,161))
                sheet.paste(img,(x+col*150,y+16))
    sheet.save(f'/tmp/taco-only-v3-{k//24}.jpg',quality=86)
