"""All local fixtures are generated. This suite does not train or run a real network."""
import hashlib,unittest,json,tempfile,copy,sys
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from locked import FILES,approval,validate_manifest,jobs,approved_negatives,paired_training,write_rows,sha
from study import main,confirm_audit,import_review,check_models
from detector import detector_config,export_image
from classify import eval_boxes
from test_study import fixture
from crops import CLASSES,CFG


def sample_parts():
    parts={}
    for split in ['train','validation','test']:
        rows=[]
        for index in range(3):
            k=split+str(index)
            digest=hashlib.sha256(k.encode()).hexdigest()
            objects=[dict(object_id=label,label=label,gt_box=[20*i,0,20*i+15,10])
                     for i,label in enumerate(CLASSES)]
            objects.append(dict(object_id='other',label='ignore',gt_box=[0,30,20,45]))
            rows.append(dict(image_id=k,origin_id=k,source='synthetic',license='fixture',
                       group_id=k,split=split,policy='approved_'+split,sha256=digest,pixel_sha256=digest,
                       objects=objects,fold=index if split=='train' else None,size=[150,80],file=k+'.png'))
        parts[split]=rows
    return parts


class Runner(unittest.TestCase):
    def test_template_is_blocked_before_access(self):
        with tempfile.TemporaryDirectory() as t:
            d=Path(t)
            (d/'approval.json').write_text(Path(__file__).with_name('run-template.json').read_text())
            with patch('detector.fit',side_effect=AssertionError('Training called')) as forbidden:
                for stage in ['detectors','quality','fit','validation','test']:
                    with self.assertRaisesRegex(ValueError,'approved_by_supervisor'):
                        main([stage,t,str(d/'out')])
                forbidden.assert_not_called()
                self.assertFalse((d/'out').exists())

    def test_content_and_provenance(self):
        for field in ['image_id','origin_id','group_id','sha256','pixel_sha256']:
            p=sample_parts()
            p['test'][0][field]=p['train'][0][field]
            with self.assertRaises(ValueError):
                validate_manifest(p)
        p=sample_parts()
        p['train'][0]['policy']='development_only'
        with self.assertRaises(ValueError):
            validate_manifest(p)
        p=sample_parts()
        p['train'][1]['objects'].pop(0)
        p['train'][2]['objects'].pop(0)
        with self.assertRaisesRegex(ValueError,'OOF'):
            validate_manifest(p)

    def test_jobs(self):
        p=sample_parts()
        validate_manifest(p)
        models=list(jobs(p))
        self.assertEqual([(len(j['fit']),len(j['predict'])) for j in models],[(2,1)]*3+[(3,6)])
        self.assertTrue(all(not set(j['fit'])&set(j['predict']) for j in models))

    def test_export_image(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            (root/'images').mkdir()
            scene=sample_parts()['train'][0]
            p=root/'images'/scene['file']
            rgb=Image.new('RGB',(150,80),'white')
            rgb.save(p)
            scene.update(sha256=sha(p),pixel_sha256=hashlib.sha256(b'RGB:150x80:'+rgb.tobytes()).hexdigest())
            output=export_image(root,root/'yolo',scene)
            lines=(root/'yolo'/'labels'/'train0.txt').read_text().splitlines()
            self.assertEqual(len(lines),5)
            self.assertEqual([float(v) for v in lines[0].split()],[0,.05,.0625,.1,.125])
            self.assertTrue(output.is_file())
            p.write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError,'Image bytes changed'):
                export_image(root,root/'yolo',scene)

    def test_backgrounds(self):
        images=validate_manifest(sample_parts())
        ok=dict(image_id='train0',object_id='neg',gt_box=[110,50,135,70],
                review_reference='fixture',review_status='approved',source_type='random_window')
        self.assertEqual(approved_negatives([ok],images)[0]['label'],'Background')
        for r in [dict(ok,image_id='test0'),dict(ok,review_status='pending'),
                  dict(ok,gt_box=[25,33,31,41]),dict(ok,gt_box=[10,15,25,20])]:
            with self.assertRaises(ValueError):
                approved_negatives([r],images)

    def test_shift(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)
            (p/'iou.json').write_text('{"needs_review":true}')
            with self.assertRaises(FileNotFoundError):
                confirm_audit(p)
            (p/'iou-review.json').write_text(json.dumps(dict(approved=True,reference='fixture',iou_sha256='wrong')))
            with self.assertRaisesRegex(ValueError,'review'):
                confirm_audit(p)
            (p/'iou-review.json').write_text(json.dumps(dict(approved=True,reference='fixture',iou_sha256=sha(p/'iou.json'))))
            self.assertTrue(confirm_audit(p)['needs_review'])

    def test_views(self):
        scenes,_=fixture()
        self.assertEqual(sum(map(len,eval_boxes(scenes,'synthetic').values())),36)
        for n,r in enumerate(scenes):
            r.update(fold=n,held_out_fold=str(n),split='train')
        self.assertEqual(len(paired_training(scenes)),15)

    def test_unmatched_review(self):
        scenes,_=fixture()
        with tempfile.TemporaryDirectory() as t:
            rows=[dict(image_id=r['image_id'],proposal_id='fp',decision='verified_fp',
                       review_reference='fixture') for r in scenes]
            p=Path(t)/'review.jsonl'
            write_rows(p,rows[:-1])
            with self.assertRaisesRegex(ValueError,'Incomplete'):
                import_review(scenes,p,'synthetic')
            p=Path(t)/'full.jsonl'
            rows[-1]['decision']='ambiguous'
            write_rows(p,rows)
            self.assertEqual(import_review(scenes,p,'synthetic'),dict(verified_fp=2,ambiguous=1))
            self.assertFalse(scenes[-1]['proposals'][-2]['verified_fp'])

    def test_budget_is_bound(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'seed-17'
            p.mkdir()
            h={}
            for a in 'ABCDE':
                f=p/(a+'.pth')
                f.write_text(a)
                h[a]=dict(seed=17,arm=a,steps=1500 if a=='A' else 600,sha256=sha(f),
                          start_sha256=sha(p/'A.pth'),schedule_sha256='fixture',substitutions=0)
            check_models(p.parent,17,h)
            h['C']['start_sha256']='altered'
            with self.assertRaisesRegex(ValueError,'A mismatch'):
                check_models(p.parent,17,h)

    def test_options(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            args=detector_config(root,dict(held_out='0',fit=['x']),{'x':root/'x.png','y':root/'y.png'},['y'])
            self.assertEqual((args['nbs'],args['batch'],args['epochs']),(8,8,100))
            self.assertFalse(args['amp'])
            self.assertTrue(args['cos_lr'])

class Pilot(unittest.TestCase):
    def test_single_seed(self):
        from metrics import pilot_counts
        scenes,preds=fixture()
        for scene in scenes:
            scene['split']='validation'
        pilot=[r for r in preds if r['seed']==17]
        metrics=pilot_counts(scenes,pilot,17)
        self.assertEqual(metrics['matched'],15)
        self.assertEqual(metrics['arms']['D']['DET']['accuracy'],1)
        with self.assertRaises(ValueError):
            pilot_counts(scenes,pilot[1:],17)
        scenes[0]['split']='test'
        with self.assertRaises(ValueError):
            pilot_counts(scenes,pilot,17)

class Tables(unittest.TestCase):
    def test_from_json(self):
        from test_study import SEEDS
        from analyze import run
        from tables import export
        from csv import DictReader
        result,_,_=run(*fixture(),'synthetic',SEEDS,50)
        with tempfile.TemporaryDirectory() as t:
            folder=Path(t)/'tables'
            export(json.loads(json.dumps(result)),folder)
            with (folder/'by-material.csv').open() as f:
                rows=list(DictReader(f))
            self.assertEqual(len(rows),5*3*4*5)
            self.assertEqual(int(rows[0]['DET_rejected']),1)
            with (folder/'contrasts.csv').open() as f:
                rows=list(DictReader(f))
            self.assertAlmostEqual(float(rows[0]['mean']),1/25)
            with (folder/'ap50-summary.csv').open() as f:
                rows=list(DictReader(f))
            self.assertEqual(len(rows),25)
            self.assertAlmostEqual(float(next(r['mean'] for r in rows if r['arm']=='D' and r['label']=='glass')),51/101)

class Triplet(unittest.TestCase):
    def test_geometry(self):
        from triplet import render
        from crops import padded
        rgb=Image.new('RGB',(256,180),'grey')
        boxes=dict(B=[10,10,100,100],C=[20,15,100,110],D=[15,10,109,95])
        draw=dict(boxes=boxes,padded={k:padded(b,rgb.size) for k,b in boxes.items()})
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'check.pdf'
            render(rgb,draw,path,True)
            self.assertTrue(path.read_bytes().startswith(b'%PDF'))
            draw['padded']['D']=[0,0,1,1]
            with self.assertRaises(ValueError):
                render(rgb,draw,path,True)
