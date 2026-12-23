"""Exercise the strict translator with in-memory synthetic vector tiles."""

import gzip
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from inspect_mbtiles import DecodeError, decode_tile, fields, xyz_bounds  # noqa: E402
from test_inspect_mbtiles import field, value_string, vi  # noqa: E402
from translate_mvt import MAX_TILES, translate_mbtiles, translate_tile  # noqa: E402


# The polygon uses a buffered vertex beyond the tile edge and a valid closing command.
POLYGON_COMMANDS = bytes([9, 1, 0, 26, 10, 0, 0, 10, 9, 0, 15])
# The point's MoveTo command has a non-canonical varint representation.
POINT_COMMANDS = bytes([137, 0, 2, 4])


def native_layer(name, features, extent=4096):
    keys, values = {}, {}
    out = bytearray(field(1, 2, name.encode()))
    for fid, geometry, commands, properties in features:
        raw = field(1, 0, fid) if fid is not None else b""
        tags = bytearray()
        for key, value in properties.items():
            encoded = value_string(value) if isinstance(value, str) else field(5, 0, value)
            tags.extend(vi(keys.setdefault(key, len(keys))))
            tags.extend(vi(values.setdefault(encoded, len(values))))
        if tags:
            raw += field(2, 2, bytes(tags))
        raw += field(3, 0, geometry)
        raw += b"".join(field(4, 2, chunk) for chunk in commands)
        out.extend(field(2, 2, raw))
    out.extend(b"".join(field(3, 2, key.encode()) for key in keys))
    out.extend(b"".join(field(4, 2, value) for value in values))
    out.extend(field(5, 0, extent) + field(15, 0, 2))
    return field(3, 2, bytes(out))


def polygon(fid=None, **properties):
    return fid, 3, [POLYGON_COMMANDS], properties


def point(fid=None, **properties):
    return fid, 1, [POINT_COMMANDS], properties


def make_source(path, rows, with_attribution=True):
    with sqlite3.connect(path) as db:
        db.execute("CREATE TABLE metadata (name TEXT, value TEXT)")
        db.execute("CREATE TABLE tiles (zoom_level INTEGER, tile_column INTEGER, tile_row INTEGER, tile_data BLOB)")
        db.execute("INSERT INTO metadata VALUES ('format', 'pbf')")
        if with_attribution:
            db.execute("INSERT INTO metadata VALUES ('attribution', 'Synthetic source')")
        db.executemany("INSERT INTO tiles VALUES (?, ?, ?, ?)", rows)


