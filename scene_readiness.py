"""Read-only checks on saved TACO metadata (never approves a scene or edits a split)."""
import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LABELS = ("plastic", "glass", "metal", "paper", "cardboard", "ignore")
SOURCES = ("metadata/review_pairs.csv", "metadata/time-pairs.csv", "scene-links.csv", "scene-candidates.csv")


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def audit(raw, candidate, sources):
    """Check identities and section boundaries, independent of frozen fold counts."""
    table = {r["file"]: r for r in candidate}
    meta = {r["file"]: r for r in raw}
    for seq, lookup in ((raw, meta), (candidate, table)):
        if not seq or len(seq) != len(lookup) or len({r["image_id"] for r in seq}) != len(seq):
            raise ValueError("Missing input, repeated file or repeated image ID")
    if meta.keys() != table.keys() or any(meta[k]["image_id"] != table[k]["image_id"] for k in table):
        raise ValueError("Metadata and candidate IDs or filenames differ")
    groups, folds = defaultdict(set), defaultdict(list)
    for name, r in table.items():
        if not r["group_id"] or r["fold"] not in {"0", "1", "2"}:
            raise ValueError("Missing group or invalid fold: " + name)
        groups[r["group_id"]].add(r["fold"])
        folds[r["fold"]].append(r)
    edges = set()
    for source, pairs in sources.items():
        for pair in pairs:
            left, right = pair["left"], pair["right"]
            if left not in table or right not in table:
                raise ValueError("Unknown endpoint in " + source)
            edges.add(tuple(sorted((left, right))))
    def placement(name):
        return table[name]["group_id"], table[name]["fold"]
    def summary(batch):
        return dict(images=len(batch), groups=len({r["group_id"] for r in batch}),
                    **{key: sum(int(r[key]) for r in batch) for key in LABELS})
    duplicates = {}
    for key in ("sha256", "pixel"):
        bins = defaultdict(list)
        for name, row in meta.items():
            h = row[key]
            if len(h) != 64 or any(c not in "0123456789abcdef" for c in h):
                raise ValueError("Invalid " + key + " in " + name)
            bins[h].append(name)
        duplicates[key] = {h: [dict(image_id=table[n]["image_id"], file=n,
                                      group=placement(n)[0], fold=placement(n)[1],
                                      counts={k: int(table[n][k]) for k in LABELS}) for n in sorted(names)]
                           for h, names in bins.items() if len(names) > 1}
    return dict(candidate=summary(candidate), folds={k: summary(v) for k, v in sorted(folds.items())},
                review_states=dict(Counter(r["scene_review"] for r in candidate)),
                edges_by_source={s: len(p) for s, p in sources.items()}, unique_edges=len(edges),
                cut_edges=[list(e) for e in sorted(edges) if placement(e[0]) != placement(e[1])],
                split_groups=sorted(g for g, ids in groups.items() if len(ids) > 1), duplicates=duplicates)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    opts = parser.parse_args()
    d = opts.root
    result = audit(rows(d / "metadata/images.csv"), rows(d / "taco-candidate.csv"),
                   {s: rows(d / s) for s in SOURCES})
    result["scope"] = "Saved records only; no image rehash, scene identification or lock certification."
    print(json.dumps(result, indent=2, sort_keys=True))
    return int(bool(result["cut_edges"] or result["split_groups"]))


if __name__ == "__main__":
    raise SystemExit(main())
