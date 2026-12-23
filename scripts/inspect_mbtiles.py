#!/usr/bin/env python3
"""Read a bounded sample of vector MBTiles without modifying the source file.

No third-party Python package is required. Coordinates in the report are XYZ;
MBTiles rows are TMS. Boundary contacts are warnings, not topology claims.
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import sqlite3
import struct
import sys
import zlib


class DecodeError(ValueError):
    pass


def varint(data: bytes, pos: int) -> tuple[int, int]:
    value = 0
    for shift in range(0, 70, 7):
        if pos >= len(data):
            raise DecodeError("Truncated varint")
        byte = data[pos]
        pos += 1
        value |= (byte & 127) << shift
        if byte < 128:
            return value, pos
    raise DecodeError("Oversized varint")


def fields(data: bytes):
    pos = 0
    while pos < len(data):
        tag, pos = varint(data, pos)
        number, wire = tag >> 3, tag & 7
        if number == 0:
            raise DecodeError("Invalid field number")
        if wire == 0:
            value, pos = varint(data, pos)
        elif wire == 1:
            if pos + 8 > len(data):
                raise DecodeError("Truncated fixed64")
            value, pos = data[pos:pos + 8], pos + 8
        elif wire == 2:
            length, pos = varint(data, pos)
            if pos + length > len(data):
                raise DecodeError("Truncated length-delimited field")
            value, pos = data[pos:pos + length], pos + length
        elif wire == 5:
            if pos + 4 > len(data):
                raise DecodeError("Truncated fixed32")
            value, pos = data[pos:pos + 4], pos + 4
        else:
            raise DecodeError(f"Unsupported protobuf wire type {wire}")
        yield number, wire, value


def packed(raw: bytes) -> list[int]:
    result = []
    pos = 0
    while pos < len(raw):
        value, pos = varint(raw, pos)
        result.append(value)
    return result


def signed(value: int) -> int:
    return (value >> 1) ^ -(value & 1)


def decode_value(raw: bytes):
    for number, wire, value in fields(raw):
        if number == 1 and wire == 2:
            return value.decode("utf-8", errors="replace")
        if number == 2 and wire == 5:
            return struct.unpack("<f", value)[0]
        if number == 3 and wire == 1:
            return struct.unpack("<d", value)[0]
        if number == 4 and wire == 0:
            return value - (1 << 64) if value >= (1 << 63) else value
        if number == 5 and wire == 0:
            return value
        if number == 6 and wire == 0:
            return signed(value)
        if number == 7 and wire == 0:
            return bool(value)
    raise DecodeError("MVT value has no supported field")


def boundary_contact(commands: list[int], extent: int) -> bool:
    x = y = pos = 0
    while pos < len(commands):
        command = commands[pos]
        pos += 1
        kind, count = command & 7, command >> 3
        if kind in (1, 2):
            for _ in range(count):
                if pos + 1 >= len(commands):
                    raise DecodeError("Truncated geometry command")
                x += signed(commands[pos])
                y += signed(commands[pos + 1])
                pos += 2
                if x <= 0 or y <= 0 or x >= extent or y >= extent:
                    return True
        elif kind != 7:
            raise DecodeError(f"Unknown geometry command {kind}")
    return False


def decode_tile(raw: bytes) -> list[dict]:
    result = []
    for number, wire, layer_raw in fields(raw):
        if number != 3 or wire != 2:
            continue
        name = None
        extent = 4096
        keys, values, features = [], [], []
        for field, kind, value in fields(layer_raw):
            if field == 1 and kind == 2:
                name = value.decode("utf-8", errors="replace")
            elif field == 2 and kind == 2:
                features.append(value)
            elif field == 3 and kind == 2:
                keys.append(value.decode("utf-8", errors="replace"))
            elif field == 4 and kind == 2:
                values.append(decode_value(value))
            elif field == 5 and kind == 0:
                extent = value
        if not name or extent <= 0:
            raise DecodeError("MVT layer missing name or valid extent")
        decoded = []
        for feature in features:
            fid, tags, geometry, commands = None, [], 0, []
            for field, kind, value in fields(feature):
                if field == 1 and kind == 0:
                    fid = value
                elif field == 2 and kind == 2:
                    tags = packed(value)
                elif field == 3 and kind == 0:
                    geometry = value
                elif field == 4 and kind == 2:
                    commands = packed(value)
            if len(tags) % 2:
                raise DecodeError("Odd number of feature tag indexes")
            properties = {}
            for key, val in zip(tags[::2], tags[1::2]):
                try:
                    properties[keys[key]] = values[val]
                except IndexError as exc:
                    raise DecodeError("Feature tag index out of range") from exc
            decoded.append({"id": fid, "geometry": {1: "Point", 2: "LineString", 3: "Polygon"}.get(geometry, "Unknown"),
                            "properties": properties, "boundary_contact": boundary_contact(commands, extent)})
        result.append({"name": name, "extent": extent, "features": decoded})
    return result


def decompress(raw: bytes, max_bytes: int) -> tuple[bytes, str]:
    if raw[:2] == b"\x1f\x8b":
        encoding, decoder = "gzip", zlib.decompressobj(16 + zlib.MAX_WBITS)
    elif raw[:2] in (b"\x78\x01", b"\x78\x9c", b"\x78\xda"):
        encoding, decoder = "zlib", zlib.decompressobj()
    else:
        if len(raw) > max_bytes:
            raise DecodeError("Tile exceeds decoded byte limit")
        return raw, "none"
    data = decoder.decompress(raw, max_bytes + 1)
    if len(data) > max_bytes or decoder.unconsumed_tail:
        raise DecodeError("Tile exceeds decoded byte limit")
    data += decoder.flush(max_bytes + 1 - len(data))
    if len(data) > max_bytes or not decoder.eof:
        raise DecodeError("Tile exceeds decoded byte limit or is truncated")
    return data, encoding


def xyz_bounds(z: int, x: int, y: int) -> list[float]:
    n = 2 ** z
    west, east = x / n * 360 - 180, (x + 1) / n * 360 - 180
    north = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / n))))
    south = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * (y + 1) / n))))
    return [west, south, east, north]


def inspect(path: Path, tile_keys: list[tuple[int, int, int]] | None = None,
            max_tiles: int = 24, max_tile_bytes: int = 8_000_000) -> dict:
    if max_tiles < 1 or max_tile_bytes < 1:
        raise ValueError("Limits must be positive")
    uri = f"file:{path.resolve().as_posix()}?mode=ro"
    with sqlite3.connect(uri, uri=True) as db:
        metadata = dict(db.execute("SELECT name, value FROM metadata ORDER BY name"))
        zoom_range = db.execute("SELECT MIN(zoom_level), MAX(zoom_level) FROM tiles").fetchone()
        if tile_keys:
            if len(tile_keys) > max_tiles:
                raise ValueError("Explicit tile list exceeds --max-tiles")
            rows = []
            for z, x, y in tile_keys:
                if z < 0 or x < 0 or y < 0 or x >= 2 ** z or y >= 2 ** z:
                    raise ValueError("Invalid XYZ tile key")
                tms = 2 ** z - 1 - y
                record = db.execute("SELECT tile_data FROM tiles WHERE zoom_level=? AND tile_column=? AND tile_row=?", (z, x, tms)).fetchone()
                if record:
                    rows.append((z, x, tms, record[0]))
        else:
            rows = db.execute("SELECT zoom_level, tile_column, tile_row, tile_data FROM tiles ORDER BY zoom_level, tile_column, tile_row LIMIT ?", (max_tiles,)).fetchall()
    report = {"input": path.name, "metadata": metadata, "native_zoom_range": list(zoom_range),
              "selection": {"method": "explicit_xyz" if tile_keys else "ordered_first", "max_tiles": max_tiles,
                            "requested_xyz": [list(k) for k in tile_keys] if tile_keys else None},
              "tiles": [], "layers": {}, "warnings": []}
    layers = defaultdict(lambda: {"feature_count": 0, "geometries": Counter(), "extents": Counter(), "properties": defaultdict(lambda: {"types": Counter(), "present": 0}),
                                  "classification_values": defaultdict(Counter), "zoom_counts": Counter(), "boundary_contacts": 0,
                                  "feature_ids_present": 0, "repeated_feature_ids": 0})
    seen_ids = defaultdict(set)
    classification_keys = {"type", "class", "subclass", "kind", "category", "level"}
    for z, x, tms_y, raw in rows:
        if len(raw) > max_tile_bytes:
            raise DecodeError("Compressed tile exceeds byte limit")
        xyz_y = 2 ** z - 1 - tms_y
        decoded, encoding = decompress(raw, max_tile_bytes)
        tile_layers = decode_tile(decoded)
        entry = {"xyz": [z, x, xyz_y], "tms_row": tms_y, "compressed_bytes": len(raw),
                 "encoding": encoding, "wgs84_bounds": xyz_bounds(z, x, xyz_y),
                 "layers": {item["name"]: len(item["features"]) for item in tile_layers}}
        report["tiles"].append(entry)
        for item in tile_layers:
            name, extent = item["name"], item["extent"]
            layer = layers[name]
            layer["extents"][str(extent)] += 1
            for feature in item["features"]:
                layer["feature_count"] += 1
                layer["zoom_counts"][str(z)] += 1
                layer["geometries"][feature["geometry"]] += 1
                layer["boundary_contacts"] += int(feature["boundary_contact"])
                fid = feature["id"]
                if fid is not None:
                    layer["feature_ids_present"] += 1
                    if fid in seen_ids[(name, z)]:
                        layer["repeated_feature_ids"] += 1
                    seen_ids[(name, z)].add(fid)
                for key, value in feature["properties"].items():
                    layer["properties"][key]["present"] += 1
                    layer["properties"][key]["types"][type(value).__name__] += 1
                    if key.lower() in classification_keys:
                        layer["classification_values"][key][str(value)] += 1
    for name, layer in sorted(layers.items()):
        count = layer["feature_count"]
        report["layers"][name] = {"feature_count": count, "geometries": dict(sorted(layer["geometries"].items())),
            "extents": dict(sorted(layer["extents"].items())), "zoom_counts": dict(sorted(layer["zoom_counts"].items())),
            "boundary_contacts": layer["boundary_contacts"], "feature_ids_present": layer["feature_ids_present"],
            "repeated_feature_ids": layer["repeated_feature_ids"],
            "properties": {key: {"present": data["present"], "absent": count - data["present"],
                                 "types": dict(sorted(data["types"].items()))} for key, data in sorted(layer["properties"].items())},
            "classification_values": {key: dict(sorted(values.items())) for key, values in sorted(layer["classification_values"].items())}}
    if not rows:
        report["warnings"].append("No tiles selected or found; no empirical schema observations")
    if tile_keys:
        found = {tuple(tile["xyz"]) for tile in report["tiles"]}
        report["selection"]["missing_xyz"] = [list(key) for key in tile_keys if key not in found]
    report["warnings"].append("Boundary contacts and repeated IDs are hints only; clipped features and topology require spatial review")
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mbtiles", type=Path)
    parser.add_argument("--tile", action="append", default=[], metavar="Z/X/Y", help="Select an XYZ tile; repeatable")
    parser.add_argument("--max-tiles", type=int, default=24)
    parser.add_argument("--max-tile-bytes", type=int, default=8_000_000)
    parser.add_argument("--output", type=Path, help="Write JSON report (default: stdout)")
    args = parser.parse_args(argv)
    try:
        keys = [tuple(map(int, key.split("/"))) for key in args.tile]
        if any(len(key) != 3 for key in keys):
            raise ValueError("Tile keys must be Z/X/Y")
        report = inspect(args.mbtiles, keys or None, args.max_tiles, args.max_tile_bytes)
        rendered = json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
        if args.output:
            args.output.write_text(rendered, encoding="utf-8")
        else:
            sys.stdout.write(rendered)
        return 0
    except (OSError, sqlite3.Error, ValueError, DecodeError) as exc:
        parser.exit(2, f"inspect_mbtiles: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
