import unittest
from pilot_audit import ROOT,audit,read,author,groups


class PilotReview(unittest.TestCase):
    def setUp(self):
        self.keys=read(ROOT/'metadata/source-keys.csv')
        self.active={r['id'] for r in self.keys if r['status']=='unverified'}
        self.flags,self.pool=audit(self.keys)

    def test_author_keys(self):
        self.assertEqual(author('  A   B '),'author:a b')
        self.assertEqual(author('ANONYMOUS'),'')
        rows=[dict(id=n,page=n,author_key='',group_hint=n) for n in ('a','b')]
        self.assertEqual(len(set(groups(rows).values())),2)

    def test_source_boundaries(self):
        self.assertEqual(len(self.active),688)
        self.assertEqual(self.active,{r['id'] for r in read(ROOT/'screening.csv')})
        self.assertTrue(self.active.isdisjoint(r['id'] for r in read(ROOT/'excluded.csv')))
        self.assertEqual(len(self.flags),84)
        self.assertEqual(len({r['group_id'] for r in self.flags}),21)
        self.assertEqual(sum(len(r['same_author_pilot'].split('|')) for r in self.flags),295)
        self.assertEqual(sum(r['field_link'] for r in self.pool),48)
        self.assertTrue(all(r['action']=='review_only' for r in self.flags))
        self.assertTrue(all(not r['human_approved'] for r in self.pool))

    def test_calibration_set(self):
        self.assertEqual(sum(r['calibration'] for r in self.pool),30)
        self.assertEqual([r['pilot_id'] for r in self.pool if r['field_link'] and r['calibration']],['ww_84799985'])
        self.assertEqual({r['field_id'] for r in self.flags if r['calibration_link']},
                         {'wc_car_119124420','wc_car_135537544','wc_car_138400915'})
        self.assertEqual(sum(not r['field_link'] and r['screen'] in ('candidate_check_full','needs_screen')
                             for r in self.pool),197)

    def test_pair_flags(self):
        pairs=read(ROOT/'field-neighbors.csv')
        self.assertEqual(len(pairs),6)
        self.assertEqual(sum(p['same_group']=='0' for p in pairs),1)
        for pair in pairs:
            self.assertIn(pair['left'],self.active)
            self.assertIn(pair['right'],self.active)
            self.assertLessEqual(int(pair['distance']),6)
            self.assertEqual(pair['human_review'],'pending')

    def test_stored_metadata(self):
        for name,actual in [('source-review.csv',self.flags),('pilot-status.csv',self.pool)]:
            expected=read(ROOT/name)
            self.assertEqual(expected,[{k:str(v) for k,v in r.items()} for r in actual])
