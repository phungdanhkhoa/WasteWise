import unittest
import csv
from pathlib import Path

class SavedBackground(unittest.TestCase):
    def test_pair_coverage_and_thresholds(self):
        def rows(name):
            with Path(__file__).with_name(name).open() as f:
                return list(csv.DictReader(f))
        original = rows('scene-candidates.csv')
        results = rows('scene-background.csv')
        self.assertEqual(len(results),len(original))
        for i,(r,s) in enumerate(zip(results,original),1):
            self.assertEqual((int(r['pair']),r['left'],r['right'],r['full_inliers']),
                             (i,s['left'],s['right'],s['inliers']))
            for side in ('left','right'):
                counts = [int(r[t+'_'+side]) for t in ('m0','m025','m05')]
                self.assertEqual(counts,sorted(counts,reverse=True))
            for t in ('m0','m025','m05'):
                if min(int(r[t+'_left']),int(r[t+'_right']))<4:
                    self.assertEqual(r[t+'_state'],'insufficient')
                    self.assertEqual(r[t+'_inliers'],'')
                else:
                    flag = int(r[t+'_matches'])>=14 or int(r[t+'_inliers'])>=5
                    self.assertEqual(r[t+'_state'],'flag' if flag else 'below')
