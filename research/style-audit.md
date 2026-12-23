# OpenFreeMap style dependency audit

**Retrieved:** 2026-12-23. **Upstream revision:** [`006ea5796803ba2df4330888836cb0a8f17473b4`](https://github.com/hyperknot/openfreemap-styles/tree/006ea5796803ba2df4330888836cb0a8f17473b4). The audited files are the genuine upstream [Positron](https://github.com/hyperknot/openfreemap-styles/blob/006ea5796803ba2df4330888836cb0a8f17473b4/styles/positron/style.json) and [Liberty](https://github.com/hyperknot/openfreemap-styles/blob/006ea5796803ba2df4330888836cb0a8f17473b4/styles/liberty/style.json) styles. The repository [README](https://github.com/hyperknot/openfreemap-styles/blob/006ea5796803ba2df4330888836cb0a8f17473b4/README.md) describes Positron as a clean style with POIs removed and Liberty as an actively maintained contrasting variant. The complete machine-readable output is [`style-dependencies.json`](style-dependencies.json).

| Style | Layers | Vector source layers | Property references | Text layers | Icon layers |
| --- | ---: | ---: | ---: | ---: | ---: |
| Positron | 55 | 13 | 201 | 19 | 8 |
| Liberty | 111 | 14 | 338 | 23 | 14 |

Both styles use `openmaptiles` as a vector source with a TileJSON URL ending in `/planet`, and `ne2_shaded` as a raster source with `maxzoom: 6` and a 256-pixel tile size. The URLs contain an upstream deployment placeholder, `__TILEJSON_DOMAIN__`. Their glyph and sprite URLs use the same placeholder. A translated vector source would therefore require working TileJSON, glyph and sprite configuration. This audit reads style JSON only; it does not prove that referenced fields occur in every tile or that the remote service can be downloaded in bulk.

The union of style source layers is `aerodrome_label`, `aeroway`, `boundary`, `building`, `landcover`, `landuse`, `park`, `place`, `poi`, `transportation`, `transportation_name`, `water`, `water_name` and `waterway`. `poi` occurs only in Liberty. The styles do not use every canonical OpenMapTiles layer, including `housenumber` and `mountain_peak`. They therefore define a narrower immediate style contract than the full OpenMapTiles schema. The building extrusion in Liberty depends on `hide_3d`, `render_height` and `render_min_height`; these values must not be invented from geometry alone.

Filters depend heavily on `transportation.class` and `transportation.brunnel`. The observed literal class tests span `motorway`, `trunk`, `primary`, `secondary`, `tertiary`, `minor`, `service`, `track`, `path`, `rail`, `transit` and other values. `transportation_name` separately depends on `class`, `network`, `ref`, `ref_length` and multilingual name fields. The literal domains in the JSON record tested values, not the full upstream categorical domain. A matching source layer name alone would not satisfy these predicates.

The extractor walks nested expression arrays in filters, layout and paint, including `get`, `has`, `case`, `match`, `coalesce`, `let`, `var`, zoom expressions, geometry type, legacy filters and property tokens. Each property reference records its JSON path and whether it affects filter visibility, label content, sort order, symbol visibility or appearance. It also retains each layer's filter, zoom bounds, source, type, order, text expression and icon expression. Unknown expression operators with nested arrays are reported in `unsupported_expressions`; none were found in these two pinned files. The audit does not execute MapLibre expressions or determine whether particular tile features satisfy them. Branch conditions and literal values require empirical validation in later phases.

To reproduce, download the two pinned style JSON files outside this repository and run:

```sh
python3 scripts/audit_style.py \
  --style positron=PATH_TO_POSITRON_STYLE_JSON \
  --style liberty=PATH_TO_LIBERTY_STYLE_JSON \
  --upstream-base 'https://github.com/hyperknot/openfreemap-styles/blob/006ea5796803ba2df4330888836cb0a8f17473b4/styles' \
  --retrieved-date 2026-12-23 \
  --output research/style-dependencies.json
python3 -m unittest discover -s tests -p test_audit_style.py
```