class TranslateTileTests(unittest.TestCase):
    def test_strict_rules_keep_only_supported_facts(self):
        raw = b"".join((
            native_layer("sea", [polygon(0, depth=20)]),
            native_layer("surfacewater", [polygon(0, brunnel="tunnel"), point(1)]),
            native_layer("woodland", [polygon(subclass="deciduous")]),
            native_layer("buildings", [polygon(2**64 - 1, uuid="synthetic", render_height=12)], extent=8192),
            native_layer("airports", [point(2, name="Example Aerodrome", iata="AAA")]),
            native_layer("names", [
                point(3, type="City", name1="Example City", name2="Alternate City", capital=2),
                point(4, type="Town", name1="Example Town", rank=3),
                point(5, type="Village", name1="Example Village"),
                point(6, type="Country", name1="Example Country"),
                point(7, type="Water", name1="Example Water"),
                point(8, type="Capital", name1="Example Capital"),
                point(9, type="City", name1=12),
                point(10, type="City", name1=" "),
                point(11, name1="Example Untyped"),
            ]),
            native_layer("roads", [point(12, type="Motorway")]),
        ))
        output, report = translate_tile(raw)
        layers = {layer["name"]: layer for layer in decode_tile(output)}
        self.assertEqual(list(layers), ["aerodrome_label", "building", "landcover", "place", "water", "water_name"])
        names = [feature["properties"] for feature in layers["place"]["features"]]
        self.assertEqual(names, [
            {"class": "city", "name": "Example City"},
            {"class": "town", "name": "Example Town"},
            {"class": "village", "name": "Example Village"},
            {"class": "country", "name": "Example Country"},
        ])
        self.assertEqual(layers["aerodrome_label"]["features"][0]["properties"], {"name": "Example Aerodrome"})
        self.assertEqual(layers["water_name"]["features"][0]["properties"], {"name": "Example Water"})
        self.assertEqual(layers["landcover"]["features"][0]["properties"], {"class": "wood"})
        self.assertIsNone(layers["landcover"]["features"][0]["id"])
        self.assertEqual(layers["building"]["extent"], 8192)
        building = layers["building"]["features"][0]
        self.assertEqual(building["properties"], {})
        self.assertEqual(building["id"], 2**64 - 1)
        self.assertTrue(building["boundary_contact"])
        self.assertEqual([feature["properties"] for feature in layers["water"]["features"]], [{}, {}])
        self.assertEqual([feature["id"] for feature in layers["water"]["features"]], [0, None])
        self.assertEqual(report["source_feature_counts"]["names"], 9)
        self.assertEqual(report["rule_counts"]["named_water"], 1)
        self.assertEqual(report["target_feature_counts"]["place"], 4)
        self.assertEqual(report["id_collisions"], {"water": 1})
        self.assertEqual(report["omissions"], {
            "surfacewater": {"unsupported_geometry": 1}, "roads": {"unsupported_layer": 1},
            "names": {"unsupported_or_missing_category": 2, "missing_or_invalid_name": 2},
        })
        self.assertEqual(report["provenance"]["water"], [
            {"source_layer": "sea", "source_feature_index": 0, "source_id": "0",
             "id_preserved": True, "rule": "sea_polygon"},
            {"source_layer": "surfacewater", "source_feature_index": 0, "source_id": "0",
             "id_preserved": False, "rule": "surfacewater_polygon"},
        ])
        self.assertEqual(report["provenance"]["building"][0]["source_id"], str(2**64 - 1))
        self.assertEqual(translate_tile(raw), (output, report))

    def test_geometry_bytes_extent_and_empty_geometry(self):
        chunks = [POINT_COMMANDS[:2], POINT_COMMANDS[2:]]
        raw = native_layer("names", [(0, 1, chunks, {"type": "Water", "name1": "Named Water"}),
                                      (1, 1, [], {"type": "Water", "name1": "Empty Point"})], 8192)
        translated, report = translate_tile(raw)
        layer = next(fields(translated))[2]
        feature = next(value for number, _, value in fields(layer) if number == 2)
        self.assertEqual([value for number, _, value in fields(feature) if number == 4], chunks)
        self.assertEqual(report["target_extents"], {"water_name": 8192})
        self.assertEqual(report["omissions"], {"names": {"missing_geometry": 1}})

    def test_conflicting_extents_are_reported_without_rescaling(self):
        raw = native_layer("sea", [polygon(1)], extent=8192)
        raw += native_layer("surfacewater", [polygon(2)], extent=4096)
        translated, report = translate_tile(raw)
        self.assertEqual(decode_tile(translated)[0]["extent"], 8192)
        self.assertEqual(report["target_feature_counts"], {"water": 1})
        self.assertEqual(report["omissions"], {"surfacewater": {"extent_conflict": 1}})


