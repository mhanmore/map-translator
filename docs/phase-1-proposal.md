# Phase 1 proposal — schema, style and evidence audit

**Status: proposed, not executed.**  
**Recommended reasoning effort:** High for semantic equivalence and design; Medium for deterministic inventory tooling; High or Extra High selectively for difficult ambiguity.  
**Boundary:** investigate, specify and test sample access; do not perform nationwide conversion.

## 1. Purpose and acceptance target

Determine the feasibility, losses and precise transformation requirements for making OS Open Zoomstack **vector tile MBTiles** satisfy the OpenMapTiles data contract actually exercised by current OpenFreeMap MapLibre styles. Produce sufficient evidence for a subsequent empirical spatial matching phase and an implementation prototype.

The desired end state is an OS-derived OpenMapTiles-compatible tile source that an existing style can consume **without editing its cartographic layer definitions**. The vector source URL, attribution and external glyph/sprite hosting may need configuration changes; any unsupported behaviour must be explicitly identified.

Four distinct tests of equivalence are required: (a) structural — source-layer names, geometry kinds, keys and types; (b) semantic — genuine correspondence between classifications; (c) cartographic — layer order, styling and text behaviour; (d) coverage — geography and zoom levels at which features exist. A nice-looking preview alone satisfies none of these reliably.

## 2. Research materials, version pinning and licences

Use authoritative sources and register exact URLs, revision/commit or release, retrieval date, evidence status and licence:

- OS Open Zoomstack technical specification and **MVT-specific** schema; OS says GPKG and vector tile layer counts are different, so do not equate the two.
- The actual OS Zoomstack MVT MBTiles release: metadata, zoom range, sample tile keys/types and geometry; record any dataset access barriers.
- OpenMapTiles published schema plus implementation layer YAML/SQL/mappings and version; distinguish published requirements from implementation details.
- The genuine upstream `hyperknot/openfreemap-styles` sources and selected real style JSON at pinned commits. Inspect source TileJSON/URLs, styles, fonts, sprites, raster sources and current licences.
- OS official Zoomstack styles, as reference for original cartographic intention only.
- OS Open Government Licence/current attribution, OpenMapTiles schema/code obligations, each chosen style/assets licence, OpenFreeMap service terms (especially offline/bulk access) and OSM/ODbL obligations if using OSM geographic data for matching. Distinguish licence on style code from licence on map data.

Write `research/sources.yml` identifying each source, exact ref, retrieval date, licence, access status and evidence link. Do not copy entire third-party repositories or large data files into this repository.

**Critical constraint:** Do not bulk-download OpenFreeMap-hosted tiles for comparison without respecting its publicly stated offline download constraints. Prefer a small compliant sample or a locally generated/licensed comparison dataset. Never assume that OGL and ODbL can be mixed without analysis.

## 3. Work package A — reproducible inventory tooling (Medium)

Build small read-only utilities, preferably Python 3.12+ with `sqlite3`, JSON, YAML and a suitable MVT decoding library. Avoid making Docker/PostGIS compulsory for this phase.

### A1. OS MVT inventory

For a deterministic, bounded manifest of OS tiles:
- Enumerate exact source-layer names, geometry types, feature counts by tile/zoom and observed property keys/types; retain source case.
- Extract enumerated classification values, observed frequencies, absent/null rates and anomalous value/type combinations.
- Record names, road references, railway attributes, bridge/tunnel/layer/order indicators, feature IDs and label-related keys where present.
- Record layer and classification availability by zoom and location, including intrinsic maxzoom versus client overzoom.
- Record MBTiles format/metadata, gzip status, TMS versus XYZ tile indexing, vector extent and geographic bounds.
- Flag clipped features and duplicated fragments at tile edges; do not infer source topology from isolated features.

Report documentation-only fields separately from fields actually observed in sample MVTs. If no OS MBTiles is accessible, create a working inspector with synthetic fixtures and explicitly mark empirical results unavailable.

### A2. OpenMapTiles inventory

For all target layers, including transportation, transportation_name, building, landuse, landcover, park, water, waterway, water_name, place, poi, boundary, aeroway, housenumber, mountain_peak and aerodrome_label:
- Enumerate exact layer names, geometry kinds, property keys/types, categorical domains and value meanings.
- Identify mandatory versus optional/conditional attributes; rank/ordering fields, multilingual naming and zoom bands.
- Identify properties computed in upstream SQL that may not be reconstructable from OS tile attributes.
- Record schema version and differences between actual selected styles and canonical OMT definitions.

Never assume every schema attribute is used by the target style or every style-referenced attribute exists on every OMT feature.

### A3. Style dependency extractor

