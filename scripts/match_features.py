#!/usr/bin/env python3
"""Screen and classify candidate matches using externally measured geometry.

The JSON input object has projected_crs, source_revision, target_revision
(strings) and partitions (an array). Each partition has area, native_zoom,
geometry_kind (point, line or polygon), family, buffer_m, min_geometry_score,
source and target (feature arrays). Optional rule_id and sample_role identify
the decision under test and the calibration or hold-out sample.

Each feature has a string id, unique on its side of the partition, and a bbox
[min_x, min_y, max_x, max_y] in metres in the declared common projected CRS.
Optional class and tile fields carry the original class and XYZ provenance.
The caller supplies the projected envelopes and handles clipping, seams and
duplicate fragments. Counts refer to input records, which may be fragments.

Use --candidates-only to list pairs whose envelopes intersect after buffering
the source envelope on each axis. Then supply a scores array in each partition
with exactly one record per candidate: source_id, target_id and geometry_score.
Scores are in [0, 1], with higher scores indicating better agreement. Optional
semantic_score uses the same range and plays no role in assignment. The caller
chooses and calibrates the geometry measure and threshold for the family and
zoom. Candidate pairs meeting the threshold are one-to-one only when each
endpoint has exactly one plausible pair. All other plausible pairs are
ambiguous. Below-threshold candidates are rejected. A feature with no
plausible pair is unmatched, whether or not its envelope had a candidate.
The report gives input feature, possible pair, pruned pair and candidate pair
counts per partition, with separate feature and pair status counts when scored.
This scaffold leaves split and merged features for review.
"""

from __future__ import annotations

import argparse
from bisect import bisect_right
from collections import Counter
from itertools import islice
import json
import math
from pathlib import Path


def array(value, field):
    if not isinstance(value, list):
        raise ValueError(f"{field} must be an array")
    return value


def record(value, field):
    if not isinstance(value, dict):
        raise ValueError(f"{field} must be an object")
    return value


