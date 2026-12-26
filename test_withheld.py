import tempfile
import unittest
from pathlib import Path

from locked import locked, open_test, validate_manifest
from smoke_pipeline import make_inputs, fixture_approval


class WithheldLabels(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        fixture_approval(self.root, make_inputs(self.root))
        self.plan, self.parts, _, _ = locked(self.root)

    def test_index_rejects_annotations(self):
        for key in ('objects', 'label', 'prediction'):
            with self.subTest(key=key):
                row = dict(self.parts['test'][0], **{key: []})
                with self.assertRaisesRegex(ValueError, 'Extra fields'):
                    validate_manifest(dict(self.parts, test=[row]), withheld=True)

    def test_changed_label_file(self):
        with (self.root / 'test.jsonl').open('a') as stream:
            stream.write(' ')
        with self.assertRaisesRegex(ValueError, 'Lock mismatch'):
            open_test(self.root, self.plan, self.parts)
        self.assertNotIn('objects', self.parts['test'][0])

    def test_wrong_index(self):
        self.parts['test'][0]['file'] = 'wrong.png'
        with self.assertRaisesRegex(ValueError, 'Test index mismatch'):
            open_test(self.root, self.plan, self.parts)
        self.assertNotIn('objects', self.parts['test'][0])