class TranslateMBTilesTests(unittest.TestCase):
    def test_cli_writes_repeatable_tiles_metrics_and_metadata(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            source, output, repeat = (base / name for name in ("source #.mbtiles", "output.mbtiles", "repeat.mbtiles"))
            raw = native_layer("woodland", [polygon(4)])
            make_source(source, [(2, 1, 1, gzip.compress(raw)), (4, 4, 8, zlib.compress(raw)), (5, 1, 1, raw)])
            original = source.read_bytes()
            result = subprocess.run([
                sys.executable, str(Path(__file__).resolve().parents[1] / "scripts" / "translate_mvt.py"),
                str(source), str(output), "--tile", "4/4/7", "--tile", "2/1/2", "--tile", "4/8/9",
            ], check=True, capture_output=True, text=True)
            report = json.loads(result.stdout)
            repeat_report = translate_mbtiles(source, repeat, [(4, 8, 9), (4, 4, 7), (2, 1, 2)])
            self.assertEqual(report, repeat_report)
            self.assertEqual(output.read_bytes(), repeat.read_bytes())
            self.assertEqual(source.read_bytes(), original)
            self.assertEqual(report["profile"], "strict")
            self.assertEqual(report["missing_xyz"], [[4, 8, 9]])
            self.assertEqual([tile["xyz"] for tile in report["tiles"]], [[2, 1, 2], [4, 4, 7]])
            self.assertEqual([tile["source_encoding"] for tile in report["tiles"]], ["gzip", "zlib"])
            with sqlite3.connect(output) as db:
                metadata = dict(db.execute("SELECT name, value FROM metadata"))
                rows = db.execute("SELECT * FROM tiles ORDER BY zoom_level").fetchall()
            self.assertEqual([row[:3] for row in rows], [(2, 1, 1), (4, 4, 8)])
            self.assertEqual(rows[0][3], rows[1][3])
            self.assertEqual(decode_tile(gzip.decompress(rows[0][3]))[0]["name"], "landcover")
            self.assertIn("Synthetic source", metadata["attribution"])
            self.assertIn("OpenMapTiles schema", metadata["attribution"])
            self.assertEqual((metadata["minzoom"], metadata["maxzoom"]), ("2", "4"))
            self.assertEqual(list(map(float, metadata["bounds"].split(","))),
                             xyz_bounds(2, 1, 2)[:3] + [xyz_bounds(4, 4, 7)[3]])
            self.assertEqual(json.loads(metadata["json"])["vector_layers"], [
                {"id": "landcover", "fields": {"class": "String"}, "minzoom": 2, "maxzoom": 4},
            ])

    def test_limits_missing_attribution_and_decode_failure_leave_no_output(self):
        with tempfile.TemporaryDirectory() as directory:
            source, output = (Path(directory) / name for name in ("source.mbtiles", "output.mbtiles"))
            make_source(source, [(2, 1, 1, b"\x1a\xff"), (2, 1, 2, native_layer("buildings", [polygon()]))],
                        with_attribution=False)
            with self.assertRaisesRegex(ValueError, "between 1 and"):
                translate_mbtiles(source, output, [(2, 1, 2)] * (MAX_TILES + 1))
            with self.assertRaisesRegex(ValueError, "Invalid native XYZ"):
                translate_mbtiles(source, output, [(15, 0, 0)])
            with self.assertRaisesRegex(ValueError, "Duplicate XYZ"):
                translate_mbtiles(source, output, [(2, 1, 2), (2, 1, 2)])
            with self.assertRaisesRegex(ValueError, "source release attribution"):
                translate_mbtiles(source, output, [(2, 1, 1)])
            with self.assertRaisesRegex(ValueError, "None of the selected"):
                translate_mbtiles(source, output, [(2, 2, 2)], "Synthetic source")
            with self.assertRaisesRegex(DecodeError, "Cannot translate 2/1/2"):
                translate_mbtiles(source, output, [(2, 1, 1), (2, 1, 2)], "Synthetic source")
            self.assertFalse(output.exists())
            output.write_bytes(b"existing output")
            with self.assertRaises(FileExistsError):
                translate_mbtiles(source, output, [(2, 1, 1)], "Synthetic source")
            self.assertEqual(output.read_bytes(), b"existing output")

    def test_compressed_and_decoded_tile_sizes_are_bounded(self):
        with tempfile.TemporaryDirectory() as directory:
            source, output = (Path(directory) / name for name in ("source.mbtiles", "output.mbtiles"))
            oversized = b"\x00" * 256
            make_source(source, [(2, 1, 1, oversized), (2, 1, 2, gzip.compress(oversized))])
            with patch("translate_mvt.MAX_TILE_BYTES", 128):
                with self.assertRaisesRegex(DecodeError, "compressed byte limit exceeded at 2/1/2"):
                    translate_mbtiles(source, output, [(2, 1, 2)])
                with self.assertRaisesRegex(DecodeError, "Cannot translate 2/1/1: Tile exceeds decoded byte limit"):
                    translate_mbtiles(source, output, [(2, 1, 1)])
            self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