Parse two contrasting genuine OpenFreeMap `style.json` files (initially light/positron-like and a more complex variant, pinned after inspection). Create an AST-aware report of:
- `sources`, `source-layer`, style layer IDs, rendering types, layer order, `minzoom`/`maxzoom`, visibility and zoom expressions.
- Every referenced property/value in `filter`, `layout` and `paint`, including nested `get`, `has`, `case`, `match`, `coalesce`, `let`/`var`, geometry type, legacy filters, property-token substitutions and dynamic/unsupported expressions.
- All conditional branches and their effect: essential to feature visibility, label content, sort order, geometry, or cosmetic appearance.
- Glyph URL, sprite URL, external image and raster dependencies, attribution and TileJSON assumptions.

Produce both machine-readable `research/style-dependencies.json` and a concise human-readable report. Include nested-expression unit fixtures; do not simply regex-match field names.

## 4. Work package B — evidence-backed semantic crosswalk (High)

Create one record per proposed candidate rule, including:

`rule_id, source_dataset, source_layer, source_geometry, source_field, source_value_or_predicate, target_layer, target_geometry, target_fields_and_values, zoom_scope, transformation, source_evidence, target_evidence, observed_evidence, confidence, lossiness, ambiguity, test_case, status, notes`.

Statuses: `candidate`, `accepted_for_testing`, `rejected`, `blocked_missing_data`. Evidence types: `documented`, `observed`, `inferred`, `unverified`. Confidence is not evidence.

Address feature families in order: (1) foundations, water, woodland, landcover and buildings; (2) highways/paths and road hierarchy; (3) rail/transport, bridges/tunnels/stacking; (4) labels, places, POIs and names; (5) gaps such as surface, access, building use/height, addresses and complex ranking.

For each consider:
- One-to-one, many-to-one, one-to-many and conditional mappings; target layer duplication where genuinely needed.
- Direct rename versus reclassification, property synthesis, geometry creation, topology-dependent aggregation or impossible mapping.
- String/number/Boolean types, absent versus null values, original `name`/`ref`, zoom-dependent generalisation and class-specific rank.
- Source classifications that do **not** correspond neatly to OpenMapTiles values.
- Missing source attributes that cannot responsibly be invented.
- Explicit counterexamples and semantic uncertainty — **never equate OS A/B/Minor roads to fixed OMT primary/secondary/tertiary values by name alone**.

Create `research/crosswalk.csv`, `research/omt-requirements.json`, `research/os-observations.json`, `research/gaps.md`, and `rules/draft-mappings.yml` (provisional, never labelled production-ready). Prioritise all *style-required* OMT combinations, not just schema entries that look familiar.

## 5. Work package C — spatial sampling / Phase 2 design (High)

Design 5–8 fixed geographical samples within the shared coverage of the source and comparison datasets (Great Britain for the initial OS dataset). Select them exclusively for technical representativeness, independently of any external application, site or proposal, covering dense urban transport, suburbs, rural roads/tracks, woodland and agricultural land, coast/foreshore, rail infrastructure, parks/POIs and at least one tile seam. Record WGS84 bounds, selection rationale, zoom/tile ranges, source releases and a modest download/byte budget. Include national/regional/street-scale zooms and distinguish source native zoom from overzoom.

Specify the Phase 2 algorithm in `docs/phase-2-matching-design.md`:

- Compare geometries in a suitable common projected CRS; handle tile clipping/buffering, seam duplicates and different generalisation.
- Points: nearest plausible matches with names/types; lines: overlap and distance plus segmentation/connectivity; polygons: overlap/IoU, boundary distance and containment.
- Use spatial indexing and category-aware candidate selection; avoid all-pairs comparisons.
- Output explicit `one-to-one`, `one-to-many`, `many-to-one`, `ambiguous`, `unmatched`, `rejected` statuses.
- Separate geometric agreement from semantic class agreement; record candidate denominators, precision/recall, coverage and uncertainty. Select tolerance parameters empirically for each feature family.
- Do not treat shared identifiers as ground truth where none are available; review ODbL implications before persisting derived OSM comparison data.
- Specify a manual review process and rules for detecting plausible-but-wrong matches.

Phase 1 may perform limited tile sanity checks, but bulk spatial matching is explicitly deferred to Phase 2.

## 6. Work package D — architecture decision (High)

Compare and document three routes:

**A. Style rewriting:** translate source-layer names, attribute expressions and filters to native OS tiles. No retiling, but requires individual style rewrites and cannot create missing features or geometry.

**B. MVT transformation (provisional prototype choice):** decode OS tiles, recategorise/duplicate/remap layers and attributes, encode OMT-compatible MVT/MBTiles and publish TileJSON. Best first validation of reusable, style-independent data translation; limited by tile-local information, labelling and generalisation.

**C. Database/source-level ETL:** PostGIS-derived compatible tile layers using OS source data, optional OpenMap Local and licensed enrichment; greater flexibility for joins/topology/zoom hierarchy but more infrastructure.

