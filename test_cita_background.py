import unittest
from cita_background import candidate, training_pool, audit_scenes, padded, read


class Background(unittest.TestCase):
    def test_padding(self):
        self.assertIsNone(candidate('1',(640,640),[(0,0,640,640)]))
        # A 32px gap can fit the smallest raw proposal but not its margin.
        self.assertIsNone(candidate('2',(640,640),[(32,0,640,640)]))
        box=candidate('3',(640,640),[(0,0,320,640)])
        self.assertEqual(box,candidate('3',(640,640),[(0,0,320,640)]))
        self.assertGreaterEqual(padded(box,(640,640))[0],320)

    def test_training(self):
        rows=[dict(part=p,group_id=str(p)) for p in range(3)]
        for rnd in (1,2,3):
            self.assertEqual({r['part'] for r in training_pool(rows,rnd)},
                             {0,1,2}-{3-rnd})
        rows[0]['group_id']='2'
        with self.assertRaisesRegex(ValueError,'test scene'):
            training_pool(rows,1)

    def test_real_scene_links(self):
        rows=read('cita/images.csv')
        self.assertEqual(audit_scenes(rows)['distinct_pairs'],283)
        by_file={r['file']:r for r in rows}
        edge=next(e for e in read('scene-candidates.csv')
                  if e['left'] in by_file and e['right'] in by_file)
        by_file[edge['left']]['group_id']='isolated'
        with self.assertRaisesRegex(ValueError,'Separated'):
            audit_scenes(rows)

