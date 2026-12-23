"""Synthetic envelope and score fixtures for the spatial matching scaffold."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from match_features import match  # noqa: E402


def feature(feature_id, x, y, class_name="example"):
    return {"id": feature_id, "bbox": [x, y, x + 1, y + 1], "class": class_name, "tile": [10, 0, 0]}


def partition(**overrides):
    return {
        "area": "synthetic",
        "native_zoom": 10,
        "geometry_kind": "line",
        "family": "roads",
        "buffer_m": 2,
        "min_geometry_score": 0.8,
        "source": [],
        "target": [],
        **overrides,
    }


def document(*partitions):
    return {
        "projected_crs": "synthetic metre grid",
        "source_revision": "source-fixture-v1",
        "target_revision": "target-fixture-v1",
        "partitions": list(partitions),
    }


def score(source_id, target_id, geometry_score, semantic_score=1):
    return {
        "source_id": source_id,
        "target_id": target_id,
        "geometry_score": geometry_score,
        "semantic_score": semantic_score,
    }


class MatchFeaturesTests(unittest.TestCase):
    def test_candidate_envelope_boundary_and_partition_denominators(self):
        primary = partition(
            source=[feature("s", 0, 0, "source-class")],
            target=[
                feature("touch", 3, 3, "different-class"),
                feature("left", -4, 0),
                feature("right", 4, 0),
                feature("above", 0, 4),
                feature("below", 0, -4),
            ],
        )
        separate = [
            partition(**changes, target=[feature("separate", 0, 0)])
            for changes in ({"area": "hold-out"}, {"native_zoom": 14}, {"geometry_kind": "polygon"}, {"family": "rail"})
        ]
        report = match(document(primary, *separate), candidates_only=True)
        first, *others = report["partitions"]
        self.assertEqual(report["mode"], "candidates_only")
        self.assertEqual(first["candidates"], [{
            "source_id": "s", "target_id": "touch",
            "source_class": "source-class", "target_class": "different-class",
        }])
        self.assertEqual(first["denominators"], {
            "source_features": 1, "target_features": 5,
            "possible_pairs": 5, "pruned_pairs": 4, "candidate_pairs": 1,
        })
        for result in others:
            self.assertEqual(result["candidates"], [])
            self.assertEqual(result["denominators"]["possible_pairs"], 0)

    def test_assignment_uses_geometry_and_keeps_competing_edges(self):
        report = match(document(partition(
            source=[
                feature("s1", 0, 0), feature("s2", 4, 0), feature("s3", 20, 0, "different-class"),
                feature("s4", 40, 0), feature("s5", 60, 0),
            ],
            target=[
                feature("t1", -2, 0), feature("t2", 2, 0), feature("t3", 20, 0),
                feature("t4", 40, 0), feature("t5", 80, 0),
            ],
            scores=[
                score("s1", "t1", 0.98), score("s1", "t2", 0.81, 0),
                score("s2", "t2", 0.88), score("s3", "t3", 0.8, 0),
                score("s4", "t4", 0.79),
            ],
            rule_id="fixture-rule",
            sample_role="hold-out",
        )))
        result = report["partitions"][0]
        statuses = {(pair["source_id"], pair["target_id"]): pair["status"] for pair in result["candidates"]}
        self.assertEqual(statuses, {
            ("s1", "t1"): "ambiguous", ("s1", "t2"): "ambiguous", ("s2", "t2"): "ambiguous",
            ("s3", "t3"): "one_to_one", ("s4", "t4"): "rejected",
        })
        for side in ("source", "target"):
            self.assertEqual([feature["status"] for feature in result[side]], [
                "ambiguous", "ambiguous", "one_to_one", "unmatched", "unmatched",
            ])
        self.assertEqual(result["denominators"], {
            "source_features": 5, "target_features": 5, "possible_pairs": 25,
            "pruned_pairs": 20, "candidate_pairs": 5,
            "pairs_by_status": {"one_to_one": 1, "ambiguous": 3, "rejected": 1},
            "source_by_status": {"one_to_one": 1, "ambiguous": 2, "unmatched": 2},
            "target_by_status": {"one_to_one": 1, "ambiguous": 2, "unmatched": 2},
        })
        self.assertEqual(result["candidates"][3]["semantic_score"], 0)
        self.assertEqual(result["candidates"][3]["geometry_score"], 0.8)
        self.assertEqual(result["source"][2]["tile"], [10, 0, 0])
        self.assertEqual(result["rule_id"], "fixture-rule")
        self.assertEqual(result["sample_role"], "hold-out")
        self.assertEqual(report["source_revision"], "source-fixture-v1")

    def test_rejects_malformed_and_incomplete_score_sets(self):
        valid = score("s", "t", 0.9)
        for scores, message in (
            ([], "have no geometry score"),
            ([valid, valid], "duplicate score"),
            ([score("s", "far", 0.9)], "outside the candidate set"),
            ([score("s", "t", float("nan"))], "must be a finite number"),
            ([score("s", "t", 0.9, 1.1)], r"semantic_score must be in \[0, 1\]"),
        ):
            with self.subTest(message=message):
                with self.assertRaisesRegex(ValueError, message):
                    match(document(partition(
                        source=[feature("s", 0, 0)],
                        target=[feature("t", 0, 0), feature("far", 20, 0)],
                        scores=scores,
                    )))

    def test_rejects_nonunique_partitions_and_feature_ids(self):
        with self.assertRaisesRegex(ValueError, "duplicate partition"):
            match(document(partition(), partition()))
        with self.assertRaisesRegex(ValueError, "duplicate source feature id"):
            match(document(partition(source=[feature("s", 0, 0), feature("s", 1, 0)])))

    def test_cli_writes_report_for_empty_candidate_set(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture = Path(directory) / "fixture.json"
            fixture.write_text(json.dumps(document(partition(source=[feature("s", 0, 0)]))), encoding="utf-8")
            completed = subprocess.run(
                [sys.executable, str(Path(__file__).resolve().parents[1] / "scripts" / "match_features.py"), str(fixture)],
                check=True, capture_output=True, text=True,
            )
        report = json.loads(completed.stdout)
        self.assertEqual(report["mode"], "scored")
        self.assertEqual(report["partitions"][0]["source"][0]["status"], "unmatched")


if __name__ == "__main__":
    unittest.main()
