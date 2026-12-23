# Phase 2 style audit

## Scope and evidence

This audit compares four original OS Open Zoomstack Mapbox GL styles at commit `d23143b4a36435680eda99b4febb3187398f594f` (Light, Road, Outdoor and Night) with the pinned OpenFreeMap Positron and Liberty styles already recorded in `style-dependencies.json`. The machine-readable OS extraction is in `os-style-dependencies.json`; `cartographic-crosswalk.csv` records the resulting visual-purpose correspondences.

The audit treats style expressions as evidence of intended depiction, not as definitions of geographic facts. Colours and similar layer names are not evidence of semantic equivalence. No live rendering or cross-dataset spatial comparison is claimed here.

## Material findings

| Family | Original OS intent | Target contract | Phase 2 decision |
| --- | --- | --- | --- |
| Water | Separate sea foundation and surface-water polygons | `water` polygons, normally excluding `brunnel=tunnel` | Geometry can be copied, but source ordering must retain the sea foundation below land and treat bounded water separately |
| Woodland | Dedicated polygon fill | `landcover.class=wood` in both selected styles | Strong direct candidate; native zoom coverage still needs measurement |
| Parks and sites | Broad greenspace and site polygons; Road and Outdoor colour site types differently | Geometry-only `park` plus narrower `landuse` classes | Public parks can be tested directly; education, medical and sports categories must not be narrowed to school, hospital or pitch without evidence |
| Buildings | 2D footprints in all styles; Road and Outdoor add a nominal 0–8 m zoom interpolation | 2D fill in both targets; Liberty also uses height-sensitive extrusion | Copy footprints in strict mode. Keep 8 m as an opt-in style-level illustration, never a measured height |
| Road class | Native Motorway, Primary, A Road, B Road, Minor, Local, Restricted and Guided Busway categories | OMT motorway/trunk/primary/secondary/tertiary/minor/street and related classes | Preserve the source family while testing; do not force a complete one-to-one semantic mapping |
| Road stacking | Separate level 0, 1 and 2 groups, ordered consistently across all four source styles | Ordinary, tunnel and bridge layer blocks driven chiefly by `brunnel` | Preserve native relative order as a cartographic extension. Positive level is not sufficient evidence for `brunnel=bridge` |
| Tunnels | Explicit road `type=Tunnels` and rail `type=Tunnel` treatment | `brunnel=tunnel` combined with an ordinary class | Tunnel meaning is a stronger candidate, but the road tunnel record may not carry the class required by target filters |
| Labels | Separate road name/number and place-type families with native zoom thresholds | Names, refs, networks, ranks and capital flags | Copy documented names conditionally; derive `ref_length` only from a validated ref; do not invent rank, network or capital status |

## Exact source-style observations

- Light and Night contain 77 layers and 44 road-source layers; Outdoor contains 82 and 44; Road contains 87 and 50.
- Every style orders road levels 0, 1 and 2. Level 1 and 2 groups include class-specific casing layers before inner lines. Level 0 casing coverage varies by theme, so layer names alone are not a complete relationship model.
- All four styles distinguish road `Tunnels` and rail `Tunnel` from ordinary linework.
- Road and Outdoor use a 2D building layer below zoom 14 and a fill extrusion from 0 m at zoom 14 to a uniform 8 m at zoom 15. Light and Night remain 2D.
- The source styles use `name`, `number`, `name1` and native type categories directly. They do not establish OMT population rank, IATA codes, shield networks, access, surface, ramp or one-way facts.

## Target-style consequences

Positron is relatively forgiving for foundations and simple 2D buildings, but several visible branches still require exact class values. Liberty exposes more of the missing contract: separate tunnel and bridge blocks, ramp/service conditions, one-way arrows, POI rank, and 3D building behaviour. A successful first-pass native style therefore overstates unchanged-style compatibility.

Absent properties must be assessed in their expression context. For example, an absent optional exclusion field can leave a feature visible, while an absent positive condition such as `iata` hides the selected aerodrome label entirely. Raw counts of referenced fields are not compatibility percentages.

## Prioritised residual work

1. Run structural predicate tests on translated synthetic tiles for water, woodland, buildings, parks, place names and supported road labels.
2. Measure road class and positive-level correspondence only against a permitted, pinned comparison source, keeping geometry scores separate from class agreement.
3. Review representative tunnel segments for loss of ordinary road class.
4. Attempt fixed-scene rendering with the authentic pinned styles once an appropriately licensed local renderer and source tiles are available.
5. Keep nominal extrusion and relative-level styling in separately disclosed illustrative/adapted profiles.

## Current blockers

The repository does not contain the bulk official MBTiles release, a permitted pinned OMT comparison extract, or a pinned headless MapLibre renderer. Consequently this implementation can provide deterministic extraction, synthetic conversion and contract tests, but it cannot honestly claim rendered equivalence or spatially validated road classes. Those are evidence gates, not reasons to substitute inferred attributes.
