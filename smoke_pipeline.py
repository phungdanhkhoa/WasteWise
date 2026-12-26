"""SYNTHETIC FIXTURE ONLY: orchestration, schedules, metrics, and table smoke.

No real detector/classifier inference or fitting. Creates all synthetic pixels,
manifest rows, fixture approval/review records, and fake checkpoint bytes in
one disposable temp directory. Accepts no input path and persists no outputs.
Only fixture-local model entry points are patched. The production gate and
runner remain unchanged. Never use the synthetic metrics as research results.
"""
from collections import Counter
from importlib.metadata import version, PackageNotFoundError
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import gzip
import hashlib
import json
import sys

from PIL import Image, ImageDraw
import classify
import detector
import study
from analyze import load
from crops import BG, CFG, CLASSES
from locked import test_index_row, FILES, PATH, jobs, sha, write_rows, dump, paired_training
from metrics import LABELS


# All values below are intentionally artificial.
SENTINEL = 'SYNTHETIC_FIXTURE_ONLY_DO_NOT_USE_AS_STUDY_EVIDENCE'
SPLITS = ('train', 'validation', 'test')


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def make_inputs(root):
    (root / 'images').mkdir()
    for split in SPLITS:
        rows = []
        for index in range(3):
            name = split + str(index)
            # Distinct pixel hashes across all scenes. Images are synthetic only.
            rgb = Image.new('RGB', (240, 100), (12 + 9 * SPLITS.index(split), 20 + index, 30))
            canvas = ImageDraw.Draw(rgb)
            objects = []
            colors = [(180, 50, 30), (30, 180, 50), (30, 50, 180),
                      (160, 150, 30), (140, 40, 150)]
            for i, label in enumerate(CLASSES):
                x = 10 + 30 * i
                b = [x, 10, x + 20, 30]
                objects.append(dict(object_id=label, label=label, gt_box=b))
                canvas.rectangle(b, fill=colors[i])
            objects.append(dict(object_id='missed', label='glass', gt_box=[200, 10, 220, 30]))
            canvas.rectangle([200, 10, 220, 30], fill=colors[1])
            objects.append(dict(object_id='ignored', label='ignore', gt_box=[30, 65, 45, 80]))
            p = root / 'images' / (name + '.png')
            rgb.save(p)
            px = hashlib.sha256(b'RGB:240x100:' + rgb.tobytes()).hexdigest()
            rows.append(dict(image_id=name, origin_id=name, group_id=name,
                    source=SENTINEL, license='synthetic_fixture', file=p.name,
                    split=split, policy='approved_' + split, fold=index if split == 'train' else None,
                    size=[240, 100], sha256=sha(p), pixel_sha256=px, objects=objects))
        write_rows(root / (split + '.jsonl'), rows)
    write_rows(root / 'test-index.jsonl', map(test_index_row, rows))
    backgrounds = [dict(image_id='train' + str(i), object_id='bg', gt_box=[130, 65, 150, 85],
                         review_reference=SENTINEL, review_status='approved',
                         source_type='random_window') for i in range(3)]
    write_rows(root / 'backgrounds.jsonl', backgrounds)
    for name in ['detector.pt', 'convnext.pth']:
        (root / name).write_text(SENTINEL + ':' + name)
    template = json.loads((PATH / 'run-template.json').read_text())
    dump(root / 'approval.json', template)
    return template


def fixture_approval(root, template):
    # These records describe artificial fixtures only. The actual template stays disabled.
    for name in ['approved_by_supervisor', 'part_a_reviewed', 'provenance_reviewed', 'split_locked']:
        template[name] = True
    template.update(approval_reference=SENTINEL, seeds=CFG['classifier_seeds'][:3],
                    ap_confidence=.005, run_device='cpu')
    template['input_sha256'] = {name: sha(PATH / name if name == 'protocol.json' else root / name)
                                for name in FILES}
    (root / 'approval.json').write_text(json.dumps(template))


def fixture_version(name):
    try:
        return version(name)
    except PackageNotFoundError:
        # Model stubs require no ML packages. Record their absence in the temp lock.
        return 'not_installed_' + SENTINEL


def dry_fit_detector(root, out, plan, parts):
    records = []
    for job in jobs(parts):
        check(not set(job['fit']) & set(job['predict']), 'OOF overlap')
        p = out / ('detector-fixture-' + job['held_out'] + '.pt')
        p.write_text(SENTINEL + ':' + job['held_out'])
        records.append(dict(job, fit=sorted(job['fit']), checkpoint=p.name, detector_sha256=sha(p)))
    check(len(records) == 4, 'Need three OOF assignments and final detector assignment')
    dump(out / 'jobs.json', records)


