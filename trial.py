"""TACO-only smoke experiment. Do not use for paper estimates."""
import csv,json,time,random,hashlib,sys,os
from pathlib import Path
from PIL import Image,ImageOps
from crops import CLASSES,match
from ultralytics import YOLO
import torch
root=Path(__file__).resolve().parent
data=Path.home()/'Final-Year-Project-PDK/data/conference_v2/dev_datasets/taco_official'
pt=Path.home()/'Downloads/Workspaces/VinAI/Day08/models/yolo26m.pt'
grouped='--grouped' in sys.argv
dest=root/'trial-work'/('grouped' if grouped else 'original')
dest.mkdir(parents=True,exist_ok=False)
torch.set_num_threads(4)
def rows(name):return list(csv.DictReader((root/'metadata'/name).open()))
images=rows('images.csv')
if grouped:
 images=[dict(r,split='train') for r in csv.DictReader((root/'taco-candidate.csv').open())]
 assert all(len({r['fold'] for r in images if r['group_id']==g})==1 for g in {r['group_id'] for r in images})

source=json.loads((data/'annotations.json').read_text())
classes={r['id']:r['name'] for r in source['categories']}
labels_by_name={r['category']:r['proposed'] for r in csv.DictReader((root/'mapping.csv').open())}
objects=[]
for a in source['annotations']:
 i=str(a['image_id'])
 objects.append(dict(image_id=i,object_id=i+'_'+str(a['id']),label=labels_by_name[classes[a['category_id']]],**dict(zip('xywh',a['bbox']))))
dims={str(r['id']):(r['width'],r['height']) for r in json.loads((data/'annotations.json').read_text())['images']}
folds=[];gt={}
for k in range(3):
 pool=[r for r in images if r['fold']==str(k) and r['split']=='train' and sum(int(r[c]) for c in CLASSES)]
 random.Random(17+k).shuffle(pool)
 fold=[]
 for r in pool:
  i=r['image_id']
  im=ImageOps.exif_transpose(Image.open(data/'images'/r['file'])).convert('RGB')
  if im.size!=dims[i]:continue
  w,h=im.size
  labels=[];gt[i]={}
  for obj in objects:
   if obj['image_id']!=i or obj['label'] not in CLASSES:continue
   x,y,a,b=[float(obj[t]) for t in 'xywh']
   right,bottom=min(w,x+a),min(h,y+b)
   x,y=max(0,x),max(0,y)
   a,b=right-x,bottom-y
   labels.append(f"{CLASSES.index(obj['label'])} {(x+a/2)/w} {(y+b/2)/h} {a/w} {b/h}")
   gt[i][obj['object_id']]=(x,y,x+a,y+b)
  for folder in ['images','labels']:(dest/str(k)/folder).mkdir(exist_ok=True,parents=True)
  im.thumbnail((640,640))
  sx,sy=im.width/w,im.height/h
  gt[i]={j:(x*sx,y*sy,a*sx,b*sy) for j,(x,y,a,b) in gt[i].items()}
  im.save(dest/str(k)/'images'/(i+'.png'))
  (dest/str(k)/'labels'/(i+'.txt')).write_text('\n'.join(labels))
  fold.append(i)
  if len(fold)==24:break
 assert len(fold)==24
 folds.append(fold)
result=dict(weights_sha=hashlib.sha256(pt.read_bytes()).hexdigest(),folds=folds,reports=[])
for k in range(3):
 spec=dest/f'f{k}.yaml'
 spec.write_text(json.dumps(dict(path=str(dest),train=[f'{j}/images' for j in range(3) if j!=k],val=f'{k}/images',names=CLASSES)))
 model=YOLO(str(pt))
 assert len(model.names)==80
 start=time.monotonic()
 model.train(data=str(spec),epochs=1,device='cpu',workers=0,imgsz=320,batch=4,nbs=4,optimizer='SGD',lr0=.001,warmup_epochs=0,seed=17,project=str(dest),name='fit'+str(k),plots=False,amp=False,verbose=False,save=True)
 elapsed=time.monotonic()-start
 assert {Path(x).stem for x in model.trainer.train_loader.dataset.im_files}==set(sum([f for j,f in enumerate(folds) if j!=k],[]))
 pred=model.predict(str(dest/str(k)/'images'),conf=.04,imgsz=320,device='cpu',verbose=False)
 assert {Path(x.path).stem for x in pred}==set(folds[k])
 vals=[];n=0
 for x in pred:
  g=gt[Path(x.path).stem];n+=len(g)
  vals.extend(t for status,_,_,t in match(g,dict(enumerate(x.boxes.xyxy.tolist()))) if status=='matched')
 epoch_time=float(next(csv.DictReader((Path(model.trainer.save_dir)/'results.csv').open()))['time'])
 result['reports'].append(dict(k=k,seconds=elapsed,epoch_seconds=epoch_time,gt=n,matched=len(vals),iou=vals))
 (root/('trial-grouped.json' if grouped else 'trial-repeat.json')).write_text(json.dumps(result,indent=2))
