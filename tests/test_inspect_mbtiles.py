"""Synthetic MVT fixtures verify decoding and MBTiles TMS row handling."""

import gzip
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from inspect_mbtiles import DecodeError, decode_tile, inspect  # noqa: E402


def vi(value):
    out = bytearray()
    while value > 127:
        out.append((value & 127) | 128)
        value >>= 7
    out.append(value)
    return bytes(out)


def field(number, wire, value):
    return vi((number << 3) | wire) + (vi(len(value)) + value if wire == 2 else vi(value))


def value_string(value):
    return field(1, 2, value.encode())


def fixture_tile():
    # One line crossing the tile boundary and one point without a type.
    line = field(1, 0, 7) + field(2, 2, vi(0) + vi(0) + vi(1) + vi(1))
    line += field(3, 0, 2) + field(4, 2, b"".join(map(vi, [9, 0, 0, 10, 4, 4])))
    point = field(3, 0, 1) + field(4, 2, b"".join(map(vi, [9, 2, 2])))
    layer = field(1, 2, b"roads") + field(2, 2, line) + field(2, 2, point)
    layer += field(3, 2, b"type") + field(3, 2, b"name")
    layer += field(4, 2, value_string("Motorway")) + field(4, 2, value_string("Example Road"))
    layer += field(5, 0, 4096) + field(15, 0, 2)
    return field(3, 2, layer)


class InspectTests(unittest.TestCase):
    def test_decodes_layers_properties_and_geometry(self):
        layer = decode_tile(fixture_tile())[0]
        self.assertEqual(layer["name"], "roads")
        self.assertEqual(layer["extent"], 4096)
        self.assertEqual(layer["features"][0]["properties"], {"type": "Motorway", "name": "Example Road"})
        self.assertEqual(layer["features"][0]["geometry"], "LineString")
        self.assertTrue(layer["features"][0]["boundary_contact"])

    def test_tms_selection_gzip_and_absence_counts(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fixture.mbtiles"
            with sqlite3.connect(path) as db:
                db.execute("CREATE TABLE metadata (name TEXT, value TEXT)")
                db.execute("CREATE TABLE tiles (zoom_level INTEGER, tile_column INTEGER, tile_row INTEGER, tile_data BLOB)")
                db.execute("INSERT INTO metadata VALUES ('format', 'pbf')")
                # XYZ 2/1/2 is TMS row 1.
                db.execute("INSERT INTO tiles VALUES (2, 1, 1, ?)", (gzip.compress(fixture_tile()),))
            report = inspect(path, [(2, 1, 2)])
            self.assertEqual(report["tiles"][0]["xyz"], [2, 1, 2])
            self.assertEqual(report["tiles"][0]["encoding"], "gzip")
            self.assertEqual(report["layers"]["roads"]["properties"]["type"]["absent"], 1)
            self.assertEqual(report["layers"]["roads"]["classification_values"]["type"], {"Motorway": 1})
            self.assertEqual(report["native_zoom_range"], [2, 2])

    def test_bad_tag_index_rejected(self):
        feature = field(2, 2, vi(9) + vi(0)) + field(3, 0, 1)
        layer = field(1, 2, b"x") + field(2, 2, feature) + field(5, 0, 4096)
        with self.assertRaises(DecodeError):
            decode_tile(field(3, 2, layer))


if __name__ == "__main__":
    unittest.main()
