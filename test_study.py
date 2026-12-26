import copy
import json
import unittest
import itertools
from ast import literal_eval
from collections import Counter,defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from analyze import align,run
from crops import CFG,CLASSES,BG,draws,iou,match,padded,residual,simulate
from metrics import LABELS,system_ap50


SEEDS=CFG['classifier_seeds'][:3]


def prediction(label):
    return dict(prediction=label,probabilities=[int(k==label) for k in LABELS])


def fixture():
    scenes=[]
    preds=[]
    for group in ['s0','s1','s2']:
        objects=[]
        det=[]
        for k,c in enumerate(CLASSES):
            x=k*30
            objects.append(dict(object_id=c,label=c,gt_box=[x,0,x+20,20]))
            det.append(dict(proposal_id=c,det_conf=.8,det_box=[x,0,x+[10,14,17][k%3],20]))
        objects.append(dict(object_id='lost',label='glass',gt_box=[200,0,220,20]))
        det.append(dict(proposal_id='fp',det_conf=.5,det_box=[0,30,10,40],verified_fp=True))
        det.append(dict(proposal_id='low',det_conf=.01,det_box=[10,30,20,40]))
        scenes.append(dict(image_id=group,group_id=group,source='fixture',split='synthetic',
                           policy='synthetic',size=[240,50],objects=objects,proposals=det))
        for arm,seed in itertools.product('ABCDE',SEEDS):
            base=dict(arm=arm,seed=seed,image_id=group)
            for c in CLASSES:
                preds.append(dict(**base,view='GT',object_id=c,**prediction(c)))
                rejected=arm in 'AB' and group=='s0' and c=='plastic'
                preds.append(dict(**base,view='DET',proposal_id=c,**prediction(BG if rejected else c)))
            for k in ('fp','low'):
                preds.append(dict(**base,view='DET',proposal_id=k,**prediction(BG)))
    return scenes,preds


class Geometry(unittest.TestCase):
    def test_tie_and_duplicates(self):
        box=[0,0,20,20]
        actual=list(match({'b':box,'a':box},{'z':box,'d':box,'e':box}))
        self.assertEqual(actual,[('matched','a','d',1),('matched','b','e',1),('duplicate',None,'z',1)])

    def test_global_order_and_ignores(self):
        gt={'a':[0,0,10,10],'b':[2,0,12,10]}
        det={'p':[2,0,12,10],'q':[20,20,30,30]}
        self.assertEqual(list(match(gt,det,[det['q']])),[('matched','b','p',1),
                       ('missed','a',None,None),('ignore_overlap',None,'q',0)])

    def test_padding(self):
        self.assertEqual(padded([1.2,30.6,50.1,99],(100,100)),(0,20,61,100))
        with self.assertRaises(ValueError):
            padded([20,10,19,30],(50,50))

    def test_error(self):
        a,b=[3,2,14,15],[4,3,18,16]
        self.assertAlmostEqual(iou(simulate(a,residual(a,b),(30,30)),b),1)
        self.assertIsNone(simulate(a,(20,20,0,0),(30,30)))

    def test_budget(self):
        pool=[dict(image_id=i,object_id=i,group_id=i,label=CLASSES[i%5],split='train',
            gt_box=(10,10,30,30),det_box=(11,10,29,30),fold=i%3,held_out_fold=i%3,
            size=(60,50),status='matched') for i in range(10)]
        bg=[dict(pool[0],label=BG,object_id='bg',source_type='random_window',review_status='approved')]
        sample=list(draws(pool,bg,17))
        self.assertEqual(len(sample),600*32)
        self.assertEqual([sum(x['label']==c for x in sample) for c in CLASSES],[3360]*5)
        self.assertTrue(all(x['boxes']['E']!=x['boxes']['B'] for x in sample if x['replace']))
        self.assertEqual(sum(r['label']==BG for r in sample),600*4)
        self.assertTrue(0.47<sum(r['replace'] for r in sample)/(600*28)<0.53)
        self.assertEqual(sample[:10],list(itertools.islice(draws(pool,bg,17),10)))
        for r in sample:
            self.assertEqual(set(r['boxes']),set('BCDE'))
            if r['replace']:
                self.assertNotEqual(r['donor'][0],r['image_id'])
                self.assertNotEqual(r['boxes']['B'],r['boxes']['C'])
            else:
                self.assertEqual(len(set(r['boxes'].values())),1)
        self.assertEqual(sum(1 for _ in draws(pool,bg,17,baseline=True)),48000)
        pool[0]['held_out_fold']=1
        with self.assertRaises(ValueError):
            next(draws(pool,bg,17))
        pool[0]['held_out_fold']=0
        bg[0]['review_status']='pending'
        with self.assertRaises(ValueError):
            next(draws(pool,bg,17))


