"""Pure CSV fixtures for the field review progress checker; no image access."""
import csv
import io
import unittest
from field_review_progress import (
    CANONICAL, FIELDS, canonical_index, load_csv, read_csv, summarize,
)


def rows():
    return [dict(id=i, group_id=g, license='fixture', source='src-' + i,
                 decision='', reason='', classes='', reviewer='')
            for i, g in [('a', 'same'), ('b', 'same'), ('c', 'other'), ('d', 'third')]]


def parsed(data, header=FIELDS, bom=False):
    f = io.StringIO()
    if bom:
        f.write('\ufeff')
    w = csv.writer(f)
    w.writerow(header)
    w.writerows([[r[k] for k in header] for r in data])
    f.seek(0)
    return read_csv(f)


def decision(r, action='keep', classes='plastic|glass', reason='human review note', reviewer='fixture'):
    return dict(r, decision=action, reason=reason, classes=classes, reviewer=reviewer)


class FieldProgress(unittest.TestCase):
    def setUp(self):
        self.rows = rows()
        self.index = canonical_index(parsed(self.rows), expected=4, expected_groups=3)

    def test_canonical_snapshot(self):
        index = canonical_index(load_csv(CANONICAL))
        report = summarize(index, load_csv(CANONICAL))
        self.assertEqual((report['canonical_rows'], report['canonical_provisional_groups']), (688, 402))
        self.assertEqual((report['completed_valid'], report['remaining']), (0, 688))
        self.assertTrue(report['integrity_ok'])
        self.assertFalse(report['review_rows_complete'])

    def test_provisional_group_counts_and_unknown_labels_never_inferred(self):
        a, b, c, d = self.rows
        edited = [decision(a), decision(b, classes='plastic'), decision(c, classes='glass|ignore'), d]
        report = summarize(self.index, parsed(list(reversed(edited)), bom=True), target=2)
        self.assertTrue(report['integrity_ok'])
        self.assertEqual((report['completed_valid'], report['pending_valid']), (3, 1))
        self.assertEqual(report['materials']['plastic']['kept_images'], 2)
        self.assertEqual(report['materials']['plastic']['provisional_groups'], 1)
        self.assertEqual(report['materials']['glass']['provisional_groups'], 2)
        self.assertEqual(report['materials']['metal']['kept_images'], 0)
        self.assertEqual(report['kept_with_target_and_ignore'], 1)

    def test_ignore_only_and_drop_never_count_materials(self):
        a, b, c, d = self.rows
        edited = [decision(a, classes='ignore'), decision(b, 'drop', 'plastic'), c, d]
        report = summarize(self.index, parsed(edited))
        self.assertEqual(report['kept_ignore_only'], 1)
        self.assertEqual(report['dropped_valid'], 1)
        self.assertEqual(report['materials']['plastic']['kept_images'], 0)
        self.assertEqual(report['warnings'][0]['code'], 'dropped_row_has_classes_not_counted')

    def test_missing_duplicate_identity_and_source(self):
        a, b, c, _ = self.rows
        edited = [decision(a), decision(a), decision(b, classes='glass'),
                  dict(decision(c), group_id='wrong', source=b['source'], license='changed')]
        report = summarize(self.index, parsed(edited))
        self.assertFalse(report['integrity_ok'])
        self.assertEqual(report['duplicate_ids'], ['a'])
        self.assertEqual(report['missing_ids'], ['d'])
        self.assertEqual(report['invalid_present_canonical_ids'], 3)
        self.assertEqual(report['completed_valid'], 0)
        codes = {code for issue in report['issues'] for code in issue['codes']}
        self.assertTrue({'duplicate_id', 'duplicate_source', 'changed_group_id',
                         'changed_source', 'changed_license'} <= codes)

    def test_partial_bad_classes_and_invalid_decision(self):
        a, b, c, d = self.rows
        edited = [dict(a, reviewer='not-yet'), decision(b, classes='plastic|plastic||alien'),
                  decision(c, classes='', reviewer='  '), decision(d, action='approved', reason='')]
        report = summarize(self.index, parsed(edited))
        self.assertEqual(report['completed_valid'], 0)
        codes = {code for issue in report['issues'] for code in issue['codes']}
        self.assertTrue({'partial_review_missing_decision', 'duplicate_class', 'unknown_or_empty_class',
                         'keep_missing_class', 'missing_reviewer', 'invalid_decision'} <= codes)

    def test_csv_shape_and_unknown_id(self):
        f = io.StringIO(','.join(FIELDS) + '\na,same,fixture,src-a,keep,reason\n')
        report = summarize(self.index, read_csv(f))
        self.assertTrue('wrong_column_count' in report['issues'][0]['codes'])
        a, b, c, d = self.rows
        edited = [dict(a, id='unknown'), b, c, d]
        report = summarize(self.index, parsed(edited))
        self.assertEqual(report['missing_ids'], ['a'])
        self.assertIn('unknown_or_empty_id', report['issues'][0]['codes'])
        with self.assertRaises(ValueError):
            read_csv(io.StringIO('id,id,license,source,decision,reason,classes,reviewer\n'))
        with self.assertRaises(ValueError):
            read_csv(io.StringIO('\n'))

    def test_fully_reviewed_not_approval(self):
        decisions = [decision(r, classes='plastic') for r in self.rows]
        report = summarize(self.index, parsed(decisions))
        self.assertTrue(report['review_rows_complete'])
        self.assertFalse(report['provisional_material_group_target_met'])
        self.assertEqual(report['remaining'], 0)
        self.assertIn('not_test_lock', report['scope'])


if __name__ == '__main__':
    unittest.main()
