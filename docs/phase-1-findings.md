# Phase 1 findings and evidence state

**Review date:** 23 December 2026. **Status:** Phase 1 specification with a bounded OS tile inventory. This is not a production translator or a compatibility claim.

## Pinned inputs

The [source and licence register](../research/sources.yml) records the OS Open Zoomstack 2026-12 product release, the pinned OpenMapTiles implementation, the pinned OpenFreeMap styles, official OS styles and the separate licences for data, schema, style code and assets. The two audited MapLibre styles are [Positron](https://github.com/hyperknot/openfreemap-styles/blob/006ea5796803ba2df4330888836cb0a8f17473b4/styles/positron/style.json) and [Liberty](https://github.com/hyperknot/openfreemap-styles/blob/006ea5796803ba2df4330888836cb0a8f17473b4/styles/liberty/style.json), both at commit `006ea5796803ba2df4330888836cb0a8f17473b4`.

The OS published specification documents **18 MVT layers** and **21 GeoPackage layers**. The [OS inventory](../research/os-observations.json) keeps these separate and records 18 fixed sample tiles from the official 2026-12 release. All 18 MVT layers appear in that sample. The [OMT requirement inventory](../research/omt-requirements.json) records 16 target layers and 129 declared implementation fields at commit `2926ede4962a867088218c10f7c00ad1537b259b`. A declared field is not proof of presence on every feature, and type, conditional presence and complete zoom behaviour still require SQL or tile-level validation.

The [sample inventory](../research/os-sample-inventory.json) found a real schema mismatch: published `Contours` is lowercase `contours` in MBTiles, and its documented `value` field appears as `height`. Greenspace class spelling/case also differs, and `urban_areas.type` was absent in selected tiles. This is why the release and the observed MVT must be pinned independently of the web schema. The MBTiles file has SHA-256 `d5e96371cbcaf68db1cd2cfe1b98f2f1da67edbe2b104b08ef16896629c79308`; the 2.86 GB source file remains outside Git.

## Actual style contract

The [style audit](../research/style-audit.md) covers all 55 Positron and 111 Liberty layers and retains nested filters, expressions, literal domains, source/resource configuration and property impacts in [machine-readable form](../research/style-dependencies.json). The styles use 14 OMT vector source layers between them. They also depend on a raster source, TileJSON, glyphs and sprites; those resources have to be configured during a prototype rendering test.

The [crosswalk](../research/crosswalk.csv) has 119 provisional decisions covering audited layer presence and style-referenced field/literal conditions: 40 candidates and 79 conditions blocked by missing or unestablished source data. It links documented source/target evidence and the bounded OS observations. A candidate is a testable hypothesis, not a confirmed conversion; a blocked condition is not proof that the behaviour is impossible with other licensed source data. The [draft mapping rules](../rules/draft-mappings.yml) contain only small, explicitly provisional foundation hypotheses. The [gap register](../research/gaps.md) lists counterexamples and missing information.

Credible initial hypotheses are 2D building geometry, woodland to landcover wood, surface water to water, and some place-name and transport feature families. These are geometry or category candidates only. Their zoom and semantic equivalence is unverified. OS A/B/Minor road classes do not automatically imply OMT primary/secondary/tertiary classes. The Liberty building extrusion depends on height fields absent from the documented OS MVT building layer. Names, references, rank and multilingual label fallback require separate checks.

## First-pass assessment and objective

This pass is effective at defining the target style contract and locating likely translation failures. The pinned style audit identifies the fields and literal tests that a translated source must satisfy; the bounded OS inventory verifies layer names, property keys, geometry kinds and sampled values. The difference between the published and encoded OS contours schema demonstrates why documentation alone is insufficient. Neither the 40/79 crosswalk split nor the number of sampled tiles measures compatibility, feature coverage or rendering quality.

The objective looks plausible for a limited first prototype of 2D foundations and selected named features. It does not look achievable through layer renaming alone. Road classes need semantic testing against OMT's hierarchy; tile-local road segments may not reproduce transportation-name labels or ranking. Sampled OS buildings lack the documented height fields needed by Liberty's extrusion, and several style conditions for POIs, transport attributes and multilingual labels have no established source value. These are concrete limits on a style-consumable output, even where geometry can be copied.

Route B remains a reasonable prototype for testing reusable translation rules. Phase 2 must compare geometry and classification separately before any candidate is promoted. If required labels, topology, ranking or missing classes cannot be recovered from tile-local data, the affected feature families need a licensed source-level route. No visual or numeric compatibility conclusion follows from Phase 1.

## Matching and architecture

The [sample manifest](../samples/manifest.yml) defines seven GB sites for urban, suburban, rural, woodland, coast, rail and seam cases, with proposed zooms and a fixed tile/byte cap. The [Phase 2 design](phase-2-matching-design.md) separates geometric correspondence from semantic classification, handles clipping and generalisation, and specifies candidate indexing, assignment, review and coverage measures. No cross-dataset spatial comparison is part of this phase.

The [architecture decision](architecture-decision.md) chooses tile-level MVT transformation as the first prototype because a single output can serve multiple styles. It identifies cases where missing topology, enrichment or ranking would trigger source-level ETL instead. Style rewriting remains a diagnostic baseline.

## Prototype test design

| Independent level | Fixtures and checks | Evidence to report |
| --- | --- | --- |
| Structure | Decode translated MVT at fixed tile keys; check layer names, geometry kind, exact keys/types and literal domains; verify IDs, extent, TMS/XYZ conversion, tile bounds, gzip and TileJSON `vector_layers`; repeat the build and compare hashes | Per-layer feature counts, missing/extra properties, invalid geometry or metadata and deterministic repeatability |
| Style contract | Evaluate each pinned style's representative filters and nested expressions against translated feature fixtures, including null/absent properties, labels, rank and sort conditions | Conditions satisfied, hidden/null features, conditions blocked by unavailable OS data, with style layer IDs and crosswalk rule IDs |
| Rendering | Render fixed viewports from the [sample manifest](../samples/manifest.yml) with pinned renderer, viewport, zoom, pitch and bearing; inspect layer order, roads, parks, label collisions and omissions against source content and the reference style | Reviewed visual cases and counterexamples; do not score pixel equality where source geography differs |

Acceptance measures must be derived after actual translated and comparison data exists. Report per-family structure and predicate coverage with denominators, and retain missing or uncertain cases. Road hierarchy, label ranking, POIs, transport stacking, zoom availability and absent property semantics are priority risks. A visually pleasing map is not evidence that these tests pass.

## Subsequent refinement of the Phase 2 plan

The original findings above remain the Phase 1 evidence record. Subsequent preliminary inspection of the pinned official OS stylesheet library established ordered road-level depictions (0, 1, 2), explicit tunnel styles and optional nominal building extrusions in Road and Outdoor. The [revised Phase 2 design](phase-2-matching-design.md) now audits OS and OMT styling intentions together, prioritises applicable and materially significant conditions, attempts bounded rendering before extensive matching, and reserves spatial validation for unresolved semantic questions. This does not establish that positive OS road levels always denote bridges or that the illustrative 8 m building height is a measured value. The original crosswalk counts and blocked statuses remain historical until reviewed during Phase 2.

## Original Phase 1 evidence gates and Phase 2 backlog (superseded sequencing)

1. Obtain a permitted OMT comparison source and record its release, licence and tile provenance. OpenFreeMap's [service terms](https://openfreemap.org/tos/) restrict automated collection; use a compliant small sample or a locally generated, appropriately licensed dataset.
2. Test road hierarchy, bridge/tunnel/stacking and label segmentation first, then water/landcover/buildings, place/POI ranking and absent style fields. Retain contradictory and unmatched cases.
3. Calibrate feature-family tolerances on reviewed examples and evaluate on held-out sites. Report precision, recall, coverage and uncertainty separately; do not invent a numeric success threshold.
4. Promote crosswalk candidates only with linked source, target and observed evidence, explicit losses, zoom scope and counterexamples. Decide whether route B suffices for the first translator prototype.

The read-only tools are [MBTiles inspection](../scripts/inspect_mbtiles.py) and [style auditing](../scripts/audit_style.py). Their synthetic unit tests cover decoding, tile row conversion, nested expressions and unsupported/dynamic fields. Run `python3 -m unittest discover -s tests -v` to reproduce them.