class Evaluation(unittest.TestCase):
    def test_complete(self):
        report,exports,ledger=run(*fixture(),'synthetic',SEEDS,10000)
        self.assertEqual(len(exports),540)
        self.assertEqual(len(ledger),21)
        self.assertEqual(report['status_counts'],dict(matched=15,missed=3,unmatched=3))
        self.assertEqual(report['system']['A'][17]['rejection_rate'],1)
        self.assertAlmostEqual(report['system']['C'][42]['materials']['glass']['ap50'],51/101)
        bins=report['arms']['A']['DET']['runs'][0]['by_iou']
        self.assertEqual([r['n'] for r in bins.values()],[6,6,3])
        d=report['contrasts']
        self.assertEqual(d['C-E_DET_macro_f1']['ci95'],[0,0])
        self.assertAlmostEqual(d['C-B_DET_macro_f1']['mean'],1/25)
        self.assertEqual(d['C-D_DET_macro_f1']['ci95'],[0,0])
        self.assertAlmostEqual(d['A_GT-DET_accuracy']['mean'],1/15)
        self.assertAlmostEqual(d['C-B_DET_macro_f1']['ci95'][1],1/5)
        json.dumps(report,allow_nan=False)

    def test_missing(self):
        scenes,preds=fixture()
        for i in [0,1,13]:
            with self.assertRaises(ValueError):
                run(scenes,preds[:i]+preds[i+1:],'synthetic',SEEDS,5)

    def test_reject_corruption(self):
        scenes,preds=fixture()
        with self.assertRaises(ValueError):
            run(scenes,preds+[preds[0]],'synthetic',SEEDS,5)
        preds[0]['probabilities']=[0]*7
        with self.assertRaises(ValueError):
            run(scenes,preds,'synthetic',SEEDS,5)
        for s in scenes:
            s['split']='test'
        with self.assertRaises(ValueError):
            align(scenes,'test')

    def test_rare_class(self):
        scenes,preds=fixture()
        for s in scenes[1:]:
            s['objects'][4]['label']='paper'
        report,_,_=run(scenes,preds,'synthetic',SEEDS,300)
        d=report['contrasts']['C-B_DET_macro_f1']
        self.assertGreater(d['invalid'],0)
        self.assertIsNone(d['ci95'])
        for s in scenes:
            s['objects'][4]['label']='paper'
        report,_,_=run(scenes,preds,'synthetic',SEEDS,10)
        self.assertTrue(report['missing_material_support'])
        self.assertIsNone(report['arms']['C']['DET']['macro_f1']['mean'])

    def test_confidence_ranking(self):
        gt=[dict(image_id='x',object_id='gt',gt_box=[0,0,10,10],label='plastic')]
        proposals=[dict(seed=17,arm='C',split='synthetic',proposal_id=j,image_id='x',
                        det_box=b,det_conf=.9-.1*j,**prediction('plastic'))
                   for j,b in enumerate([[10,10,20,20],[0,0,10,10],[0,0,10,10]])]
        v=system_ap50(gt,reversed(proposals))['materials']['plastic']
        self.assertEqual(v['tp'],1)
        self.assertEqual(v['ap50'],.5)



class Distribution(unittest.TestCase):
    def test_histogram(self):
        from distribution import distribution,compare
        scenes,_=fixture()
        hist=distribution(scenes,'synthetic')
        self.assertEqual(hist['counts'],[6,0,0,0,6,0,0,3,0,0])
        self.assertFalse(compare(hist,hist)['needs_review'])
        self.assertTrue(compare(hist,dict(hist,median=.9))['needs_review'])
        self.assertFalse(compare(hist,dict(hist,median=.75))['needs_review'])

    def test_oof(self):
        from distribution import distribution
        scenes,_=fixture()
        jobs=[]
        for j,r in enumerate(scenes):
            r.update(split='train',fold=j,detector_sha256=str(j)*64)
            jobs.append(dict(held_out=str(j),detector_sha256=str(j)*64,
                        fit=[s['image_id'] for s in scenes if s!=r],predict=[r['image_id']]))
        self.assertEqual(distribution(scenes,'train',jobs)['n'],15)
        jobs[0]['fit'].append('s0')
        with self.assertRaises(ValueError):
            distribution(scenes,'train',jobs)