def dry_detector_generate(root, out, plan, parts, split):
    records = json.loads((out / 'jobs.json').read_text())
    for scene in parts[split]:
        model = next(j for j in records if scene['image_id'] in j['predict'])
        check(sha(out / model['checkpoint']) == model['detector_sha256'], 'Wrong fixture hash')
        proposals = []
        for i, obj in enumerate(scene['objects'][:5]):
            x, y, r, b = obj['gt_box']
            proposals.append(dict(proposal_id=obj['object_id'], det_conf=.8,
                        det_box=[x, y, x + [10, 14, 17][i % 3], b]))
        proposals.extend([dict(proposal_id='false', det_conf=.5, det_box=[65, 55, 80, 70]),
                          dict(proposal_id='low', det_conf=.01, det_box=[90, 55, 100, 65])])
        yield dict(scene, proposals=proposals, detector_sha256=model['detector_sha256'],
                   held_out_fold=model['held_out'])


def dry_fit_classifier(root, out, plan, images, scenes, backgrounds, seed):
    """Use production draw schedules; checkpoint bytes are stubs, not neural nets."""
    target = out / ('seed-' + str(seed))
    target.mkdir()
    matched = paired_training(scenes)
    all_gt = [dict(b, image_id=r['image_id'], size=r['size'], group_id=r['group_id'], split='train')
              for r in scenes for b in r['objects'] if b['label'] in CLASSES]
    history = {}
    for baseline in [True, False]:
        arms = 'A' if baseline else 'BCDE'
        pool = all_gt if baseline else matched
        filename = target / (arms + '.jsonl.gz')
        n = swaps = backgrounds_seen = batches = 0
        material_counts = Counter()
        saw_missed_gt = False
        with gzip.open(filename, 'wt') as f:
            for batch in classify.schedule(pool, backgrounds, seed, baseline):
                batches += 1
                check(len(batch) == CFG['batch'], 'Wrong batch size')
                check(sum(row['label'] == BG for row in batch) == CFG['background_slots'],
                      'Wrong background count')
                for row in batch:
                    check(set(row['boxes']) == set(arms), 'Arm schedule incomplete')
                    material_counts[row['label']] += 1
                    n += int(row['label'] != BG)
                    backgrounds_seen += int(row['label'] == BG)
                    swaps += int(row['replace'])
                    saw_missed_gt |= row['object_id'] == 'missed'
                    if not baseline and not row['replace']:
                        check(len({tuple(v) for v in row['boxes'].values()}) == 1, 'Control crop differs')
                    if not baseline and row['replace']:
                        check(tuple(row['boxes']['C']) != tuple(row['boxes']['B']), 'Real fixture crop missing')
                        check(tuple(row['boxes']['E']) != tuple(row['boxes']['B']), 'Independent jitter missing')
                        check(row['donor'][0] != row['image_id'], 'Same-group empirical donor')
                f.write(json.dumps(batch, allow_nan=False) + '\n')
        expected = CFG['baseline_updates' if baseline else 'continuation_updates']
        material_per_batch = CFG['batch'] - CFG['background_slots']
        check(batches == expected and n == expected * material_per_batch, 'Wrong update budget')
        check(backgrounds_seen == expected * CFG['background_slots'], 'Wrong negative budget')
        check(max(material_counts[c] for c in CLASSES) - min(material_counts[c] for c in CLASSES) <= 1,
              'Class-cycle imbalance')
        check(saw_missed_gt == baseline, 'A and the matched pool are not distinct')
        check(swaps == 0 if baseline else 0 < swaps < n, 'Replacement guard failed')
        for arm in arms:
            p = target / (arm + '.pth')
            p.write_text(SENTINEL + ':' + str(seed) + ':' + arm)
            history[arm] = dict(seed=seed, arm=arm, steps=expected, sha256=sha(p),
                   start_sha256=sha(root / 'convnext.pth') if baseline else history['A']['sha256'],
                   schedule_sha256=sha(filename), objects=n,
                   substitutions=swaps if arm in 'CDE' else 0)
    dump(target / 'models.json', history)
    return history


def dry_classifier_predict(root, out, plan, scenes, split):
    """Produce complete synthetic prediction rows, including low-score proposals and background."""
    for seed in plan['seeds']:
        meta = json.loads((out / ('seed-' + str(seed)) / 'models.json').read_text())
        for a in 'ABCDE':
            for scene in scenes:
                truth = {obj['object_id']: obj['label'] for obj in scene['objects']}
                for ids, _ in classify.eval_boxes([scene], split)[scene['image_id']]:
                    if ids['view'] == 'GT':
                        chosen = truth[ids['object_id']]
                    else:
                        chosen = truth.get(ids['proposal_id'], BG)
                        if a in 'AB' and chosen == 'plastic' and scene['image_id'].endswith('0'):
                            chosen = BG
                    yield dict(ids, image_id=scene['image_id'], arm=a, seed=seed,
                            prediction=chosen, probabilities=[int(c == chosen) for c in LABELS],
                            checkpoint_sha256=meta[a]['sha256'])


