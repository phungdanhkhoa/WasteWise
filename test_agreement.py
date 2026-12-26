import csv
import json
from pathlib import Path
import tempfile
import unittest

from agreement import parse,compare,run,load_roster,token
from cross_draw import draw


def boxes(labels):
    return {i:(label,(i*15,0,i*15+10,10)) for i,label in enumerate(labels)}


def sample(names,category=2):
    return dict(categories=[dict(id=category,name='metal')],
                images=[dict(id=i,file_name=name,width=100,height=90) for i,name in enumerate(names)],
                annotations=[dict(id=i,image_id=i,category_id=category,bbox=[0,0,10,20]) for i in range(len(names))])


class FirstPass(unittest.TestCase):
    def test_kappa_ignore_and_unmatched(self):
        r,p=compare({'a':(100,90,'student')},
                    {'a':boxes(['metal','metal','ignore','ignore','glass'])},
                    {'a':boxes(['metal','ignore','ignore','metal'])})
        self.assertEqual(r['matched'],4)
        self.assertEqual(r['symmetric_match_rate'],8/9)
        self.assertEqual(r['directional_match_rate'],{'student':.8,'supervisor':1})
        self.assertEqual(r['unmatched'],{'student':1,'supervisor':0})
        self.assertEqual(r['first_pass_kappa'],0)
        self.assertEqual(r['confused_pairs'],[{'labels':['ignore','metal'],'count':2}])
        self.assertEqual(r['mean_matched_iou'],1)
        self.assertIsNone(p[-1]['iou'])
        self.assertTrue(r['check_labels'])

    def test_greedy_one_to_one_and_threshold(self):
        a={'k':{1:('metal',(0,0,10,10)),2:('glass',(0,0,5,10))}}
        b={'k':{3:('glass',(0,0,10,10)),4:('metal',(0,0,2.5,10))}}
        r,p=compare({'k':(10,10,'student')},a,b)
        self.assertEqual([x['iou'] for x in p],[1,.5])
        self.assertEqual(r['first_pass_kappa'],-1)
        self.assertEqual(r['mean_matched_iou'],.75)

    def test_degenerate(self):
        for names in [[],['metal']]:
            a={'k':boxes(names)}
            r,_=compare({'k':(10,10,'student')},a,a)
            self.assertIsNone(r['first_pass_kappa'])
            if not names:
                self.assertIsNone(r['symmetric_match_rate'])
                self.assertEqual(r['both_empty'],['k'])

    def test_coco_guard(self):
        k='ww_123'
        self.assertEqual(token('train/ww_123_jpg.rf.12a34.jpg'),k)
        roster={k:(100,90,'student')}
        good=sample([k+'.jpg'])
        self.assertEqual(parse(good,roster)[k][0][0],'metal')
        for change in [dict(bbox=[95,0,10,10]),dict(bbox=[0,0,0,1]),dict(iscrowd=1),dict(category_id=88)]:
            bad=sample([k+'.jpg'])
            bad['annotations'][0].update(change)
            with self.assertRaises(ValueError):
                parse(bad,roster)
        good['images'][0]['width']=90
        with self.assertRaises(ValueError):
            parse(good,roster)
        with self.assertRaises(ValueError):
            parse(sample([k+'.jpg',k+'_jpg.rf.aa.jpg']),roster)
        with self.assertRaises(ValueError):
            parse(sample([]),roster)

    def test_pilot_roster_only(self):
        self.assertEqual(len(load_roster(Path('calibration-roster.csv'),'pilot')),30)

    def test_pilot_checks_image_dimensions_and_digest_against_registered_roster(self):
        with open('calibration-roster.csv') as f:
            pilot=list(csv.DictReader(f))
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'pilot.csv'
            for field,value in [('width','1'),('height','1'),('sha256','0'*64)]:
                with self.subTest(field=field):
                    with path.open('w',newline='') as f:
                        w=csv.DictWriter(f,fieldnames=pilot[0])
                        w.writeheader()
                        w.writerow(dict(pilot[0],**{field:value}))
                        w.writerows(pilot[1:])
                    with self.assertRaisesRegex(ValueError,'Calibration dimensions or SHA-256'):
                        load_roster(path,'pilot')

    def test_cross_role_and_blind_randomization(self):
        # Metadata IDs only. All coordinates and materials below are artificial.
        with open('screening.csv') as f:
            source=list(csv.DictReader(f))[:120]
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            path=root/'first.csv'
            with path.open('w') as f:
                w=csv.writer(f)
                w.writerow(['file','width','height','first_role','group_id','status','private_label'])
                for i,r in enumerate(source):
                    w.writerow([r['id']+'.jpg',100,90,'student' if i%2 else 'supervisor',
                                r['group_id'],'complete','hidden'])
            draw(path,root/'a',17)
            draw(path,root/'b',17)
            cross=root/'a/cross.csv'
            self.assertEqual(cross.read_bytes(),(root/'b/cross.csv').read_bytes())
            roster=load_roster(cross,'cross')
            for role in ['student','supervisor']:
                with (root/'a'/(role+'.csv')).open() as f:
                    rows=list(csv.DictReader(f))
                self.assertEqual(len(rows),50)
                self.assertTrue(all(list(r)==['file'] and roster[token(r['file'])][2]!=role for r in rows))
            x=sample([r['id']+'.jpg' for r in source])
            y=sample([k+'_jpg.rf.aa.jpg' for k in reversed(roster)],7)
            y['categories'][0]['name']='glass'
            a,b=root/'a.json',root/'b.json'
            a.write_text(json.dumps(x))
            b.write_text(json.dumps(y))
            result=run('cross',cross,a,b,root/'result')
            matrix=result['confusion_student_rows']
            self.assertEqual((matrix['metal']['glass'],matrix['glass']['metal']),(50,50))
            self.assertEqual(result['matched'],100)
            self.assertEqual(result['unmatched'],{'student':0,'supervisor':0})
            with self.assertRaises(FileExistsError):
                run('cross',cross,a,b,root/'result')
            with self.assertRaises(ValueError):
                run('cross',cross,a,a,root/'other')
            with cross.open() as f:
                selected=list(csv.DictReader(f))
            selected[0]['group_id']='changed'
            with cross.open('w',newline='') as f:
                w=csv.DictWriter(f,fieldnames=selected[0])
                w.writeheader()
                w.writerows(selected)
            with self.assertRaisesRegex(ValueError,'Cross-review group differs'):
                run('cross',cross,a,b,root/'invalid')
            self.assertFalse((root/'invalid').exists())
