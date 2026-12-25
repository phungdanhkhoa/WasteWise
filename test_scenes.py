import csv
import json

from pathlib import Path
import unittest

from crops import CLASSES
from scene_groups import build


def rows(path):
    with open(path) as f:
        return list(csv.DictReader(f))


class Groups(unittest.TestCase):
    def setUp(self):
        self.table = rows('taco-candidate.csv')
        self.index = {r['file']:r for r in self.table}

    def test_all_available_images(self):
        raw = rows('metadata/images.csv')
        self.assertEqual(len(self.index),1389)
        self.assertEqual({r['file'] for r in raw},set(self.index))
        build(raw)
        for r in raw:
            out=self.index[r['file']]
            for key in ('image_id','group_id',*CLASSES):
                self.assertEqual(out[key],r[key])
            self.assertEqual(int(out['ignore']),int(r['organic'])+int(r['ignored']))

    def test_no_cut_links(self):
        for path in ['metadata/review_pairs.csv','metadata/time-pairs.csv','scene-links.csv','scene-candidates.csv']:
            for r in rows(path):
                a,b=self.index[r['left']],self.index[r['right']]
                self.assertEqual((a['group_id'],a['fold']),(b['group_id'],b['fold']))
        for key in ('pixel','sha256'):
            seen={}
            for r in rows('metadata/images.csv'):
                g=self.index[r['file']]['group_id']
                self.assertEqual(seen.setdefault(r[key],g),g)

    def test_fold_summary(self):
        seen={}
        for row in self.table:
            self.assertEqual(seen.setdefault(row['group_id'],row['fold']),row['fold'])
        self.assertEqual(set(seen.values()),{'0','1','2'})
        for info in rows('fold-counts.csv'):
            part=[r for r in self.table if info['split'] in ('train','OOF'+r['fold'])]
            self.assertEqual(len(part),int(info['images']))
            self.assertEqual(len({r['group_id'] for r in part}),int(info['groups']))
            for c in CLASSES+['ignore']:
                self.assertEqual(sum(int(r[c]) for r in part),int(info[c]))
                self.assertGreater(int(info[c]),0)

    def test_grouped_rehearsal(self):
        trial=json.loads(Path('trial-grouped.json').read_text())
        self.assertEqual(len(trial['reports']),3)
        self.assertEqual(len(set(sum(trial['folds'],[]))),72)
        by_id={r['image_id']:r for r in self.table}
        for k,ids in enumerate(trial['folds']):
            self.assertEqual(len(ids),24)
            self.assertEqual({by_id[i]['fold'] for i in ids},{str(k)})
            report=trial['reports'][k]
            self.assertEqual(report['gt'],sum(int(by_id[i][c]) for i in ids for c in CLASSES))
            self.assertEqual(report['matched'],len(report['iou']))
            self.assertTrue(all(.5<=t<=1 for t in report['iou']))
