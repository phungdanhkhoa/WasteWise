import unittest
from scene_readiness import LABELS, audit


def fixture():
    raw = [dict(file=n, image_id=n, sha256=n*64, pixel="0"*64) for n in ("a", "b")]
    can = [dict(file=n, image_id=n, group_id="g", fold="1", scene_review="pending",
                **{k: int(k == "plastic" or (n == "b" and k == "ignore")) for k in LABELS}) for n in ("a", "b")]
    return raw, can, {"sample_edges": [dict(left="a", right="b"), dict(left="b", right="a")]}


class SceneReadinessTests(unittest.TestCase):
    def test_duplicate_stays_visible_even_when_same_fold(self):
        result = audit(*fixture())
        self.assertEqual(result["unique_edges"], 1)
        self.assertEqual(result["cut_edges"], [])
        self.assertEqual(result["duplicates"]["sha256"], {})
        items = result["duplicates"]["pixel"]["0"*64]
        self.assertEqual([r["counts"]["ignore"] for r in items], [0, 1])

    def test_cross_fold(self):
        raw, can, links = fixture()
        can[1]["fold"] = "2"
        result = audit(raw, can, links)
        self.assertEqual(result["cut_edges"], [["a", "b"]])
        self.assertEqual(result["split_groups"], ["g"])

    def test_unknown_endpoint_is_not_skipped(self):
        raw, can, links = fixture()
        links["sample_edges"][0]["right"] = "missing"
        with self.assertRaisesRegex(ValueError, "Unknown endpoint"):
            audit(raw, can, links)
