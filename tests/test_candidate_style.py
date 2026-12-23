import json
import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def load_styles():
    style = json.loads((ROOT / "styles/os-candidate-coverage.json").read_text())
    html = (ROOT / "styles/os-candidate-coverage.html").read_text()
    match = re.search(
        r'<script id="style-data" type="application/json">(.*?)</script>',
        html,
        re.DOTALL,
    )
    if not match:
        raise AssertionError("embedded candidate style not found")
    return style, json.loads(match.group(1))


class CandidateStyleOrderTests(unittest.TestCase):
    def test_html_offers_all_folder_styles_and_preserves_source_configuration(self):
        html = (ROOT / "styles/os-candidate-coverage.html").read_text()
        self.assertIn('<option value="os-candidate-coverage.json">', html)
        self.assertIn('<option value="OS-liberty.json">', html)
        self.assertIn("await fetch(requested)", html)
        self.assertIn("next.sources.zoomstack=JSON.parse(JSON.stringify(zoomstackSource))", html)

    def test_html_can_compare_native_liberty_with_a_synchronised_viewport(self):
        html = (ROOT / "styles/os-candidate-coverage.html").read_text()
        self.assertIn('type="checkbox" id="compare"', html)
        self.assertIn('id="comparison-map"', html)
        self.assertIn("style:'https://tiles.openfreemap.org/styles/liberty'", html)
        self.assertIn("function synchroniseMaps(source,target)", html)
        self.assertIn("map.on('move',()=>synchroniseMaps(map,comparisonMap))", html)
        self.assertIn("comparisonMap.on('move',()=>synchroniseMaps(comparisonMap,map))", html)

    def test_surface_water_sits_above_ordinary_geometry(self):
        for style in load_styles():
            order = {layer["id"]: index for index, layer in enumerate(style["layers"])}

            self.assertLess(order["sea"], order["woodland"])
            for layer_id in (
                "woodland",
                "public-parks",
                "cemeteries",
                "sports-grounds",
                "education-sites",
                "medical-sites",
                "buildings",
                "national-boundary",
                "rail",
                "road-motorway",
            ):
                self.assertLess(order[layer_id], order["surface-water"])

            self.assertLess(order["surface-water"], order["raised-road-levels"])
            self.assertLess(order["raised-road-levels"], order["road-names"])

    def test_raised_overlay_uses_level_without_claiming_bridge_semantics(self):
        for style in load_styles():
            layer = next(
                layer for layer in style["layers"] if layer["id"] == "raised-road-levels"
            )
            self.assertIn("level", json.dumps(layer["filter"]))
            self.assertIn(
                "does not classify the road as a bridge",
                layer["metadata"]["map-translator:note"],
            )


if __name__ == "__main__":
    unittest.main()
