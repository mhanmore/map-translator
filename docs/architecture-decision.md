# Architecture decision for a first prototype

**Status:** provisional Phase 1 decision, 23 December 2026. Revisit after Phase 2 matching.

## Decision

Prototype route B: decode OS Open Zoomstack vector tiles, apply a versioned declarative mapping, then encode a separate OpenMapTiles-shaped MVT source. This gives one data translation that can be tested against more than one style. It does not imply semantic equivalence, complete feature coverage or successful rendering. A prototype should be limited to mappings with documented source support and explicit loss reporting.

The OpenFreeMap style definitions are the target contract. Changes to source URL, attribution and external glyph/sprite hosting are configuration; changing cartographic layer definitions would invalidate the stated compatibility test. The prototype must never imply that an absent property or feature has been recovered from an OS tile.

## Options

| Route | Useful capability | Limitation | Phase 1 judgement |
| --- | --- | --- | --- |
| A. Rewrite each style against OS tiles | No tile processing; quickest visual experiment | Every style needs different expressions; unavailable classes, geometries and attributes remain unavailable | Useful diagnostic baseline, not the reusable prototype |
| B. Transform MVT tiles | Shared OMT-shaped output; declarative rules can be tested independently of a style | Tile-local data cannot safely reconstruct topology, missing attributes, cross-tile labels or source detail removed by generalisation | First prototype, subject to evidence gates |
| C. Source-level or database ETL | Joins, topology, global ranking and enrichment can be computed before tiling | More infrastructure, source-data licensing and processing complexity | Use when B fails a required contract that source-level information can satisfy |

## B prototype interface

Input is a pinned OS MVT MBTiles release with recorded metadata and licence. Rules identify source layer, geometry, predicates, zoom scope, target layer and target fields. Output is a new MVT MBTiles file plus TileJSON or equivalent metadata, including `vector_layers`, min/max zoom, bounds and attribution. Original source files remain intact. Each output feature should retain traceable provenance outside public user-facing labels; source IDs must not be presented as globally stable without evidence.

The implementation must define and test:

- MBTiles tile rows (TMS) versus requested XYZ coordinates; bounds and zoom pyramid; native zoom versus client overzoom.
- Gzip detection and output compression, protobuf/MVT validity and vector extent scaling.
- Geometry clipping, tile buffers, polygon winding and seam fragments. A tile-local transform must not infer a complete feature from clipped fragments.
- Feature ID collisions, optional IDs, deterministic output order and sort/rank properties. Order in a source tile is not automatically OMT rendering priority.
- Layer names and exact property types, absent versus null values, conditional class values and one-to-many output only where evidence warrants it.
- Zoom-specific source generalisation and class availability. Re-encoding cannot restore features removed upstream.
- TileJSON `vector_layers`, source attribution and appropriate style resource URLs. The data source, style code, sprites, glyphs and any OSM-derived comparisons can carry different obligations.

Serving a transformed vector MBTiles through Martin is a deployment check, not a translation method. Martin's optional style and raster rendering facilities require separate configuration and validation. QGIS vector and raster consumption similarly requires its own test.

## Switch criteria

Move a feature family to route C only when Phase 2 demonstrates a material style-required gap caused by tile-local information, and a licensed source with the necessary information is available. Likely triggers are road connectivity or hierarchy, bridge/tunnel stacking, label deduplication and ranking, missing POIs or addresses, and geometry needing cross-tile aggregation. Keep B for families that pass structural, semantic, coverage and style-contract checks. A can remain a reference for evaluating whether transformation itself introduces loss.

## Evidence and next decision

The [source register](../research/sources.yml), [style audit](../research/style-dependencies.json), [crosswalk](../research/crosswalk.csv) and [gap register](../research/gaps.md) are the decision inputs. Phase 2 must measure geometry and classification separately before promotion of any candidate mapping. No percentage of compatibility is asserted in Phase 1.
