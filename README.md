# Map Translator

## Objective

Establish semantic and geometric equivalence between heterogeneous vector-map datasets, initially **OS Open Zoomstack** and the **OpenMapTiles schema used by OpenFreeMap**, then build reusable translators so MapLibre `style.json` designs can consume alternative datasets with minimal cartographic changes.

The aim is dataset-independent cartography: reuse a style while changing the underlying tile provider. Initial validation will use publicly available datasets and representative geographical samples within their shared coverage. Potential consumers include MapLibre applications and tile services, with GIS integration as an optional interoperability test. The project is independent of any specific deployment, site or end-use application.

**Status:** Phase 1 specification and bounded OS MVT inventory are available. The first Phase 2 implementation slice adds reproducible style audits, a complete decision review, executable research rules, and synthetic bounded conversion/matching tests. Real-data rendering and semantic compatibility have not yet been proven.

## Approach

1. **Phase 1 — discovery and specification.** Pin the real upstream OS MVT schema, OpenMapTiles implementation and OpenFreeMap styles; inspect style expressions, source attribute coverage, zoom rules, licensing and actual sample tiles. Develop a documented, machine-readable candidate crosswalk and Phase 2 test plan. See [detailed Phase 1 proposal](docs/phase-1-proposal.md).
2. **Phase 2 — cartographic equivalence and targeted validation.** Audit original OS styles against the OpenFreeMap style contract, refine candidate rules by applicability and visual importance, run a bounded translation/render proof of concept, and spatially match only the remaining material semantic uncertainties. Keep illustrative depiction separate from genuine geographical attributes. See the [revised Phase 2 design](docs/phase-2-matching-design.md).
3. **Phase 3 — repeatable translator.** Implement the production-quality OS MVT to OpenMapTiles-shaped translation pipeline using Phase 2 evidence-backed rules; validate unchanged styles with only source/attribution/resource configuration changes where feasible and report explicit limitations. National conversion remains optional.
4. **Phase 4 — integration and regression.** Test multiple styles, zooms and areas; evaluate serving through Martin as vectors and rendered raster tiles, including optional desktop GIS integration.
5. **Phase 5 — optional enrichment/scale.** Incorporate OS OpenMap Local and other licensed sources, with database joins and topology work only where justified; consider national processing afterwards.

## Key principles

- Target the **actual style contract**, not just similarly named features or visually similar output.
- Separate structural, semantic, cartographic and zoom/coverage compatibility.
- Never invent missing geographical attributes; record absent, ambiguous and enrichment-only mappings explicitly.
- Maintain provenance, source version, evidence, confidence and known losses for every mapping.
- Keep transformation rules declarative and reusable across styles.
- Prefer small, reproducible test areas selected for dataset coverage and feature diversity before any large-scale ETL.
- Keep OS attribution, style/asset licensing and OSM/ODbL considerations distinct.
- Preserve the original source files and do not commit bulk third-party data.

## Architectures to evaluate

**A. Rewrite style expressions** to target original OS tiles directly: light deployment but style-specific and unable to create missing fields or features.

**B. Decode/reclassify/re-encode OS MVT** into OpenMapTiles-named layers and properties: provisional preferred prototype because the same output can serve many existing OpenMapTiles styles.

**C. Build a database-backed unified tile source** (PostGIS + Martin or equivalent): best for joins, topology and enriching missing classes, but more operational complexity.

The architecture decision will be based on Phase 1 evidence; simple relabelling cannot solve source generalisation, missing features or labels that depend on unavailable data.

## Phase 1 deliverable

An evidence-backed mapping specification, style dependency audit, licensing register, source/sample manifest, technical architecture decision, and repeatable design for Phase 2 cartographic and spatial validation. Phase 1 is **not** a production translator.

Read the full [Phase 1 proposal](docs/phase-1-proposal.md).

Current Phase 1 outputs: [findings and evidence gates](docs/phase-1-findings.md), [pinned sources and licences](research/sources.yml), [style dependency audit](research/style-audit.md), [candidate crosswalk](research/crosswalk.csv), [sample manifest](samples/manifest.yml), [Phase 2 matching design](docs/phase-2-matching-design.md) and [architecture decision](docs/architecture-decision.md). Phase 2 implementation results and remaining blockers are recorded in [Phase 2 findings](docs/phase-2-findings.md). The original crosswalk remains provisional evidence; revised decisions preserve its IDs and references.

## Public repository policy

Keep examples and test fixtures generic, reproducible and selected for technical coverage. Do not include personal or client information, external project identifiers, private paths, credentials or application-specific context. See [repository contribution instructions](AGENTS.md).

## Upstream references

- [OS Open Zoomstack technical specification](https://docs.os.uk/os-downloads/products/maps-and-imagery-portfolio/os-open-zoomstack/os-open-zoomstack-technical-specification)
- [OS vector-tile schema](https://docs.os.uk/os-downloads/products/maps-and-imagery-portfolio/os-open-zoomstack/os-open-zoomstack-technical-specification/vector-tiles-schema)
- [OS official styles](https://github.com/OrdnanceSurvey/OS-Open-Zoomstack-Stylesheets)
- [OpenMapTiles schema](https://openmaptiles.org/docs/schema/)
- [OpenMapTiles implementation](https://github.com/openmaptiles/openmaptiles)
- [OpenFreeMap and linked resources](https://openfreemap.org/)
- [OpenFreeMap styles](https://github.com/hyperknot/openfreemap-styles)
