"""Synthetic fixtures for MapLibre style dependencies."""

import unittest

from scripts.audit_style import audit


class AuditStyleTests(unittest.TestCase):
    def test_nested_expressions_and_conditional_domains(self):
        style = {"version": 8, "sources": {"map": {"type": "vector", "url": "https://example.test/tiles"}},
                 "layers": [{
                     "id": "roads", "type": "symbol", "source": "map", "source-layer": "transportation_name",
                     "filter": ["all", ["match", ["get", "class"], ["primary", "secondary"], True, False],
                                ["has", "name"], ["==", ["geometry-type"], "LineString"]],
                     "layout": {"symbol-placement": "line",
                                "text-field": ["let", "local", ["get", "name"],
                                               ["coalesce", ["var", "local"], ["concat", "{ref}", ["get", "name_en"]]]],
                                "symbol-sort-key": ["case", [">", ["get", "rank"], 3], 1, 0]},
                     "paint": {"text-color": ["case", ["==", ["get", "brunnel"], "tunnel"], "#aaa", "#333"]},
                 }]}
        report = audit(style, "test", "https://example.test/style.json")
        layer = report["layers"][0]
        refs = {(r["field"], r["operator"], r["impact"]) for r in layer["property_references"]}
        self.assertIn(("class", "get", "visibility"), refs)
        self.assertIn(("name", "legacy_has", "visibility"), refs)
        self.assertIn(("ref", "property_token", "label_content"), refs)
        self.assertIn(("rank", "get", "sort_order"), refs)
        self.assertIn(("brunnel", "get", "appearance"), refs)
        self.assertEqual(set(layer["literal_domains"]["class"]), {"primary", "secondary"})
        self.assertEqual(layer["literal_domains"]["brunnel"], ["tunnel"])
        self.assertEqual(layer["layout"], style["layers"][0]["layout"])
        self.assertEqual(layer["paint"], style["layers"][0]["paint"])
        self.assertEqual(layer["geometry_references"][0]["operator"], "geometry-type")
        self.assertFalse(layer["unsupported_expressions"])

    def test_nested_legacy_filter_and_literal(self):
        style = {"layers": [{"id": "x", "type": "fill", "source": "map", "source-layer": "landuse",
                             "filter": ["all", ["in", "class", "residential", "commercial"], ["==", "$type", "Polygon"]],
                             "paint": {"fill-color": ["literal", ["get", "not_a_reference"]]}}]}
        report = audit(style, "test", "https://example.test/style.json")
        layer = report["layers"][0]
        self.assertEqual(set(report["source_layer_requirements"]["landuse"]["fields"]), {"class"})
        self.assertEqual(set(layer["literal_domains"]["class"]), {"commercial", "residential"})
        self.assertNotIn("not_a_reference", str(layer["property_references"]))
        self.assertEqual(layer["geometry_references"], [
            {"field": "$type", "operator": "legacy_==", "path": "/filter/filter/2",
             "impact": "visibility", "dynamic": False},
        ])

    def test_dynamic_get_is_reported(self):
        style = {"layers": [{"id": "x", "type": "circle", "paint": {
            "circle-radius": ["get", ["concat", "name_", ["get", "language"]]]}}]}
        refs = audit(style, "test", "https://example.test/style.json")["layers"][0]["property_references"]
        self.assertTrue(any(r["field"] is None and r["dynamic"] for r in refs))
        self.assertTrue(any(r["field"] == "language" for r in refs))

    def test_native_road_levels_and_casing_order(self):
        layers = []
        predicates = [
            ["all", ["==", ["get", "level"], 0], ["match", ["get", "type"], ["Local"], True, False]],
            ["all", ["match", ["get", "level"], [1], True, False], ["match", ["get", "type"], ["Local"], True, False]],
            ["all", ["match", ["get", "level"], [2], True, False], ["match", ["get", "type"], ["Local"], True, False]],
        ]
        for level, predicate in enumerate(predicates):
            for suffix in (" Casing", ""):
                layers.append({"id": f"Road {level} Local{suffix}", "type": "line", "source": "map",
                               "source-layer": "roads", "filter": predicate})
        guided_busway = ["all", ["==", ["get", "level"], 0], ["==", ["get", "type"], "Guided Busway"]]
        layers.extend([
            {"id": "Road 2 Local Inner", "type": "line", "source": "map",
             "source-layer": "roads", "filter": predicates[1]},
            {"id": "Road 0 Local Centreline", "type": "line", "source": "other",
             "source-layer": "roads", "filter": predicates[0]},
            {"id": "Guided Busway Casing", "type": "line", "source": "map",
             "source-layer": "roads", "filter": guided_busway},
            {"id": "Guided Busway Centreline", "type": "line", "source": "map",
             "source-layer": "roads", "filter": guided_busway},
            {"id": "Late casing", "type": "line", "source": "map", "source-layer": "roads"},
        ])
        layers.insert(0, {"id": "Late", "type": "line", "source": "map", "source-layer": "roads"})
        report = audit({"layers": layers}, "test", "https://example.test/style.json")
        self.assertEqual([layer["order"] for layer in report["layers"]], list(range(len(layers))))
        self.assertEqual([layer["id"] for layer in report["layers"]], [layer["id"] for layer in layers])
        for level, layer in enumerate(report["layers"][1:7:2]):
            self.assertEqual(layer["filter"], predicates[level])
            self.assertEqual(layer["literal_domains"], {"level": [level], "type": ["Local"]})
        self.assertEqual(report["line_casing_pairs"], [
            {"casing_layer": "Road 0 Local Casing", "inner_layer": "Road 0 Local"},
            {"casing_layer": "Road 1 Local Casing", "inner_layer": "Road 1 Local"},
            {"casing_layer": "Road 2 Local Casing", "inner_layer": "Road 2 Local"},
            {"casing_layer": "Guided Busway Casing", "inner_layer": "Guided Busway Centreline"},
        ])

    def test_building_extrusion_is_a_zoom_expression_without_feature_height(self):
        zoom_height = ["interpolate", ["linear"], ["zoom"], 14, 0, 15, 8]
        style = {"layers": [{
            "id": "buildings 3D", "type": "fill-extrusion", "source": "map", "source-layer": "buildings",
            "minzoom": 14,
            "paint": {"fill-extrusion-height": zoom_height, "fill-extrusion-color": "#eeeeee"},
        }]}
        report = audit(style, "test", "https://example.test/style.json")
        layer = report["layers"][0]
        self.assertEqual(layer["minzoom"], 14)
        self.assertEqual(layer["property_references"], [])
        self.assertEqual(layer["zoom_expressions"], [
            {"path": "/paint/fill-extrusion-height", "expression": zoom_height},
        ])
        self.assertEqual(report["source_layer_requirements"]["buildings"]["fields"], [])

    def test_legacy_and_nested_zoom_dependencies(self):
        camera = {"stops": [[5, 1], [10, 4]]}
        composite = {"property": "class", "stops": [[{"zoom": 5, "value": "local"}, 1]]}
        feature = {"property": "rank", "stops": [[1, 0.4], [10, 0.8]]}
        zoom_nested = ["let", "size", ["step", ["zoom"], 1, 10, 2], ["var", "size"]]
        style = {"layers": [{
            "id": "x", "type": "line", "paint": {
                "line-width": camera, "line-gap-width": composite, "line-opacity": feature,
                "line-offset": zoom_nested, "line-dasharray": ["literal", ["zoom"]],
            },
        }]}
        layer = audit(style, "test", "https://example.test/style.json")["layers"][0]
        self.assertEqual(layer["zoom_expressions"], [
            {"path": "/paint/line-width", "expression": camera},
            {"path": "/paint/line-gap-width", "expression": composite},
            {"path": "/paint/line-offset", "expression": zoom_nested},
        ])


if __name__ == "__main__":
    unittest.main()
