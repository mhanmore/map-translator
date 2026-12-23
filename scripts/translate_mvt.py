#!/usr/bin/env python3
"""Translate explicitly selected OS Open Zoomstack tiles to experimental OMT-shaped MBTiles.

Writes a JSON report to stdout. Feature provenance is grouped by output layer
in output feature order. Source feature indexes and IDs are tile-local.
Packed geometry payloads retain their original bytes. Unpacked payloads are
packed when written. The first occurrence of an ID within an output layer
retains it, and later occurrences are recorded in the provenance report.
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from contextlib import closing
from dataclasses import dataclass
import gzip
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import zlib

from inspect_mbtiles import DecodeError, decompress, fields, packed, xyz_bounds


MAX_TILES = 24
MAX_TILE_BYTES = 8_000_000
MAX_NATIVE_ZOOM = 14
RULES_VERSION = 1
SCHEMA_ATTRIBUTION = ('<a href="https://openmaptiles.org/">OpenMapTiles schema</a> '
                      '(<a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>)')
XYZ = tuple[int, int, int]
POINT, POLYGON = 1, 3


@dataclass(frozen=True)
class Rule:
    id: str
    geometry: int
    target: str
    category: str | None = None
    target_class: str | None = None
    name_key: str | None = None


# Strict uses supported source facts at native zooms. These rules are experimental candidates.
# Evidence: Phase 1 crosswalk CW-002, CW-021, CW-032/034/036–038, CW-097, CW-110, CW-117.
RULES = {
    "sea": (Rule("sea_polygon", POLYGON, "water"),),
    "surfacewater": (Rule("surfacewater_polygon", POLYGON, "water"),),
    "woodland": (Rule("woodland_polygon", POLYGON, "landcover", target_class="wood"),),
    "buildings": (Rule("building_footprint", POLYGON, "building"),),
    "names": (
        Rule("named_city", POINT, "place", "City", "city", "name1"),
        Rule("named_country", POINT, "place", "Country", "country", "name1"),
        Rule("named_town", POINT, "place", "Town", "town", "name1"),
        Rule("named_village", POINT, "place", "Village", "village", "name1"),
        Rule("named_water", POINT, "water_name", "Water", name_key="name1"),
    ),
    "airports": (Rule("named_airport", POINT, "aerodrome_label", name_key="name"),),
}


@dataclass(frozen=True)
class Layer:
    name: str
    extent: int
    version: int | None
    keys: list[str]
    values: list[bytes]
    features: list[bytes]


@dataclass(frozen=True)
class Feature:
    id: int | None
    geometry: int
    commands: list[bytes]
    strings: dict[str, str]


def encode_varint(value: int) -> bytes:
    out = bytearray()
    while value > 127:
        out.append((value & 127) | 128)
        value >>= 7
    out.append(value)
    return bytes(out)


def encode_field(number: int, value: bytes | int) -> bytes:
    if isinstance(value, bytes):
        return encode_varint((number << 3) | 2) + encode_varint(len(value)) + value
    return encode_varint(number << 3) + encode_varint(value)


def read_layer(raw: bytes) -> Layer:
    name, extent, version = "", 4096, None
    keys, values, features = [], [], []
    for number, wire, value in fields(raw):
        if (number, wire) == (1, 2):
            name = value.decode("utf-8")
        elif (number, wire) == (2, 2):
            features.append(value)
        elif (number, wire) == (3, 2):
            keys.append(value.decode("utf-8"))
        elif (number, wire) == (4, 2):
            values.append(value)
        elif (number, wire) == (5, 0):
            extent = value
        elif (number, wire) == (15, 0):
            version = value
    if not name or not 1 <= extent < 2**32:
        raise DecodeError("MVT layer requires a name and a valid extent")
    return Layer(name, extent, version, keys, values, features)


def read_feature(raw: bytes, layer: Layer, required_keys: set[str]) -> Feature:
    feature_id, geometry = None, 0
    commands, tags = [], []
    for number, wire, value in fields(raw):
        if (number, wire) == (1, 0):
            feature_id = value
        elif number == 2 and wire in (0, 2):
            tags.extend(packed(value) if wire == 2 else [value])
        elif (number, wire) == (3, 0):
            geometry = value
        elif number == 4 and wire in (0, 2):
            # Keep each packed payload intact, including non-canonical varints.
            chunk = value if wire == 2 else encode_varint(value)
            if any(command >= 2**32 for command in packed(chunk)):
                raise DecodeError("MVT geometry contains a value outside uint32")
            if chunk:
                commands.append(chunk)
    if feature_id is not None and feature_id >= 2**64:
        raise DecodeError("MVT feature ID exceeds uint64")
    if len(tags) % 2:
        raise DecodeError("Odd number of feature tag indexes")
    strings = {}
    seen_keys = set()
    for index in range(0, len(tags), 2):
        key_index, value_index = tags[index:index + 2]
        if key_index >= len(layer.keys) or value_index >= len(layer.values):
            raise DecodeError("Feature tag index out of range")
        key = layer.keys[key_index]
        if key in required_keys:
            if key in seen_keys:
                raise DecodeError(f"Duplicate source property {key}")
            seen_keys.add(key)
            value_fields = list(fields(layer.values[value_index]))
            if len(value_fields) == 1 and value_fields[0][:2] == (1, 2):
                strings[key] = value_fields[0][2].decode("utf-8")
    return Feature(feature_id, geometry, commands, strings)


def select_rule(feature: Feature, rules: tuple[Rule, ...]) -> tuple[Rule | None, str | None]:
    valid_geometry = tuple(rule for rule in rules if rule.geometry == feature.geometry)
    if not valid_geometry:
        return None, "unsupported_geometry"
    if not feature.commands:
        return None, "missing_geometry"
    for rule in valid_geometry:
        if rule.category is not None and feature.strings.get("type") != rule.category:
            continue
        if rule.name_key is not None and not feature.strings.get(rule.name_key, "").strip():
            return None, "missing_or_invalid_name"
        return rule, None
    return None, "unsupported_or_missing_category"


class OutputLayer:
    def __init__(self, extent: int):
        self.extent = extent
        self.features: list[bytes] = []
        self.keys: dict[str, int] = {}
        self.values: dict[str, int] = {}
        self.ids: set[int] = set()

    def add(self, feature: Feature, properties: dict[str, str]) -> bool:
        out = bytearray()
        id_preserved = feature.id is not None and feature.id not in self.ids
        if id_preserved:
            self.ids.add(feature.id)
            out.extend(encode_field(1, feature.id))
        if properties:
            tags = bytearray()
            for key, value in sorted(properties.items()):
                tags.extend(encode_varint(self.keys.setdefault(key, len(self.keys))))
                tags.extend(encode_varint(self.values.setdefault(value, len(self.values))))
            out.extend(encode_field(2, bytes(tags)))
        out.extend(encode_field(3, feature.geometry))
        for commands in feature.commands:
            out.extend(encode_field(4, commands))
        self.features.append(encode_field(2, bytes(out)))
        return id_preserved

    def encode(self, name: str) -> bytes:
        out = bytearray(encode_field(1, name.encode("utf-8")))
        for feature in self.features:
            out.extend(feature)
        for key in self.keys:
            out.extend(encode_field(3, key.encode("utf-8")))
        for value in self.values:
            out.extend(encode_field(4, encode_field(1, value.encode("utf-8"))))
        out.extend(encode_field(5, self.extent))
        out.extend(encode_field(15, 2))
        return encode_field(3, bytes(out))


def translate_tile(raw: bytes) -> tuple[bytes, dict]:
    outputs: dict[str, OutputLayer] = {}
    source_counts, rule_counts, id_collisions = Counter(), Counter(), Counter()
    omissions = defaultdict(Counter)
    provenance = defaultdict(list)
    for number, wire, layer_raw in fields(raw):
        if (number, wire) != (3, 2):
            continue
        layer = read_layer(layer_raw)
        if layer.name in source_counts:
            raise DecodeError(f"Duplicate source layer {layer.name}")
        source_counts[layer.name] = len(layer.features)
        rules = RULES.get(layer.name)
        if rules is None:
            if layer.features:
                omissions[layer.name]["unsupported_layer"] = len(layer.features)
            continue
        if layer.version != 2:
            raise DecodeError(f"Source layer {layer.name} must use MVT version 2")
        required_keys = {rule.name_key for rule in rules if rule.name_key is not None}
        if any(rule.category is not None for rule in rules):
            required_keys.add("type")
        for index, feature_raw in enumerate(layer.features):
            feature = read_feature(feature_raw, layer, required_keys)
            rule, reason = select_rule(feature, rules)
            if rule is None:
                omissions[layer.name][reason] += 1
                continue
            output = outputs.get(rule.target)
            if output is None:
                output = outputs[rule.target] = OutputLayer(layer.extent)
            if output.extent != layer.extent:
                # One target layer has one extent. The first emitted feature sets it.
                omissions[layer.name]["extent_conflict"] += 1
                continue
            properties = {}
            if rule.target_class is not None:
                properties["class"] = rule.target_class
            if rule.name_key is not None:
                properties["name"] = feature.strings[rule.name_key]
            id_preserved = output.add(feature, properties)
            if feature.id is not None and not id_preserved:
                id_collisions[rule.target] += 1
            rule_counts[rule.id] += 1
            provenance[rule.target].append({
                "source_layer": layer.name,
                "source_feature_index": index,
                "source_id": str(feature.id) if feature.id is not None else None,
                "id_preserved": id_preserved,
                "rule": rule.id,
            })
    return b"".join(outputs[name].encode(name) for name in sorted(outputs)), {
        "source_feature_counts": dict(source_counts),
        "target_feature_counts": {name: len(layer.features) for name, layer in outputs.items()},
        "target_fields": {name: dict.fromkeys(layer.keys, "String") for name, layer in outputs.items()},
        "target_extents": {name: layer.extent for name, layer in outputs.items()},
        "rule_counts": dict(rule_counts),
        "omissions": {name: dict(counts) for name, counts in omissions.items()},
        "id_collisions": dict(id_collisions),
        "provenance": dict(provenance),
    }


def tile_key(value: str) -> XYZ:
    try:
        z, x, y = map(int, value.split("/"))
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Tile keys must be Z/X/Y") from exc
    return z, x, y


def translate_mbtiles(source: Path, output: Path, keys: list[XYZ], attribution: str | None = None) -> dict:
    if not 1 <= len(keys) <= MAX_TILES:
        raise ValueError(f"Select between 1 and {MAX_TILES} XYZ tiles")
    if len(set(keys)) != len(keys):
        raise ValueError("Duplicate XYZ tile keys")
    for z, x, y in keys:
        if not (0 <= z <= MAX_NATIVE_ZOOM and 0 <= x < (1 << z) and 0 <= y < (1 << z)):
            raise ValueError(f"Invalid native XYZ tile {z}/{x}/{y}")
    if output.exists():
        raise FileExistsError(f"Output already exists: {output}")
    # Stage beside the final path, then publish with an exclusive hard link.
    uri = f"{source.resolve().as_uri()}?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as src, tempfile.TemporaryDirectory(dir=output.parent) as stage:
        staged = Path(stage) / "translated.mbtiles"
        with closing(sqlite3.connect(staged)) as dst, dst:
            report = build_sample(src, dst, sorted(keys), attribution)
        os.link(staged, output)
    return report


def build_sample(src: sqlite3.Connection, dst: sqlite3.Connection, keys: list[XYZ], attribution: str | None) -> dict:
    src.execute("BEGIN")
    metadata = dict(src.execute("SELECT name, value FROM metadata WHERE name IN ('format', 'attribution')"))
    if metadata.get("format") != "pbf":
        raise ValueError("Source metadata must declare format=pbf")
    notices = [notice.strip() for notice in (metadata.get("attribution"), attribution) if notice and notice.strip()]
    if not notices:
        raise ValueError("Provide the source release attribution with --attribution")
    notices.append(SCHEMA_ATTRIBUTION)

    dst.execute("CREATE TABLE metadata (name TEXT PRIMARY KEY, value TEXT NOT NULL)")
    dst.execute("CREATE TABLE tiles (zoom_level INTEGER, tile_column INTEGER, tile_row INTEGER, tile_data BLOB NOT NULL, "
                "PRIMARY KEY (zoom_level, tile_column, tile_row))")
    layer_metadata = {}
    found, missing, bounds = [], [], []
    for z, x, y in keys:
        tms_row = (1 << z) - 1 - y
        row = src.execute(
            "SELECT CASE WHEN length(tile_data) <= ? THEN tile_data END FROM tiles "
            "WHERE zoom_level=? AND tile_column=? AND tile_row=?", (MAX_TILE_BYTES, z, x, tms_row),
        ).fetchone()
        if row is None:
            missing.append([z, x, y])
            continue
        if row[0] is None:
            raise DecodeError(f"Missing tile data or compressed byte limit exceeded at {z}/{x}/{y}")
        try:
            raw, encoding = decompress(row[0], MAX_TILE_BYTES)
            translated, report = translate_tile(raw)
        except (DecodeError, UnicodeError, zlib.error) as exc:
            raise DecodeError(f"Cannot translate {z}/{x}/{y}: {exc}") from exc
        buffer = io.BytesIO()
        with gzip.GzipFile(fileobj=buffer, mode="wb", mtime=0) as encoded:
            encoded.write(translated)
        dst.execute("INSERT INTO tiles VALUES (?, ?, ?, ?)", (z, x, tms_row, buffer.getvalue()))
        found.append({"xyz": [z, x, y], "tms_row": tms_row,
                      "source_encoding": encoding, "source_tile_sha256": sha256(row[0]).hexdigest(), **report})
        bounds.append(xyz_bounds(z, x, y))
        for name, properties in report["target_fields"].items():
            info = layer_metadata.setdefault(name, {"id": name, "fields": {}, "minzoom": z, "maxzoom": z})
            info["fields"].update(properties)
            info["maxzoom"] = z
    if not found:
        raise ValueError("None of the selected XYZ tiles were found")

    envelope = [min(tile[0] for tile in bounds), min(tile[1] for tile in bounds),
                max(tile[2] for tile in bounds), max(tile[3] for tile in bounds)]
    vector_layers = [layer_metadata[name] for name in sorted(layer_metadata)]
    dst.executemany("INSERT INTO metadata VALUES (?, ?)", (
        ("name", "Experimental OS to OMT translation"), ("type", "overlay"), ("format", "pbf"),
        ("version", str(RULES_VERSION)), ("minzoom", str(found[0]["xyz"][0])),
        ("maxzoom", str(found[-1]["xyz"][0])), ("bounds", ",".join(map(str, envelope))),
        ("attribution", " | ".join(dict.fromkeys(notices))),
        ("json", json.dumps({"vector_layers": vector_layers}, sort_keys=True, ensure_ascii=False)),
    ))
    return {"profile": "strict", "rules_version": RULES_VERSION, "missing_xyz": missing,
            "tiles": found, "vector_layers": vector_layers}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Read-only OS vector MBTiles")
    parser.add_argument("output", type=Path, help="New destination MBTiles")
    parser.add_argument("--tile", type=tile_key, action="append", metavar="Z/X/Y", required=True,
                        help=f"Native XYZ tile (repeatable, up to {MAX_TILES})")
    parser.add_argument("--attribution", help="Source release notice, required if missing from source metadata")
    args = parser.parse_args(argv)
    try:
        report = translate_mbtiles(args.source, args.output, args.tile, args.attribution)
        json.dump(report, sys.stdout, ensure_ascii=False, indent=2, sort_keys=True)
        sys.stdout.write("\n")
    except (OSError, sqlite3.Error, ValueError) as exc:
        parser.exit(2, f"translate_mvt: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
