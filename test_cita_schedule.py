import gzip
import json
import tempfile
import unittest
import zipfile
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from PIL import Image
from cita_schedule import prepare, load, stream
from cita_crops import process
from cita_yolo import jobs
from crops import BG,CLASSES


class Schedules(unittest.TestCase):
    """Small synthetic fixtures with real manifest I/O and no learned weights."""
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.archive=self.root/'fixture.zip'
        b=BytesIO()
        Image.new('RGB',(320,320)).save(b,'PNG')
        rows=[]
        with zipfile.ZipFile(self.archive,'w') as z:
            for i in range(24):
                p=i//8
                z.writestr(f'images/{p}/{i}.png',b.getvalue())
                rows.append(dict(id=str(i),group=str(i),part=p,labels=[[i%8%5,.5,.5,.25,.25]]))
            z.writestr('smoke.json',json.dumps(rows))
        (self.root/'input.sha256').write_text(sha256(self.archive.read_bytes()).hexdigest())
        (self.root/'completed.json').write_text(json.dumps(dict(smoke_only=True,runs=9)))
        for mode,train,predict in jobs():
            name=mode+''.join(map(str,train))
            (self.root/(name+'.json')).write_text(json.dumps(dict(train=train,predict=predict)))
            for p in predict:
                preds={r['id']:dict(shape=[320,320],xyxy_conf_class=[[122,121,202,201,.85,0]])
                       for r in rows if r['part']==p}
                (self.root/f'{name}-on-{p}.json').write_text(json.dumps(preds))
        self.crops=self.root/'crops'
        process(self.archive,self.root,self.crops)

    def test_matched(self):
        out=self.root/'plans'
        result=prepare(self.archive,out,self.crops)
        self.assertEqual(len(result['schedules']),18)
        for path in out.glob('*BCDE.jsonl.gz'):
            with gzip.open(path,'rt') as stream_in:
                rows=list(map(json.loads,stream_in))
            self.assertEqual(len(rows),64)
            for step in range(2):
                batch=rows[32*step:32*(step+1)]
                self.assertEqual(sum(r['replace'] for r in batch),14)
                self.assertEqual(sum(r['label']==BG for r in batch),4)
                self.assertEqual({r['label'] for r in batch},set(CLASSES+[BG]))
                for r in batch:
                    self.assertNotEqual(int(r['image_id'])//8,3-int(path.name[1]))
                    self.assertEqual(set(r['boxes']),set('BCDE'))
                    if r['replace']:
                        self.assertNotEqual(r['image_id'],r['donor'][0])
                        self.assertNotEqual(r['boxes']['B'],r['boxes']['C'])
                    else:
                        self.assertTrue(all(v==r['boxes']['B'] for v in r['boxes'].values()))

    def test_wrong_route(self):
        path=self.crops/'round1/train/manifest.jsonl'
        path.write_text(path.read_text().replace('"det0"','"det2"'))
        with self.assertRaisesRegex(ValueError,'route'):
            prepare(self.archive,self.root/'bad',self.crops)
        self.assertFalse((self.root/'bad').exists())

    def test_no_paper(self):
        _,gt,bg=load(self.archive)
        with self.assertRaisesRegex(ValueError,'paper'):
            stream([r for r in gt if r['label']!='paper'],bg,17,True,2)

