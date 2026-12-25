"""Validate human field-review CSV progress against the immutable 688-row queue.

Read-only: no images, network, model predictions, label inference, file writes,
or approval/lock updates. The provisional group count is not a proof of
independence or eligibility for test release.
"""
import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import sys

CANONICAL = Path(__file__).with_name('screening.csv')
FIELDS = ('id', 'group_id', 'license', 'source', 'decision', 'reason', 'classes', 'reviewer')
IDENTITY = FIELDS[:4]
REVIEW = FIELDS[4:]
MATERIALS = ('plastic', 'glass', 'metal', 'paper', 'cardboard')
ALLOWED = set(MATERIALS + ('ignore',))
EXPECTED_ROWS = 688
EXPECTED_GROUPS = 402
GROUP_TARGET = 25


def read_csv(stream):
    """Return physical line numbers and rows, retaining ragged rows for diagnostics."""
    reader = csv.reader(stream, strict=True)
    header = next(reader, None)
    if not header:
        raise ValueError('CSV has no header')
    header[0] = header[0].removeprefix('\ufeff')
    if len(header) != len(FIELDS) or set(header) != set(FIELDS):
        raise ValueError('CSV header must contain each expected field exactly once: ' + ', '.join(FIELDS))
    out = []
    for cells in reader:
        # Retain available identity fields if the row is short or has extra cells.
        row = dict(zip(header, cells))
        out.append((reader.line_num, row, len(cells) != len(header)))
    return out


def load_csv(path):
    with Path(path).open(encoding='utf-8-sig', newline='') as f:
        return read_csv(f)


def canonical_index(rows, expected=EXPECTED_ROWS, expected_groups=EXPECTED_GROUPS):
    result = {}
    sources = set()
    for line, row, malformed in rows:
        if malformed or any(not row.get(k, '').strip() for k in IDENTITY):
            raise ValueError(f'Canonical row {line} has incomplete identity')
        if row['id'] in result or row['source'] in sources:
            raise ValueError(f'Canonical row {line} repeats ID or source')
        if any(row[k] for k in REVIEW):
            raise ValueError(f'Canonical row {line} must remain an unreviewed queue record')
        result[row['id']] = {k: row[k] for k in IDENTITY}
        sources.add(row['source'])
    if len(result) != expected:
        raise ValueError(f'Canonical queue has {len(result)} IDs; expected {expected}')
    groups = len({r['group_id'] for r in result.values()})
    if groups != expected_groups:
        raise ValueError(f'Canonical queue has {groups} groups; expected {expected_groups}')
    return result


def split_classes(value):
    if not value:
        return (), []
    tokens = tuple(value.split('|'))
    errors = []
    if not set(tokens) <= ALLOWED:
        errors.append('unknown_or_empty_class')
    if len(tokens) != len(set(tokens)):
        errors.append('duplicate_class')
    return tokens, errors


def summarize(canonical, records, target=GROUP_TARGET):
    """No decision is assumed. Invalid or duplicated rows do not count as completed."""
    ids = Counter(row.get('id', '') for _, row, _ in records)
    sources = Counter(row.get('source', '') for _, row, _ in records)
    present = set(ids) & set(canonical)
    missing = sorted(set(canonical) - present)
    duplicated = sorted(k for k, n in ids.items() if k and n > 1)
    groups = defaultdict(set)
    images = Counter()
    keep, drop, pending = set(), set(), set()
    invalid_present = set()
    issues = []
    warnings = []
    ignore_only = 0
    keep_with_ignore = 0
    for line, row, malformed in records:
        ident = row.get('id', '')
        source = row.get('source', '')
        error = []
        if malformed:
            error.append('wrong_column_count')
        if not ident or ident not in canonical:
            error.append('unknown_or_empty_id')
        if ident and ids[ident] > 1:
            error.append('duplicate_id')
        if source and sources[source] > 1:
            error.append('duplicate_source')
        if ident in canonical:
            for field in IDENTITY:
                if row.get(field) != canonical[ident][field]:
                    error.append('changed_' + field)
        decision = row.get('decision', '')
        reason, reviewer = row.get('reason', ''), row.get('reviewer', '')
        raw_classes = row.get('classes', '')
        chosen, class_errors = split_classes(raw_classes)
        if decision == '':
            if reason or reviewer or raw_classes:
                error.append('partial_review_missing_decision')
        elif decision in ('keep', 'drop'):
            if not reason.strip():
                error.append('missing_reason')
            if not reviewer.strip():
                error.append('missing_reviewer')
            error.extend(class_errors)
            if decision == 'keep' and not chosen:
                error.append('keep_missing_class')
        else:
            error.append('invalid_decision')
        if error:
            if ident in canonical:
                invalid_present.add(ident)
            issues.append(dict(line=line, id=ident, codes=sorted(set(error))))
            continue
        if decision == '':
            pending.add(ident)
        elif decision == 'drop':
            drop.add(ident)
            if chosen:
                warnings.append(dict(line=line, id=ident, code='dropped_row_has_classes_not_counted'))
        elif decision == 'keep':
            keep.add(ident)
            if set(chosen) == {'ignore'}:
                ignore_only += 1
            elif 'ignore' in chosen:
                keep_with_ignore += 1
            for material in MATERIALS:
                if material in chosen:
                    images[material] += 1
                    groups[material].add(canonical[ident]['group_id'])

    counts = {material: dict(kept_images=images[material], provisional_groups=len(groups[material]),
                             target=target, groups_short=max(0, target - len(groups[material])))
              for material in MATERIALS}
    valid = len(keep) + len(drop)
    integrity_ok = not issues and not missing
    return dict(scope='review_csv_progress_only_not_test_lock_or_approval',
                canonical_rows=len(canonical),
                canonical_provisional_groups=len({r['group_id'] for r in canonical.values()}),
                export_rows=len(records), present_canonical_ids=len(present),
                completed_valid=valid, kept_valid=len(keep), dropped_valid=len(drop),
                pending_valid=len(pending), invalid_present_canonical_ids=len(invalid_present),
                missing_canonical_ids=len(missing), remaining=len(canonical) - valid,
                completed_percent=round(100 * valid / len(canonical), 2) if canonical else 0,
                integrity_ok=integrity_ok,
                review_rows_complete=integrity_ok and valid == len(canonical),
                provisional_material_group_target_met=all(v['groups_short'] == 0 for v in counts.values()),
                materials=counts, kept_ignore_only=ignore_only,
                kept_with_target_and_ignore=keep_with_ignore,
                duplicate_ids=duplicated, missing_ids=missing, issues=issues, warnings=warnings,
                note='Only valid recorded decisions count. Groups are provisional; '
                     'manual deduplication, annotation, provenance review and supervisor approval remain separate.')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('review_csv', type=Path, help='CSV exported from Review.html (partial decision progress allowed)')
    parser.add_argument('--require-complete', action='store_true',
                        help='Exit 1 if any canonical row lacks a valid recorded decision; never authorizes test release')
    args = parser.parse_args(argv)
    try:
        index = canonical_index(load_csv(CANONICAL))
        report = summarize(index, load_csv(args.review_csv))
    except (OSError, UnicodeError, csv.Error, ValueError) as exc:
        print(json.dumps(dict(error=str(exc), scope='review_csv_validation_only'), ensure_ascii=False), file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if not report['integrity_ok'] or (args.require_complete and not report['review_rows_complete']):
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