def handle_fixture_review(out, split):
    rows = []
    for r in load(out / (split + '-review-template.jsonl')):
        rows.append(dict(r, review_reference=SENTINEL, decision='verified_fp'))
    check(len(rows) == 3, 'Missing synthetic FP review template')
    write_rows(out / (split + '-review.jsonl'), rows)


def cli(stage, root, out, seed=None):
    argv = [stage, str(root), str(out)]
    if seed is not None:
        argv += ['--seed', str(seed)]
    study.main(argv)


def check_stage_output(out, split):
    place = out / ('results-' + split)
    report = json.loads((place / 'metrics.json').read_text())
    check(report['split'] == split and set(report['arms']) == set('ABCDE'), 'Wrong report scope')
    check(report['images'] == 3 and report['status_counts'] ==
            dict(matched=15, missed=3, unmatched=3), 'Missing fixture ledger rows')
    check(report['reviewed'] == dict(ambiguous=0, verified_fp=3), 'Wrong FP audit')
    check(len(list(load(place / 'predictions.jsonl'))) == 540, 'Incomplete prediction stream')
    check(len(list(load(place / 'crops.jsonl'))) == 540, 'Incomplete export stream')
    check(len(list(load(place / 'ledger.jsonl'))) == 21, 'Missing unmatched/missed rows')
    tables = sorted(p.name for p in (place / 'tables').glob('*.csv'))
    check(len(tables) == 11, 'Missing tables')
    return dict(predictions=540, ledger=21, tables=len(tables))


def run_smoke():
    with TemporaryDirectory(prefix='wastewise-SYNTHETIC-no-data-') as temp:
        base = Path(temp)
        root = base / 'inputs'
        root.mkdir()
        out = base / 'run'
        template = make_inputs(root)
        try:
            cli('verify', root, out)
        except ValueError as exc:
            check('approved_by_supervisor' in str(exc), 'Unexpected pre-approval failure')
        else:
            raise AssertionError('Official disabled gate unexpectedly opened')
        check(not out.exists(), 'Disabled gate created run artifacts')
        fixture_approval(root, template)
        withheld = base / 'custodian.jsonl'
        (root / 'test.jsonl').rename(withheld)
        with patch.object(study, 'version', fixture_version), \
                patch.object(detector, 'fit', dry_fit_detector), \
                patch.object(detector, 'generate', side_effect=dry_detector_generate) as gen, \
                patch.object(classify, 'fit_seed', dry_fit_classifier), \
                patch.object(classify, 'predict', dry_classifier_predict):
            cli('verify', root, out)
            cli('detectors', root, out)
            cli('quality', root, out)
            # Test stage cannot invoke synthetic detector until the separate release is created.
            try:
                cli('test', root, out)
            except FileNotFoundError as exc:
                check(str(exc.filename).endswith('test-release.json'), 'Unexpected test gate failure')
            else:
                raise AssertionError('Test release gate opened prematurely')
            check([x.args[4] for x in gen.call_args_list] == ['train', 'validation'],
                  'Unexpected detector split before release')
            check(not (out / 'test.jsonl').exists(), 'Generated test proposals before release')
            handle_fixture_review(out, 'validation')
            for seed in template['seeds']:
                cli('fit', root, out, seed)
            cli('validation', root, out)
            val = check_stage_output(out, 'validation')
            release = dict(approved=True, reference=SENTINEL,
                           validation_sha256=sha(out / 'results-validation' / 'metrics.json'),
                           approval_sha256=sha(root / 'approval.json'))
            dump(out / 'test-release.json', release)
            withheld.rename(root / 'test.jsonl')
            cli('test', root, out)
            check(not (out / 'results-test').exists(), 'Scored before independent fixture FP review')
            handle_fixture_review(out, 'test')
            cli('test', root, out)
            test = check_stage_output(out, 'test')
            check([x.args[4] for x in gen.call_args_list] == ['train', 'validation', 'test'],
                  'Unexpected detector split or repeated field generation')
        # The fixture reports stage counts only; no score or artificial approval is retained.
        return dict(status='PASS', scope=SENTINEL, model_training=False,
                    model_inference=False, fixture_approval_only=True,
                    oof_jobs=3, final_detector_jobs=1, seeds=len(template['seeds']),
                    arm_checkpoints=len(template['seeds']) * 5,
                    baseline_updates_per_seed=CFG['baseline_updates'],
                    continuation_updates_per_arm=CFG['continuation_updates'],
                    validation=val, synthetic_test=test,
                    synthetic_labels_absent_through_validation=True,
                    temp_outputs='automatically deleted')


if __name__ == '__main__':
    if len(sys.argv) != 1:
        raise SystemExit('No input paths or options accepted; synthetic fixture only.')
    print(json.dumps(run_smoke(), indent=2))