def nonempty_string(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")
    return value


def finite_number(value, field):
    if type(value) not in (int, float):
        raise ValueError(f"{field} must be a finite number")
    try:
        if math.isfinite(value):
            return value
    except OverflowError:
        pass
    raise ValueError(f"{field} must be a finite number")


def score_value(value, field):
    if not 0 <= finite_number(value, field) <= 1:
        raise ValueError(f"{field} must be in [0, 1]")
    return value


def features(values, field):
    indexed = {}
    for value in array(values, field):
        feature = record(value, "feature")
        feature_id = nonempty_string(feature.get("id"), "feature id")
        if feature_id in indexed:
            raise ValueError(f"duplicate {field} feature id {feature_id!r}")
        bbox = array(feature.get("bbox"), "bbox")
        if len(bbox) != 4:
            raise ValueError("bbox must contain four coordinates")
        min_x, min_y, max_x, max_y = (finite_number(coord, "bbox coordinate") for coord in bbox)
        if min_x > max_x or min_y > max_y:
            raise ValueError("bbox minima must be no greater than maxima")
        indexed[feature_id] = {key: feature[key] for key in ("id", "bbox", "class", "tile") if key in feature}
    return indexed


def candidate_pairs(source, target, buffer_m):
    targets_by_min_x = sorted(target.values(), key=lambda feature: feature["bbox"][0])
    target_min_x = [feature["bbox"][0] for feature in targets_by_min_x]
    for source_id, feature in source.items():
        min_x, min_y, max_x, max_y = feature["bbox"]
        end = bisect_right(target_min_x, max_x + buffer_m)
        for other in islice(targets_by_min_x, end):
            _, other_min_y, other_max_x, other_max_y = other["bbox"]
            if other_max_x < min_x - buffer_m:
                continue
            if other_max_y >= min_y - buffer_m and other_min_y <= max_y + buffer_m:
                yield source_id, other["id"]


def read_scores(values, candidates):
    scores = {}
    for value in array(values, "scores"):
        row = record(value, "score")
        pair = tuple(nonempty_string(row.get(key), key) for key in ("source_id", "target_id"))
        if pair not in candidates:
            raise ValueError(f"score supplied for a pair outside the candidate set {pair!r}")
        if pair in scores:
            raise ValueError(f"duplicate score for candidate {pair!r}")
        scores[pair] = {"geometry_score": score_value(row.get("geometry_score"), "geometry_score")}
        if "semantic_score" in row:
            scores[pair]["semantic_score"] = score_value(row["semantic_score"], "semantic_score")
    if len(scores) != len(candidates):
        raise ValueError(f"{len(candidates) - len(scores)} candidate pair(s) have no geometry score")
    return scores


def decide_pairs(pairs, scores, threshold):
    plausible = [pair for pair in pairs if scores[pair]["geometry_score"] >= threshold]
    source_degree = Counter(source_id for source_id, _ in plausible)
    target_degree = Counter(target_id for _, target_id in plausible)
    decisions = dict.fromkeys(pairs, "rejected")
    for pair in plausible:
        source_id, target_id = pair
        decisions[pair] = "one_to_one" if source_degree[source_id] == target_degree[target_id] == 1 else "ambiguous"
    return decisions


def feature_decisions(features_by_id, pair_decisions, side):
    statuses = dict.fromkeys(features_by_id, "unmatched")
    for pair, status in pair_decisions.items():
        if status != "rejected":
            statuses[pair[side]] = status
    return statuses


def match_partition(partition, candidates_only):
    area = nonempty_string(partition.get("area"), "area")
    zoom = partition.get("native_zoom")
    if type(zoom) is not int or zoom < 0:
        raise ValueError("native_zoom must be a non-negative integer")
    kind = partition.get("geometry_kind")
    if kind not in ("point", "line", "polygon"):
        raise ValueError("geometry_kind must be point, line or polygon")
    family = nonempty_string(partition.get("family"), "family")
    buffer_m = finite_number(partition.get("buffer_m"), "buffer_m")
    if buffer_m < 0:
        raise ValueError("buffer_m must be non-negative")
    threshold = score_value(partition.get("min_geometry_score"), "min_geometry_score")
    source = features(partition.get("source"), "source")
    target = features(partition.get("target"), "target")
    pairs = sorted(candidate_pairs(source, target, buffer_m))
    possible = len(source) * len(target)
    denominators = {
        "source_features": len(source),
        "target_features": len(target),
        "possible_pairs": possible,
        "pruned_pairs": possible - len(pairs),
        "candidate_pairs": len(pairs),
    }
    candidates = []
    for source_id, target_id in pairs:
        candidates.append({
            "source_id": source_id,
            "target_id": target_id,
            "source_class": source[source_id].get("class"),
            "target_class": target[target_id].get("class"),
        })
    if not candidates_only:
        scores = read_scores(partition.get("scores", []), set(pairs))
        decisions = decide_pairs(pairs, scores, threshold)
        source_status = feature_decisions(source, decisions, 0)
        target_status = feature_decisions(target, decisions, 1)
        pair_counts = Counter(decisions.values())
        denominators["pairs_by_status"] = {status: pair_counts[status] for status in ("one_to_one", "ambiguous", "rejected")}
        for side, statuses in (("source", source_status), ("target", target_status)):
            counts = Counter(statuses.values())
            denominators[f"{side}_by_status"] = {status: counts[status] for status in ("one_to_one", "ambiguous", "unmatched")}
        for pair, candidate in zip(pairs, candidates):
            candidate.update(scores[pair], status=decisions[pair])
        for values, statuses in ((source, source_status), (target, target_status)):
            for feature_id, status in statuses.items():
                values[feature_id]["status"] = status
    result = {
        "area": area, "native_zoom": zoom, "geometry_kind": kind, "family": family,
        "buffer_m": buffer_m, "min_geometry_score": threshold,
        "source": list(source.values()), "target": list(target.values()),
        "denominators": denominators, "candidates": candidates,
    }
    for key in ("rule_id", "sample_role"):
        if key in partition:
            result[key] = nonempty_string(partition[key], key)
    return (area, zoom, kind, family), result


def match(document, *, candidates_only=False):
    document = record(document, "input")
    report = {
        key: nonempty_string(document.get(key), key)
        for key in ("projected_crs", "source_revision", "target_revision")
    }
    report["mode"] = "candidates_only" if candidates_only else "scored"
    report["partitions"] = []
    seen = set()
    for index, value in enumerate(array(document.get("partitions"), "partitions")):
        try:
            key, result = match_partition(record(value, "partition"), candidates_only)
            if key in seen:
                raise ValueError(f"duplicate partition {key!r}")
        except ValueError as exc:
            raise ValueError(f"partition {index}: {exc}") from exc
        seen.add(key)
        report["partitions"].append(result)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("input", type=Path, help="input JSON path; report is written to standard output")
    parser.add_argument("--candidates-only", action="store_true", help="list envelope candidates without scoring")
    args = parser.parse_args(argv)
    try:
        with args.input.open(encoding="utf-8") as handle:
            report = match(json.load(handle), candidates_only=args.candidates_only)
        print(json.dumps(report, indent=2, allow_nan=False))
    except (OSError, ValueError) as exc:
        parser.exit(2, f"{parser.prog}: {exc}\n")


if __name__ == "__main__":
    main()