class Review(unittest.TestCase):
    def test_no_test_in_quality(self):
        src=Path(__file__).with_name('study.py').read_text()
        section=src.split("if stage=='quality':")[1].split('import classify')[0]
        self.assertIn("('train','validation')",section)
        self.assertNotIn('test',section)
    def test_bands(self):
        from crops import size_band
        self.assertEqual([size_band(dict(size=(640,480),gt_box=[0,0,x,x])) for x in [31,32,95,96]],[0,1,1,2])
    def test_unmatched_baseline(self):
        from itertools import islice
        pool=[dict(label=c,image_id=i,group_id=i,object_id=i,split='train',gt_box=(1,1,20,20),size=(50,50)) for i,c in enumerate(CLASSES)]
        bg=[dict(pool[0],label=BG,object_id='bg',source_type='random_window',review_status='approved')]
        self.assertEqual({x['label'] for x in islice(draws(pool,bg,17,baseline=True),9)},set(CLASSES+[BG]))


class Release(unittest.TestCase):
    def test_swapped_model_and_schedule_are_rejected_before_test_access(self):
        import study
        from locked import dump,sha

        with TemporaryDirectory() as folder:
            base=Path(folder)
            out=base/'run'
            out.mkdir()
            info={'approval':'fixture'}
            dump(out/'environment.json',info)
            audit={'needs_review':False}
            dump(out/'iou.json',audit)
            dump(out/'jobs.json',[])
            dump(out/'artifacts.json',{name:sha(out/name) for name in ('jobs.json','iou.json')})
            plan={'seeds':SEEDS,'input_sha256':{'convnext.pth':'fixture'}}
            for seed in SEEDS:
                seed_dir=out/f'seed-{seed}'
                seed_dir.mkdir()
                for stream in ['A','BCDE']:
                    (seed_dir/(stream+'.jsonl.gz')).write_bytes(stream.encode())
                history={}
                for arm in 'ABCDE':
                    weights=seed_dir/(arm+'.pth')
                    weights.write_bytes(arm.encode())
                    stream='A' if arm=='A' else 'BCDE'
                    history[arm]=dict(seed=seed,arm=arm,steps=1500 if arm=='A' else 600,
                                      sha256=sha(weights),substitutions=0,
                                      start_sha256='fixture' if arm=='A' else history['A']['sha256'],
                                      schedule_sha256=sha(seed_dir/(stream+'.jsonl.gz')))
                dump(seed_dir/'models.json',history)
            models=study.read_models(out,SEEDS,plan)
            results=out/'results-validation'
            results.mkdir()
            predictions=results/'predictions.jsonl'
            review=out/'validation-review.jsonl'
            predictions.touch()
            review.touch()
            dump(results/'metrics.json',dict(split='validation',approval_sha256='fixture',
                 prediction_sha256=sha(predictions),review_sha256=sha(review),
                 training_freeze=study.training_freeze(out,models,audit)))
            dump(out/'test-release.json',dict(approved=True,reference='synthetic release',
                 validation_sha256=sha(results/'metrics.json'),approval_sha256='fixture'))

            argv=['test',str(base),str(out)]
            with patch.object(study,'locked',return_value=(plan,{}, {}, [])), \
                 patch.object(study,'lock_info',return_value=info), \
                 patch('locked.open_test',side_effect=AssertionError('Label access'),create=True) as access:
                with self.assertRaisesRegex(AssertionError,'Label access'):
                    study.main(argv)
                access.assert_called_once()
                access.reset_mock()
                schedule=out/f'seed-{SEEDS[0]}'/'BCDE.jsonl.gz'
                original=schedule.read_bytes()
                schedule.write_bytes(b'changed')
                with self.assertRaisesRegex(ValueError,'schedule changed'):
                    study.main(argv)
                schedule.write_bytes(original)

                # Both modified files agree with each other but differ from the signed validation.
                seed_dir=schedule.parent
                weights=seed_dir/'C.pth'
                weights.write_bytes(b'different classifier')
                history=models[SEEDS[0]]
                history['C']['sha256']=sha(weights)
                (seed_dir/'models.json').write_text(json.dumps(history))
                with self.assertRaisesRegex(ValueError,'validation freeze'):
                    study.main(argv)
                access.assert_not_called()

    def test_partial_results_are_retryable(self):
        from study import results_directory

        with TemporaryDirectory() as folder:
            destination=Path(folder)/'results-test'
            with self.assertRaisesRegex(RuntimeError,'interrupted'):
                with results_directory(destination) as pending:
                    (pending/'metrics.json').touch()
                    raise RuntimeError('interrupted')
            self.assertEqual(list(Path(folder).iterdir()),[])
            with results_directory(destination) as pending:
                (pending/'metrics.json').write_text('complete')
            with self.assertRaises(FileExistsError):
                with results_directory(destination):
                    self.fail('Completed results were opened for writing')
            self.assertEqual((destination/'metrics.json').read_text(),'complete')
