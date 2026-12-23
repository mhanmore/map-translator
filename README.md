# Map Translator

## Objective

Establish semantic and geometric equivalence between heterogeneous vector-map datasets, initially **OS Open Zoomstack** and the **OpenMapTiles schema used by OpenFreeMap**, then build reusable translators so MapLibre `style.json` designs can consume alternative datasets with minimal cartographic changes.

The immediate application is a professional, restrained GB basemap for MapLibre, Martin-rendered raster tiles and QGIS analysis. The wider ambition is dataset-independent cartography: reuse an existing style while changing the underlying tile provider.

**Status:** planning. Neither compatibility nor conversion has yet been proven.

## Approach

1. **Phase 1 — discovery and specification.** Pin the real upstream OS MVT schema, OpenMapTiles implementation and OpenFreeMap styles; inspect style expressions, source attribute coverage, zoom rules, licensing and actual sample tiles. Develop a documented, machine-readable candidate crosswalk and Phase 2 test plan. See [detailed Phase 1 proposal](docs/phase-1-proposal.md).
2. **Phase 2 — empirical cross-matching.** Spatially compare corresponding features across representative GB locations, separating positional correspondence from semantic classification agreement. Test uncertain mappings and record counterexamples.
3. **Phase 3 — prototype translation.** Transform OS MVT tiles to an OpenMapTiles-compatible tile source using declarative mapping rules; validate a genuine OpenFreeMap style with only source/attribution/resource configuration changes.
4. **Phase 4 — integration and regression.** Test multiple styles, zooms and areas; evaluate serving through Martin as vectors and rendered raster tiles, including QGIS.
5. **Phase 5 — optional enrichment/scale.** Incorporate OS OpenMap Local and other licensed sources, with database joins and topology work only where justified; consider national processing afterwards.

## Key principles

- Target the **actual style contract**, not just similarly named features or visually similar output.
- Separate structural, semantic, cartographic and zoom/coverage compatibility.
- Never invent missing geographical attributes; record absent, ambiguous and enrichment-only mappings explicitly.
- Maintain provenance, source version, evidence, confidence and known losses for every mapping.
- Keep transformation rules declarative and reusable across styles.
- Prefer small, reproducible GB test areas before any national ETL.
- Keep OS attribution, style/asset licensing and OSM/ODbL considerations distinct.
- Preserve the original source files and do not commit bulk third-party data.

## Architectures to evaluate

**A. Rewrite style expressions** to target original OS tiles directly: light deployment but style-specific and unable to create missing fields or features.

**B. Decode/reclassify/re-encode OS MVT** into OpenMapTiles-named layers and properties: provisional preferred prototype because the same output can serve many existing OpenMapTiles styles.

**C. Build a database-backed unified tile source** (PostGIS + Martin or equivalent): best for joins, topology and enriching missing classes, but more operational complexity.

The final decision belongs to Phase 1 evidence; simple relabelling cannot solve source generalisation, missing features or labels that depend on unavailable data.

## Phase 1 deliverable

An evidence-backed mapping specification, style dependency audit, licensing register, source/sample manifest, technical architecture decision, and repeatable design for Phase 2 spatial matching. Phase 1 is **not** a production translator.

Read the full [Phase 1 proposal](docs/phase-1-proposal.md).

## Upstream references

- [OS Open Zoomstack technical specification](https://docs.os.uk/os-downloads/products/maps-and-imagery-portfolio/os-open-zoomstack/os-open-zoomstack-technical-specification)
- [OS vector-tile schema](https://docs.os.uk/os-downloads/products/maps-and-imagery-portfolio/os-open-zoomstack/os-open-zoomstack-technical-specification/vector-tiles-schema)
- [OS official styles](https://github.com/OrdnanceSurvey/OS-Open-Zoomstack-Stylesheets)
- [OpenMapTiles schema](https://openmaptiles.org/docs/schema/)
- [OpenMapTiles implementation](https://github.com/openmaptiles/openmaptiles)
- [OpenFreeMap and linked resources](https://openfreemap.org/)
- [OpenFreeMap styles](https://github.com/hyperknot/openfreemap-styles)
