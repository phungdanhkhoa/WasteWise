import contextlib
import csv
import io
import json
import tempfile
import unittest
from pathlib import Path
from field_review_progress import CANONICAL, REVIEW, FIELDS, main, reconcile, load_csv


class Handoff(unittest.TestCase):
    def test_paired_cli(self):
        # Never modify real records. Use transient fixture decisions in memory.
        with tempfile.TemporaryDirectory() as tmp:
            csv_path, snapshot = Path(tmp)/'fake.csv', Path(tmp)/'fake.json'
            rows = [row for _,row,_ in load_csv(CANONICAL)]
            def export(n):
                for row in rows[:n]:
                    row.update(decision='keep',classes='paper|metal',reason='Synthetic, demo',reviewer='Test only')
                with csv_path.open('w',encoding='utf-8-sig',newline='') as f:
                    w = csv.DictWriter(f,FIELDS,quoting=csv.QUOTE_ALL)
                    w.writeheader()
                    w.writerows(rows)
                return [{k:r[k] for k in ('id',*REVIEW)} for r in reversed(rows[:n])]
            def run(backup, code, *flags):
                snapshot.write_text(json.dumps(backup))
                out = io.StringIO()
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
                    self.assertEqual(main([str(csv_path),'--backup',str(snapshot),'--summary-only',*flags]),code)
                self.assertNotIn('wc_',out.getvalue())
                self.assertNotIn('Test only',out.getvalue())
                return json.loads(out.getvalue())
            partial = export(2)
            self.assertFalse(run(partial,0)['paired_export_complete'])
            self.assertEqual(run(partial,1,'--require-complete')['remaining'],686)
            run(partial+[partial[0]],1)
            run(partial+[dict(partial[0],id='unknown')],1)
            run([dict(partial[0],classes=[])],2)
            for field in REVIEW:
                run([dict(partial[0],**{field:'different'}),partial[1]],1)
            full = export(688)
            self.assertEqual(run(partial,1)['backup']['missing'],686)
            result = run(full,0,'--require-complete')
            self.assertTrue(result['paired_export_complete'])
            self.assertFalse(result['provisional_material_group_target_met'])
            self.assertEqual(set(result['sha256']),{'csv','backup','queue'})

    def test_repeated_json_key(self):
        with self.assertRaises(ValueError):
            reconcile([],b'[{"id":"x","id":"y"}]')
