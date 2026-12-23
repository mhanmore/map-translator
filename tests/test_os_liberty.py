"""Regression checks for the native Zoomstack Liberty adaptation."""

import json
import unittest
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
STYLE_PATH = ROOT / "styles/OS-liberty.json"


def get_references(value):
    references = []
    if isinstance(value, dict):
        for child in value.values():
            references.extend(get_references(child))
    elif isinstance(value, list):
        if len(value) > 1 and value[0] in ("get", "has") and isinstance(value[1], str):
            references.append(value[1])
        for child in value:
            references.extend(get_references(child))
    return references


class OSLibertyStyleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.style = json.loads(STYLE_PATH.read_text())
        cls.layers = cls.style["layers"]
        cls.by_id = {layer["id"]: layer for layer in cls.layers}
        cls.order = {layer["id"]: index for index, layer in enumerate(cls.layers)}

    def test_native_source_and_unique_layer_contract(self):
        self.assertEqual(self.style["version"], 8)
        self.assertEqual(self.style["metadata"]["map-translator:profile"], "adapted_style")
        self.assertEqual(set(self.style["sources"]), {"zoomstack"})
        self.assertEqual(len(self.layers), 91)
        self.assertEqual(len(self.by_id), len(self.layers))

        observed_source_layers = {
            "airports", "boundaries", "buildings", "contours", "foreshore",
            "greenspaces", "names", "national_parks", "rail", "railwaystations",
            "roads", "sea", "sites", "surfacewater", "urban_areas", "waterlines",
            "woodland",
        }
        for layer in self.layers:
            if "source-layer" in layer:
                self.assertEqual(layer["source"], "zoomstack")
                self.assertIn(layer["source-layer"], observed_source_layers)
                self.assertIn("map-translator:correlation", layer["metadata"])

    def test_water_and_relative_road_order(self):
        self.assertLess(self.order["sea"], self.order["urban-areas"])
        self.assertLess(self.order["roads-0-motorway"], self.order["surface-water"])
        self.assertLess(self.order["surface-water"], self.order["roads-1-motorway-casing"])
        self.assertLess(self.order["roads-1-motorway"], self.order["roads-2-motorway-casing"])
        self.assertLess(self.order["roads-2-restricted"], self.order["major-road-names"])

        for level in range(3):
            level_layers = [layer for layer in self.layers if layer["id"].startswith(f"roads-{level}-")]
            casing_orders = [self.order[layer["id"]] for layer in level_layers if layer["id"].endswith("-casing")]
            inner_orders = [self.order[layer["id"]] for layer in level_layers if not layer["id"].endswith("-casing")]
            self.assertLess(max(casing_orders), min(inner_orders))

    def test_only_documented_native_fields_are_referenced(self):
        references = Counter(get_references(self.layers))
        self.assertEqual(set(references), {"level", "name", "name1", "number", "type"})
        for unsupported in ("brunnel", "class", "rank", "iata", "render_height", "render_min_height"):
            self.assertNotIn(unsupported, references)

    def test_nominal_extrusion_is_explicitly_illustrative(self):
        layer = self.by_id["buildings-illustrative-3d"]
        self.assertEqual(layer["metadata"]["map-translator:correlation"], "cartographic_approximation")
        self.assertEqual(layer["paint"]["fill-extrusion-base"], 0)
        self.assertEqual(
            layer["paint"]["fill-extrusion-height"],
            ["interpolate", ["linear"], ["zoom"], 14, 0, 15, 8],
        )

    def test_ambiguous_roads_do_not_claim_bridge_semantics(self):
        limitations = " ".join(self.style["metadata"]["map-translator:limitations"])
        self.assertIn("positive road levels are not bridge classifications", limitations)
        self.assertEqual(self.by_id["roads-0-motorway"]["metadata"]["map-translator:correlation"], "direct")
        self.assertEqual(self.by_id["roads-1-primary"]["metadata"]["map-translator:correlation"], "ambiguous")
        self.assertEqual(
            self.by_id["roads-2-guided-busway"]["metadata"]["map-translator:correlation"],
            "native_supplement",
        )


if __name__ == "__main__":
    unittest.main()