Assess tile coordinate extent, tile clipping and buffers, geometry winding, gzip, feature IDs, order/priority, TMS↔XYZ rows, metadata/TileJSON vector_layers, zoom pyramid and feature generalisation. Explain that Martin vector serving and its optional style/raster facilities are distinct from translating a schema; QGIS raster/vector consumption needs its own validation.

Create `docs/architecture-decision.md` with reasons to choose B first and clear triggers to switch to C.

## 7. Work package E — test design, risks and findings (Medium–High)

Specify three independent test levels:

1. **Structure:** expected output layers, geometry and property keys/types/values; decoded MVT validity, tile bounds, IDs, metadata, deterministic repeatability and reasonable feature counts.
2. **Style contract:** run representative predicates against transformed fixtures; measure which source layers, conditions and labels are satisfied, which require source data absent from Zoomstack, and which produce null/hidden features.
3. **Rendering:** fixed sample viewports, zoom, pitch/bearing and renderer version; compare roads, parks, label collisions, layering and obvious omissions to reference style and OS content. Cartographic resemblance is not pixel equality because source geography differs.

Build acceptance metrics from actual data rather than inventing arbitrary success percentages. Identify the highest-risk classes: road hierarchy, label ranking, POIs, transport stacking, zoom availability and absent property semantics.

### Expected deliverable structure

```text
README.md
docs/
  phase-1-proposal.md            # this proposal
  phase-1-findings.md            # Phase 1 execution output
  phase-2-matching-design.md     # Phase 1 execution output
  architecture-decision.md       # Phase 1 execution output
research/
  sources.yml
  os-observations.json
  omt-requirements.json
  style-dependencies.json
  crosswalk.csv
  gaps.md
rules/
  draft-mappings.yml
samples/
  manifest.yml
scripts/
  inspect_mbtiles.py
  audit_style.py
tests/
  test_inspect_mbtiles.py
  test_audit_style.py
.gitignore
```

The inventory, mapping, findings and test artefacts are **outputs to create by executing Phase 1**, not completed findings. Bulk MVT data, downloaded tiles, third-party fonts/sprites and temporary screenshots should stay outside Git unless their redistribution is confirmed and the assets are sufficiently small.

## 8. Execution order

1. Pin sources/style variants and source releases; audit licences and access constraints.
2. Implement and test deterministic MBTiles and nested style-expression inventory tools.
3. Capture OS and target OMT inventories and actual OpenFreeMap expression dependencies.
4. Build evidence-linked, candidate semantic crosswalk and gap register; prioritise required properties.
5. Select representative samples and write reproducible geometric matching design.
6. Write architecture decision and prototype specification, preserving limitations.
7. Review evidence, reconcile contradictions and publish Phase 1 findings and specific Phase 2 hypotheses.

## 9. Definition of done / Phase 1 gate

Phase 1 is **complete only when**:
- Upstream sources, selected style files, versions, licensing and attributions are recorded accurately.
- OS MVT layers/properties/classes are inventoried using actual data when available, with documentation-only gaps clearly labelled.
- Selected real OpenFreeMap styles have a full source-layer/filter/expression/label/resource dependency audit, including nested predicates.
- Every *style-required* target class/property has a supported, conditional, uncertain, missing or enrichment-required crosswalk decision backed by links/evidence.
- Ambiguous or lossy mappings, one-to-many rules, zoom discrepancies and unsupported features are explicit and testable.
- The sample manifest, geometric match algorithm, evaluation methodology and review protocol are specified.
- Architecture A/B/C trade-offs, licensing restrictions and technical tile-serving assumptions are documented.
- Read-only inventory scripts are reproducible and unit-tested; inaccessible real tiles are called out instead of fabricated.
- A concise findings report identifies credible initial coverage, primary risks, prototype scope and a ready Phase 2 backlog.

No numeric compatibility claim is legitimate without evidence. Phase 1 ends at a **reviewable specification**, with any unvalidated behaviour identified explicitly. Before completion, review every tracked file and staged change against the public repository policy in `AGENTS.md`.

## 10. Useful official starting points

- https://docs.os.uk/os-downloads/products/maps-and-imagery-portfolio/os-open-zoomstack/os-open-zoomstack-technical-specification
- https://docs.os.uk/os-downloads/products/maps-and-imagery-portfolio/os-open-zoomstack/os-open-zoomstack-technical-specification/vector-tiles-schema
- https://github.com/OrdnanceSurvey/OS-Open-Zoomstack-Stylesheets
- https://openmaptiles.org/docs/schema/
- https://github.com/openmaptiles/openmaptiles
- https://openfreemap.org/
- https://github.com/hyperknot/openfreemap-styles
