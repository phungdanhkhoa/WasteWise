"""Fabricated tiny images and boxes only, never used as experimental evidence."""
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from io import BytesIO
from hashlib import sha256
from PIL import Image
from cita_crops import process, read_part, calibrate
from cita_yolo import jobs


class CropRound(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.archive=self.root/'inputs.zip'
        buf=BytesIO()
        Image.new('RGB',(40,20)).save(buf,'PNG')
        rows=[]
        with zipfile.ZipFile(self.archive,'w') as z:
            for n in range(24):
                p=n%3
                rows.append(dict(id=str(n),group=str(n),part=p,
                                 labels=[[0,.5,.5,.5,.5],[5,.1,.1,.1,.1]]))
                z.writestr(f'images/{p}/{n}.png',buf.getvalue())
            z.writestr('smoke.json',json.dumps(rows))
        (self.root/'input.sha256').write_text(sha256(self.archive.read_bytes()).hexdigest())
        (self.root/'completed.json').write_text(json.dumps(dict(smoke_only=True,runs=9)))
        for mode,train,pred in jobs():
            if mode!='det':
                continue
            name=mode+''.join(map(str,train))
            (self.root/(name+'.json')).write_text(json.dumps(dict(train=train,predict=pred)))
            for p in pred:
                score=.5 if len(train)==1 else .2
                data={r['id']:dict(shape=[20,40],xyxy_conf_class=[
                    [10,5,30,15,score,0],[10,5,30,15,.1,0]]) for r in rows if r['part']==p}
                (self.root/f'{name}-on-{p}.json').write_text(json.dumps(data))

    def test_train_only(self):
        rows=process(self.archive,self.root,self.root/'out')
        for r in rows:
            self.assertEqual(r['threshold'],.5)
            self.assertEqual(r['train']['material_matched'],16)
            self.assertEqual(r['test']['missed'],16)
            self.assertNotIn('material_matched',r['test'])
        files=list((self.root/'out').rglob('*.png'))
        self.assertEqual(len(files),120)
        with Image.open(files[0]) as im:
            self.assertEqual(im.size,(224,224))
        with self.assertRaises(FileExistsError):
            process(self.archive,self.root,self.root/'out')

    def test_degenerate(self):
        self.assertIsNone(calibrate([('a','det0',{0:((0,0,4,4),'paper')},{})])[0])
        with self.assertRaisesRegex(ValueError,'saw prediction'):
            list(read_part(self.root,(1,),1,{},{}))

    def test_wrong_model(self):
        (self.root/'det0.json').write_text(json.dumps(dict(train=[2],predict=[1])))
        with self.assertRaisesRegex(ValueError,'provenance'):
            process(self.archive,self.root,self.root/'bad')
