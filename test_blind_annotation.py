"""Synthetic files only. No real field candidates, labels, approvals or decisions."""
import csv
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from blind_annotation import prepare, draw, package, restore, load_key


def csv_write(path, names, rows):
    with path.open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=names)
        w.writeheader()
        w.writerows(rows)


def csv_read(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class BlindAnnotation(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.screen = self.root/'screen.csv'
        self.review = self.root/'review.csv'
        self.approval = self.root/'approval.json'
        self.assign = self.root/'assign.csv'
        self.out = self.root/'out'
        self.source = self.root/'orig'
        self.source.mkdir()
        self.scenes, self.reviews, self.assignments = [], [], []
        for i in range(121):
            k = f'wc_pap_{2000+i}'
            q = dict(id=k, group_id='group_'+str(i), license='test-only', source='fixture')
            self.scenes.append(dict(q, decision='', reviewer='', reason='', classes=''))
            self.reviews.append(dict(q, decision='drop' if i == 120 else 'keep',
                                     reviewer='fixture-only', reason='synthetic',
                                     classes='' if i == 120 else 'paper'))
            file = k+'.jpg'
            p = self.source/file
            p.write_bytes(f'artificial non-image bytes {i}'.encode())
            if i < 120:
                self.assignments.append(dict(file=file, width=20, height=10, sha256=sha(p),
                                             group_id=q['group_id'],
                                             first_role='student' if i % 2 else 'supervisor'))
        self.write_inputs()

    def write_inputs(self):
        csv_write(self.screen, self.scenes[0], self.scenes)
        csv_write(self.review, self.reviews[0], self.reviews)
        csv_write(self.assign, self.assignments[0], self.assignments)
        self.approval.write_text(json.dumps(dict(approved_by_supervisor=True,
              approval_reference='TEST ONLY', screening_sha256=sha(self.screen),
              review_sha256=sha(self.review), assignment_sha256=sha(self.assign))))

    def prep(self):
        prepare(self.review, self.assign, self.approval, self.out, screening=self.screen)
        return self.out/'private'

    def complete(self, key):
        path = self.root/'complete.csv'
        csv_write(path, ['alias', 'status'], [dict(alias=a, status='complete') for a in key])
        return path

    def first_coco(self, key):
        path = self.root/'first-coco.json'
        path.write_text(json.dumps(dict(images=[dict(id=i, file_name=a, width=20, height=10)
                                               for i, a in enumerate(key)],
                                        annotations=[], categories=[])))
        return path

    def test_fails_closed(self):
        self.reviews[1]['decision'] = ''
        self.write_inputs()
        with self.assertRaisesRegex(ValueError, 'Incomplete human screening'):
            self.prep()
        self.assertFalse(self.out.exists())
        self.reviews[1]['decision'] = 'keep'
        self.reviews[1]['reviewer'] = ''
        self.write_inputs()
        with self.assertRaises(ValueError):
            self.prep()
        self.reviews[1]['reviewer'] = 'fixture-only'
        self.reviews[1]['decision'] = 'drop'
        self.write_inputs()
        with self.assertRaisesRegex(ValueError, 'human-approved keep'):
            self.prep()
        self.reviews[1]['decision'] = 'keep'
        self.assignments[0]['group_id'] = 'wrong'
        self.write_inputs()
        with self.assertRaisesRegex(ValueError, 'group mismatch'):
            self.prep()
        self.assignments[0]['group_id'] = self.reviews[0]['group_id']
        self.write_inputs()
        self.assign.write_text(self.assign.read_text()+'\n')
        with self.assertRaisesRegex(ValueError, 'hash mismatch'):
            self.prep()

    def test_blind_names_cross_draw_reproducible(self):
        private = self.prep()
        key = load_key(private)
        self.assertEqual(len(key), 120)
        self.assertEqual(private.stat().st_mode & 0o077, 0)
        for role in ['student', 'supervisor']:
            public = csv_read(self.out/(role+'.csv'))
            self.assertEqual(len(public), 60)
            self.assertTrue(all(set(r) == {'alias'} and r['alias'].startswith('img_')
                                and key[r['alias']]['first_role'] == role for r in public))
            self.assertNotIn('wc_pap', (self.out/(role+'.csv')).read_text())
        self.assertEqual(len(csv_read(private/'aliases.csv')), 120)
        complete = self.complete(key)
        cross, cross2 = self.root/'cross', self.root/'cross2'
        first_coco = self.first_coco(key)
        draw(private, complete, first_coco, cross, 17)
        draw(private, complete, first_coco, cross2, 17)
        self.assertEqual((cross/'private/cross.csv').read_bytes(),
                         (cross2/'private/cross.csv').read_bytes())
        shared = set()
        for role in ['student', 'supervisor']:
            public = csv_read(cross/(role+'.csv'))
            self.assertEqual(len(public), 50)
            self.assertTrue(all(set(r) == {'alias'} and key[r['alias']]['first_role'] != role
                                for r in public))
            shared.update(r['alias'] for r in public)
        self.assertEqual(len(shared), 100)
        self.assertEqual(len(csv_read(cross/'private/aliases.csv')), 100)
        self.assertEqual(json.loads((cross/'private/draw.json').read_text())['first_coco_sha256'],
                         sha(first_coco))

    def test_completion_unknown_or_incomplete_fails(self):
        private = self.prep()
        key = load_key(private)
        complete = self.complete(key)
        records = csv_read(complete)
        records[0]['alias'] = 'wrong'
        csv_write(complete, records[0], records)
        with self.assertRaisesRegex(ValueError, 'Unknown or repeated completion'):
            draw(private, complete, self.first_coco(key), self.root/'cross', 17)
        records = [dict(alias=a, status='pending' if key[a]['first_role'] == 'student'
                        else 'complete') for a in key]
        csv_write(complete, records[0], records)
        with self.assertRaisesRegex(ValueError, 'Too few completed'):
            draw(private, complete, self.first_coco(key), self.root/'cross', 17)

    def test_missing_first_export_rejected(self):
        private = self.prep()
        key = load_key(private)
        complete = self.complete(key)
        first = self.first_coco(key)
        data = json.loads(first.read_text())
        data['images'].pop()
        first.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, 'missing completed images'):
            draw(private, complete, first, self.root/'cross', 17)

    def test_locked_rounds_and_restoration(self):
        self.reviews[0]['classes'] = 'ignore'
        self.write_inputs()
        private = self.prep()
        key = load_key(private)
        first = self.first_coco(key)
        cross = self.root/'cross'
        draw(private, self.complete(key), first, cross, 17)
        role = cross/'student.csv'
        self.assertEqual(csv_read(self.out/'student.csv'),
                         sorted(csv_read(self.out/'student.csv'), key=lambda r: r['alias']))
        package(private, role, self.source, self.root/'ok', cross=True)
        with self.assertRaisesRegex(ValueError, 'phase'):
            package(private, role, self.source, self.root/'wrong')
        role.write_bytes((cross/'supervisor.csv').read_bytes())
        with self.assertRaisesRegex(ValueError, 'roster changed'):
            package(private, role, self.source, self.root/'swap', cross=True)
        record = cross/'private/draw.json'
        restore(private, first, record, self.root/'first.json')
        first.write_text(first.read_text()+' ')
        with self.assertRaisesRegex(ValueError, 'since draw'):
            restore(private, first, record, self.root/'bad')
        roster = cross/'private/aliases.csv'
        second = self.root/'second.json'
        sampled = {r['alias'] for r in csv_read(roster)}
        data = json.loads(first.read_text())
        data['images'] = [r for r in data['images'] if r['file_name'] in sampled]
        second.write_text(json.dumps(data))
        restore(private, second, roster, self.root/'restored.json')
        roster.write_bytes(roster.read_bytes()+b' ')
        with self.assertRaisesRegex(ValueError, 'roster changed'):
            restore(private, second, roster, self.root/'bad')
        data['images'][1]['id'] = data['images'][0]['id']
        second.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, 'repeated image ID'):
            draw(private, self.complete(key), second, self.root/'bad', 17)

    def test_package_byte_integrity(self):
        private = self.prep()
        key = load_key(private)
        out = self.root/'images'
        aliases = self.out/'student.csv'
        package(private, aliases, self.source, out)
        self.assertEqual({p.name for p in out.iterdir()}, {r['alias'] for r in csv_read(aliases)})
        self.assertTrue(all(sha(p) == key[p.name]['sha256'] for p in out.iterdir()))
        a = csv_read(aliases)[0]['alias']
        (self.source/key[a]['relative_path']).write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, 'bytes changed'):
            package(private, aliases, self.source, self.root/'images2')

    def test_restore_read_only_source_and_dimensions(self):
        private = self.prep()
        key = load_key(private)
        aliases = self.out/'student.csv'
        data = dict(images=[dict(id=i, file_name='train/'+r['alias'][:-4]+'_jpg.rf.abc.jpg',
                                width=20, height=10) for i, r in enumerate(csv_read(aliases))],
                    annotations=[], categories=[])
        source = self.root/'coco.json'
        source.write_text(json.dumps(data))
        before = sha(source)
        result = self.root/'restored.json'
        restore(private, source, aliases, result)
        restored = json.loads(result.read_text())
        self.assertEqual(before, sha(source))
        self.assertEqual({r['file_name'] for r in restored['images']},
                         {key[r['alias']]['file'] for r in csv_read(aliases)})
        data['images'][0]['width'] = 21
        source.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, 'dimensions changed'):
            restore(private, source, aliases, self.root/'bad.json')
        data['images'][0]['width'] = 20
        data['images'].pop()
        source.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, 'missing expected images'):
            restore(private, source, aliases, self.root/'bad.json')


if __name__ == '__main__':
    unittest.main()
