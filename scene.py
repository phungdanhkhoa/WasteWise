from PIL import Image,ImageOps
import csv,collections,pathlib,datetime
p=pathlib.Path.home()/'Final-Year-Project-PDK/data/conference_v2/dev_datasets/taco_official/images'
devices=collections.defaultdict(list)
for r in csv.DictReader(open('metadata/images.csv')):
 with Image.open(p/r['file']) as im:
  e=im.getexif()
  try:d=datetime.datetime.strptime(e[306],'%Y:%m:%d %H:%M:%S')
  except (KeyError,ValueError,TypeError):continue
  if e.get(272):devices[e[272]].append((d,r['batch'],r['file']))
flags=[]
for vs in devices.values():
 vs.sort()
 for (a,b,c),(d,e,f) in zip(vs,vs[1:]):
  if (d-a).total_seconds()<600 and b!=e:flags.append((c,f,int((d-a).total_seconds())))
print(sum(map(len,devices.values())),flags)
with open('scene-links.csv','w') as f:
 w=csv.writer(f);w.writerow(['left','right','seconds']);w.writerows(flags)
pairs=[r[:2] for r in flags]+[(r['left'],r['right']) for r in csv.DictReader(open('metadata/review_pairs.csv'))]
sheet=Image.new('RGB',(1000,170*((len(pairs)+1)//2)))
for k,pair in enumerate(pairs):
 for j,name in enumerate(pair):
  im=ImageOps.exif_transpose(Image.open(p/name));im.thumbnail((236,164));sheet.paste(im,(k%2*500+240*j,k//2*170))
sheet.save('/tmp/ww-taco-only.jpg')
