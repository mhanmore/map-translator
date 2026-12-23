# Phase 2 implementation findings

**Status:** first reviewable implementation slice, 23 December 2026. Style extraction, rule classification, bounded translation and matching infrastructure are implemented. Real-data rendering and cross-dataset spatial validation remain blocked on declared inputs; Phase 2 is not complete.

## Outcome

The first-pass native style demonstrates that OS Open Zoomstack can produce a useful map, but it does not demonstrate compatibility with OpenMapTiles styles. The official source styles confirm additional cartographic richness: explicit road levels 0, 1 and 2, class-specific casing and inner-line order, road and rail tunnel treatment, source-specific label families, differentiated site colours, and optional nominal building extrusion.

The useful distinction is now executable:

- **Strict translation** copies only documented geometry and properties.
- **Illustrative depiction** may reproduce a documented visual convention, such as the OS styles' nominal 8 m building extrusion, without presenting it as measured data.
- **Adapted styling** may retain native relative road levels, but is not unchanged-style OMT compatibility.
- **Withheld rules** cover road tiers, bridge status, ranks and other facts that are not established by the source.

## Implemented artefacts

### Style contract

`scripts/audit_style.py` now preserves exact layout and paint expressions, reports zoom and geometry dependencies, records layer order and conservatively identifies casing/inner-line pairs. The generated audits cover the four pinned OS styles and the two pinned target styles. Each OS style has 15 exact casing pairs under the conservative pairing rule. Road and Outdoor retain the exact zoom interpolation from 0 m at z14 to 8 m at z15.

The interpretation and source-to-target intent mapping are in:

- `research/os-style-dependencies.json`
- `research/style-dependencies.json`
- `research/cartographic-crosswalk.csv`
- `research/phase-2-style-audit.md`

### Decision review and executable rules

`research/phase-2-crosswalk.csv` reviews all 119 Phase 1 IDs in expression context. These are decision counts, not map-coverage percentages:

| Disposition | Decisions |
| --- | ---: |
| Direct | 23 |
| Derived | 1 |
| Conditional | 30 |
| Cartographic approximation | 4 |
| Irrelevant in selected coverage | 3 |
| Ambiguous / empirical test required | 26 |
| Unsupported / enrichment required | 32 |

`rules/phase-2-mappings.yml` defines 22 strict, illustrative, adapted-style and withheld records. Ten strict records are exercised by the sample converter. Proposed records remain visibly distinct from implemented sample rules.

### Bounded translation proof of concept

`scripts/translate_mvt.py` converts up to 24 explicitly selected native XYZ tiles from a read-only OS MBTiles source into deterministic, gzip-compressed experimental MBTiles. It does not overwrite existing output. The converter:

- preserves packed geometry commands, geometry kind and native extent;
- handles XYZ to TMS row selection and gzip, zlib or raw tile payloads;
- records source tile hashes, rule counts, omissions, feature indexes, source IDs, ID collisions and extent conflicts;
- emits vector-layer metadata and retains release attribution separately from the OpenMapTiles schema notice;
- bounds both compressed and decompressed tile sizes;
- writes only the strict sample families: water polygons, woodland, 2D buildings, selected place and water names, and named airport points.

Synthetic conversion tests cover unsupported geometry and fields, empty geometry, non-string names, duplicate IDs, differing extents, missing tiles, attribution, deterministic output, failure cleanup and byte limits. GDAL 3.13.3 independently opened a synthetic translated MBTiles file and reported all six expected target layers. This is a structural interoperability check, not a render or semantic validation.

### Targeted matching scaffold

`scripts/match_features.py` accepts bounded, projected feature partitions and keeps candidate generation, geometry scores and optional semantic scores separate. It partitions by area, native zoom, geometry kind and broad family; does not use the uncertain exact class to prune candidates; retains competing plausible pairs as ambiguous; and reports possible, pruned, candidate, rejected, unmatched and one-to-one denominators. Projection, geometry measurement, seam handling and source acquisition deliberately remain upstream responsibilities.

### Rendering contract

`samples/phase-2-render-scenes.yml` fixes the intended view matrix, viewport, native versus overzoom status, and checks for urban, rural and coastal scenes. It cannot yet pin a renderer version because no renderer is installed as a project dependency. No screenshot or live-render result is claimed.

## Architecture gate

| Feature family | Current route | Reason |
| --- | --- | --- |
| Water, woodland, 2D buildings, selected names | B — tile-local translation | Geometry and limited fields are directly available; zoom and rendering still need real-data checks |
| Motorway and explicit tunnel facts | B candidate | The broad facts exist, but ramps, ordinary class on tunnel segments and crossing order need testing before sample implementation expands |
| Ordinary road hierarchy | Deferred between B and C | OS classes visibly matter but exact OMT tier correspondence is underdetermined |
| Native road levels | A / adapted-style extension | Useful relative order, but not evidence of bridge status and unread by unchanged target styles |
| Nominal extrusion | A / illustrative style only | Source styles document a depiction convention, not building height |
| Ranks, addresses, IATA, detailed POIs, access/surface/one-way | C or unsupported | Required geographic facts are absent from the documented source tile schema |

Route B therefore remains appropriate for a bounded core, not for every feature family. A hybrid architecture is the evidence-led outcome at this point.

## Evidence gates and next work

The following work is blocked rather than silently approximated:

1. **Real conversion:** provide the pinned official MBTiles release locally and run the bounded converter on selected manifest tiles. Bulk input stays outside Git.
2. **Authentic renders:** pin a headless MapLibre renderer and locally available permitted style resources, then execute the fixed scene manifest against original and translated tiles.
3. **Road correspondence:** provide a permitted, pinned OMT comparison extract. Generate geometry scores upstream, run the matching scaffold on calibration and hold-out partitions, and review ambiguous and class-disagreement cases.
4. **Rule promotion:** promote proposed motorway, tunnel, park, cemetery and reference rules only after their listed structural and semantic tests pass.

No national conversion should begin until these gates produce measured results. A visually attractive native diagnostic remains useful, but it is not evidence that the missing target attributes have been recovered.
