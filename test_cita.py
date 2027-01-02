import json
import hashlib
import unittest
from pathlib import Path
from cita_yolo import jobs, ROUNDS
from cita_data import read, ROOT, LABELS


class Cita(unittest.TestCase):
    def test_counts(self):
        rows = read('cita/images.csv')
        self.assertEqual(len({r['sha256'] for r in rows}),1388)
        ids = {int(r['image_id']) for r in rows}
        self.assertNotIn(1173, ids)
        self.assertIn(1305, ids)
        self.assertEqual(len({(r['part'],r['group_id']) for r in rows}),
                         len({r['group_id'] for r in rows}))
        self.assertEqual([sum(int(r[c]) for r in rows) for c in LABELS],
                         [2137,254,535,240,250,1193])
        locked = json.loads((ROOT/'cita/inventory.json').read_text())
        for f in ('cita/images.csv','cita/counts.csv','mapping.csv','taco-candidate.csv'):
            self.assertEqual(hashlib.sha256((ROOT/f).read_bytes()).hexdigest(),
                             locked['sha256'][Path(f).name])

    def test_rotations(self):
        runs = list(jobs())
        self.assertEqual(len(runs),9)
        for a,b,test in ROUNDS:
            for mode in ('det','direct'):
                self.assertIn((mode,(a,b),(test,)),runs)
            for x,y in [(a,b),(b,a)]:
                self.assertTrue(any(m=='det' and train==(x,) and y in pred
                                    for m,train,pred in runs))
        for mode,train,pred in runs:
            self.assertFalse(set(train)&set(pred))

    def test_notebook(self):
        notebook = json.loads((ROOT/'WasteWise-Colab.ipynb').read_text())
        for cell in notebook['cells']:
            if cell['cell_type']=='code':
                compile(''.join(cell['source']), 'colab', 'exec')
        import ast
        source = ast.literal_eval(ast.parse(''.join(notebook['cells'][3]['source'])).body[0].value)
        self.assertTrue(source.replace("'''",'"""').startswith((ROOT/'cita_yolo.py').read_text()))
        compile(source, 'runner', 'exec')
