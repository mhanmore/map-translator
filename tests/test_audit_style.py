"""Fixtures for nested MapLibre expressions and legacy filters."""

import unittest

from scripts.audit_style import audit


class AuditStyleTests(unittest.TestCase):
    def test_nested_expressions_and_conditional_domains(self):
        style = {"version": 8, "sources": {"map": {"type": "vector", "url": "https://example.test/tiles"}},
                 "layers": [{
                     "id": "roads", "type": "symbol", "source": "map", "source-layer": "transportation_name",
                     "filter": ["all", ["match", ["get", "class"], ["primary", "secondary"], True, False],
                                ["has", "name"]],
                     "layout": {"text-field": ["let", "local", ["get", "name"],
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

    def test_dynamic_get_is_reported(self):
        style = {"layers": [{"id": "x", "type": "circle", "paint": {
            "circle-radius": ["get", ["concat", "name_", ["get", "language"]]]}}]}
        refs = audit(style, "test", "https://example.test/style.json")["layers"][0]["property_references"]
        self.assertTrue(any(r["field"] is None and r["dynamic"] for r in refs))
        self.assertTrue(any(r["field"] == "language" for r in refs))


if __name__ == "__main__":
    unittest.main()
