# Phase 2 — cartographic equivalence and targeted spatial validation

**Status:** revised proposal, 23 December 2026. Supersedes the original spatial-matching-first design. No cross-dataset matches, translated tiles or compatibility measurements are claimed yet.

## 1. Objective and revised strategy

Produce a defensible, reusable OS Open Zoomstack → OpenMapTiles (OMT) mapping specification, sufficient to support a useful 2D basemap with established MapLibre styles. Distinguish:
- **Semantic equivalence:** the data fields represent the same geographic fact.
- **Cartographic equivalence:** features can be depicted with the same intended visual hierarchy or treatment, even if the source models differ.
- **Structural compatibility:** a target style's actual expressions, geometry and layer names are satisfied.
- **Coverage:** the features are available at the required native source zoom and location.

The previous design put large-scale spatial matching before prototyping. Instead, use the three available evidence sources in sequence: **OS source data → official OS styles → target OMT/OpenFreeMap styles**, then verify remaining materially important ambiguities with spatial matching. A rendering success does not prove a semantic match. Never treat a cartographic convention as a measured geographical attribute.

**Preferred architecture remains B:** generate an OMT-shaped tile source from OS MVT with reusable declarative rules. A native OS diagnostic style is a baseline, not evidence that an unmodified OMT style works. Evaluate a separate optional style adaptation only for genuine cartographic gaps. Phase 2 includes bounded translation/render experiments; Phase 3 remains the production translator and repeatable conversion pipeline.

## 2. New evidence from the original OS style library

The official [OS Open Zoomstack Stylesheets](https://github.com/OrdnanceSurvey/OS-Open-Zoomstack-Stylesheets/tree/d23143b4a36435680eda99b4febb3187398f594f/Vector%20Tiles/Mapbox%20GL%20Styles) at the already registered commit `d23143b4a36435680eda99b4febb3187398f594f` provide source-provider cartographic evidence. Preliminary manual inspection of four pinned style JSON files confirms:

| Style | Total style layers | Road style layers | Nominal building extrusion |
| --- | ---: | ---: | --- |
| Light | 77 | 44 | None |
| Road | 87 | 50 | 0 m at z14, 8 m at z15 |
| Outdoor | 82 | 44 | 0 m at z14, 8 m at z15 |
| Night | 77 | 44 | None |

All four draw separate road-level groups in order 0, 1, 2, using class-specific widths, and distinguish roads with `type = Tunnels` and rail with `type = Tunnel`. For example, Road contains `roads 2 Local Road Casing` filtering `level = 2` and `type = Local`. Its `buildings 3D` layer uses a zoom interpolation to a uniform nominal 8 m. These are instructions for depiction, not proof of actual bridge status, measured height, or a particular OMT class. The Phase 1 OS inventory observed road levels 0, 1 and 2, and the OS MVT schema documents `type`, `name`, `number`, `level` for roads.

Source style files are available under OGL v3.0 ([licence](https://github.com/OrdnanceSurvey/OS-Open-Zoomstack-Stylesheets/blob/d23143b4a36435680eda99b4febb3187398f594f/LICENSE.txt)); keep source attribution and asset licences separate. Preserve the existing source register and original Phase 1 crosswalk; new decisions must be traceable rather than silently replacing historic evidence.

## 3. Work package 2A — extend the style audit (Medium–High)

Reuse `scripts/audit_style.py` and its fixtures; extend it only where necessary to audit the four pinned OS styles against the two pinned OpenFreeMap styles (Positron and Liberty). Record layer IDs and order, exact native source predicates, geometry, paint/layout properties, nested expressions, zoom visibility, casing/inner-line relationships, text placement, sort keys, resources and dependencies.

Build a **source-to-target cartographic crosswalk**, aligned by visual purpose (road hierarchy, relative stacking, boundaries, buildings, water, woodland, parks, label families), not by similar colours or layer names. Quantify which source classes actually trigger the original OS layers and which OMT target predicates are needed to reproduce the intended function. Source paint widths/colours are evidence of hierarchy and styling intention, not authoritative feature classification.

Outputs:
- `research/os-style-dependencies.json` — exact pinned OS style dependencies, including layer order.
- `research/cartographic-crosswalk.csv` — source style layer(s), source predicate, target style layer(s), target predicate, intended visual behaviour, evidence ref, limits and decision.
- `research/phase-2-style-audit.md` — summary, important similarities and divergences, explicit unknowns.
- Updated extractor tests, including native OS level predicates and building zoom-based extrusion.

## 4. Work package 2B — reclassify the crosswalk by materiality (High)

Review all 119 existing decisions using the actual style expression paths and the source style audit. Do not equate the existing 40 candidates and 79 blocked conditions with the percentage of usable map coverage. Maintain a revised crosswalk with separate columns for semantic evidence, cartographic evidence, applicability to Great Britain, derivation, structural support, impact, confidence, dependencies and next test. Keep old rule IDs and original evidence; add new IDs only for genuinely new decisions.

Classify each condition independently:

| Classification | Meaning and example |
| --- | --- |
| Direct | Native value or geometry can be copied with documented semantics, subject to zoom and target contract checks |
| Derived | Deterministic derivation from available information, e.g. formatted road-reference character length after checking OMT implementation |
| Conditional | Target expression can operate via a documented fallback, e.g. `name` where `name_en` is absent |
| Cartographic approximation | A deliberate depiction policy not equivalent to measured data, e.g. uniform nominal extrusion |
| Irrelevant in coverage | Target style branch is genuinely inapplicable to GB, e.g. US interstate shields |
| Ambiguous / empirical test required | Semantics cannot be established from documentation, source style or source attributes alone |
| Unsupported / enrichment required | Meaningful source information is absent; cannot supply the actual geographic fact |

Distinguish a missing field needed for a positive condition from one used in an exclusion filter, optional decoration or fallback. Evaluate the full expression; a reference to a field is not proof that it is mandatory. A style branch inapplicable in GB must not count as a compatibility failure for this GB source. Track failure impact by style layer, feature family, rendering purpose and native zoom; weight visibly material behaviour separately from cosmetics. Do not claim percentages of map coverage from raw condition counts.

### Specific hypotheses to test first

**Road hierarchy:** compare the original OS hierarchy and zoom availability with OMT class definitions and style filters. Candidate classes: Motorway, Primary, A Road, B Road, Minor, Local, Restricted, Tunnels and Guided Busway. Use the OS `number` where relevant; preserve the distinction between OS Primary and generic OMT primary/trunk. Candidate mappings are provisional until validated; group unresolved classes as a family in the diagnostic rather than forcing a single OMT class. Check the differing `minor`/`street` conventions actually used by the target styles.

**Road levels and tunnels:** determine whether native `level` semantics and original layer order provide a reliable *relative drawing order*; test levels 1 and 2 against representative known grade-separated crossings and counterexamples. Investigate `brunnel=bridge` for appropriate elevated segments, but never assert that every positive road level is a bridge without semantic evidence. A relative level is not absolute elevation. Test whether OMT's pinned schema/style can preserve 0/1/2 order using its actual fields or whether preserving source-level information requires an extension or a separately labelled style adaptation. Explicit `Tunnels` / `Tunnel` are stronger candidates for `brunnel=tunnel`, but road tunnel classification may lack the ordinary highway class needed by a target filter. Missing ramp, service, surface, access or one-way information remains unknown; do not generate plausible-looking factual values.

**Building geometry and extrusion:** 2D footprints are the baseline. Actual building height remains unavailable in the documented source. Strict semantic mode must not populate measured height fields with fabricated values. In an explicitly opt-in **illustrative mode**, test a nominal 8 m height (and ground base only where justified as a rendering convention) analogous to Road/Outdoor, documenting that it is not measured. Prefer a style-level nominal extrusion if possible; if evaluating an OMT-shaped compatibility field, keep synthetic values in a separate labelled output/profile, with provenance and no use as factual analytical data. Verify the effect of target style filters/height and zoom expressions; the original OS interpolation does not guarantee Liberty uses the same expression.

**Names and labels:** test target fallback for `name` with OS names and language identifiers. Derive `ref_length` only from a properly formatted `ref` according to pinned OMT logic; investigate non-US shield filters and network fallback. Assess whether OS place classes and observed language fields suffice for relevant text; do not invent multilingual translations, population rank or shield network. If label geometry must be duplicated into `transportation_name`, check line fragmentation and duplicate placement.

**Foundations and land use:** test water, woodland, buildings, parks and selected greenspaces first. Reconcile park layer geometry-only target predicates with the provisional draft public-park rule and its previously blocked crosswalk entry. Distinguish missing fine land-use classes from adequate depiction of the broader geographic feature. Preserve genuine differences; do not assume urban polygons are residential or that all Education / Medical Care sites are schools / hospitals.

Output `research/phase-2-crosswalk.csv` with disposition, traceable evidence and explicit semantic/cartographic confidence and losses, plus a prioritised residual investigation list. Use quantitative predicate coverage only with denominators and measured fixtures.

## 5. Work package 2C — bounded proof of concept before expensive matching (Medium–High)

Create a small experimental MVT conversion driver or fixture generator: no national output, no production API. Use the official pinned OS MBTiles release; preserve native geometry, attributes, tile extent, types, clipping and provenance. Produce an OMT-shaped sample tile set from direct/derived candidates and clearly labelled provisional rules for uncertain but useful families. Do not silently include unsupported hypothetical attributes.

Render and compare three views of identical extents:
1. Original OS style against original OS tiles (native reference).
2. Existing [candidate coverage viewer](../styles/os-candidate-coverage.html) or a pinned native diagnostic based on the re-audited predicates.
3. Authentic pinned Positron and Liberty styles against **experimental OMT-shaped OS tiles**, without altering their cartographic layer definitions. Only resource/source/attribution configuration may change. Record unsupported behaviours rather than masking them.

Use a separately labelled optional illustrative or adapted-style profile to test nominal 3D and stacking behaviour that cannot be achieved honestly in the unchanged target. Compare this with strict mode and document any modified style expressions and loss of drop-in compatibility.

Use fixed scene coordinates, viewport, pitch, bearing, zoom and renderer version. Include 2D at z6, z10, z14, and street-level overzoom z15–17; add pitched comparisons for illustrative extrusion. Source maxzoom 14 does not imply new native detail above 14. Check label presence and collision, road casing/relative order at crossings, tunnel treatment, source coverage, green areas and building fill. Keep original OS and translated data distinguishable in all comparisons; no pixel-identity requirement.

Initially run on a small subset of the existing [sample manifest](../samples/manifest.yml), e.g. one urban, one rural and one coastal area. Add cases only to investigate material gaps. Record layer/feature/predicate coverage, actual render results, error logs and explicit omissions; keep bulk data and screenshots out of Git unless appropriately licensed, neutral and small. Report a renderer/access blocker rather than declaring success from static inspection.

This proof of concept is about identifying which uncertainties matter in practice; a visually attractive map must not be used as evidence that the source meanings match.

## 6. Work package 2D — targeted spatial matching (High, Extra High for difficult cases)

Acquire a permitted OMT comparison source only where needed. Prefer local, appropriately licensed OMT extracts or tiles; do not use automated harvesting of the public OpenFreeMap or another public demonstration server contrary to its terms. The interactive candidate viewer's third-party source is not an authoritative pinned release or permission to collect comparison data. Pin exact releases and implementation, record access, licence and tile hashes. Review ODbL implications before persisting OSM-derived data, and keep source data and comparison measurements separate from OS-derived outputs.

### Sampling and priority

Use seven neutral GB reference areas in the existing manifest, within shared coverage. Preserve hold-out areas not used for developing rules. Apply the per-source limits in the manifest; extend only with separately documented justification/approval and permitted access. Include native zooms 6, 10 and 14; distinguish overzoom. The Phase 1 inventory is heavily weighted towards low-zoom road feature fragments; never derive road-class proportions by pooling zooms, counting duplicate fragments, or treating tile records as unique real-world roads.

Investigate in priority order:
1. Road class confusion (especially Primary/A/B/Minor/Local/Restricted), conditional rules from number and class, and hierarchy consistency across urban/rural settings.
2. Grade separation, bridge/flyover versus drawing level, tunnels, relative order, class loss on tunnel segments and parallel-carriageway confounders.
3. Road name/reference geometry, shield applicability and native street-label visibility.
4. Parks/landcover/POIs/place categories or other residual uncertainties shown to cause material omissions or incorrect rendering.

Do not spatially match every water or building polygon merely to rediscover direct geometry copying. Perform representative sanity checks, especially coastal and tile-seam cases, and escalate only if a real semantic or visual failure is found.

### Normalisation and candidate generation

Decode MVT geometry using its stated extent, transform to WGS84 and then a suitable common projected CRS (e.g. British National Grid for GB). Preserve dataset/version, tile and feature provenance. Remove seam duplicate fragments only when geometry/attribute identity is supported; retain ambiguous cases. Account for clipping, buffering, segmentation and zoom-dependent generalisation. Do not equate overzoom with native source detail.

Partition by area, native zoom, geometry kind and broad candidate family. Build an R-tree or equivalent spatial index; use family-specific buffered envelopes. Do not filter candidate geometries using the very uncertain class equivalence being tested. Record candidate denominators, pruned counts and unmatched cases.

| Geometry | Candidate measures | Review traps |
| --- | --- | --- |
| Points | Projected distance, compatible broad type, normalised name/reference where available | Dense POIs, moved labels and different ranking |
| Lines | Length-weighted overlap, symmetric distance, direction, shape and connectivity | Segmentation, generalisation, parallel carriageways, crossing levels |
| Polygons | Intersection-over-union, containment, boundary distance and area ratio | Split/merged polygons, coastline generalisation and slivers |

Calibrate tolerances by feature family and zoom using manually reviewed examples; evaluate on held-out sites. Geometry scores and class agreement must be separate. A high geometric score is necessary evidence of correspondence, not proof of class equivalence.

### Assignment, measurements and review

Use a bipartite candidate graph. Resolve clear one-to-one pairs first, then connected components with one-to-many or many-to-one relationships; retain multiple plausible candidates as ambiguous. Record unmatched (no plausible candidate) and rejected (examined unsuccessful candidate) separately. Do not force unique matches, use unverified shared IDs as ground truth, or infer a bridge from an apparent plan-view crossing alone.

Each record should include source/target revisions, site/zoom/tile provenance, source and target feature references, geometry scores, semantic class pair, decision status, reasons, thresholds, reviewer and uncertainty. Store representative counterexamples and the exact crosswalk rule under test.

Report:
- Geometric matching precision/recall against reviewed samples where meaningful, coverage and ambiguous/unmatched/rejected counts by site/zoom/family.
- Road classification cross-tabs by both matched segment counts and matched length, with denominators, calibration/hold-out comparison and uncertainty; account for split/merged segments.
- Stack/tunnel confusion cases, with separate semantic correctness and cartographic drawing-order acceptance.
- Effects of proposed rules on target style filter satisfaction and visibly important coverage, not just aggregate field counts.
- Known source omissions, lossiness and any regional/zoom-specific exceptions.

Review stratified high/medium/low-score cases, all material ambiguities and instances of strong geometric agreement but different class. Inspect source and target geometry, raw attributes, tile edges, zoom and surrounding context. Use an independent review/adjudication pass for disputed cases; if not possible, flag that limitation. Report a finding as underdetermined where source attributes cannot discriminate classes. Do not enrich OS with individual OSM-derived facts by default.

## 7. Work package 2E — rule refinement and architecture gate (High)

Update the versioned declarative mapping proposal with testable predicates, field transforms, per-rule evidence, modes (strict / illustrative / optional adapted style), uncertain conditions, zoom scope, losses and explicit unknown-value behaviour. Avoid fabricated facts and undocumented defaults. Keep empirical measurement artefacts independent of decisions.

For each family decide whether:
- Tile-local transformation can satisfy meaningful target style behaviour and semantic constraints (retain route B).
- A separately disclosed adaptation can preserve native depiction but cannot be advertised as unchanged-style compatibility (route A / hybrid).
- Source-level information or further licensed enrichment is needed (route C).
- The gap is immaterial in the chosen GB scope or intentionally unsupported.

Do not force all families into one architecture if some need different treatment. Record clearly the difference between an unchanged-style proof of concept, a cartographic approximation, and genuine OMT semantic compatibility.

## 8. Required outputs and definition of done

| Artefact | Purpose |
| --- | --- |
| `research/os-style-dependencies.json` | Reproducible audit of four pinned original OS styles |
| `research/cartographic-crosswalk.csv` | OS ↔ OMT styling-intent and predicate correspondence |
| `research/phase-2-crosswalk.csv` | Revised classification/importance/evidence per rule |
| `research/phase-2-style-audit.md` | Audit interpretation and priority decisions |
| Experimental sample conversion and test fixtures | Small reproducible render/contract trials, with no bulk data in Git |
| Targeted match scripts, metrics and manifests | Repeatable spatial evidence only for remaining material ambiguities |
| `rules/phase-2-mappings.yml` | Proposed evidence-backed rules, explicit strict/illustrative distinction |
| `docs/phase-2-findings.md` | Measured results, remaining risks, known omissions and Phase 3 implementation contract |

Phase 2 ends when:
- Both original and target styles are pinned and audited, the crosswalk is reviewed for actual applicability and expression fallbacks, and every material unresolved behaviour has a specific test or documented blocker.
- A bounded, reproducible rendering attempt and structural/predicate tests have been performed; if external access or renderer availability prevents them, report the exact blocker and do not claim rendered compatibility.
- Targeted comparison evidence is reported with denominators, held-out tests and counterexamples; where OMT access is blocked, clearly distinguish documentation-derived candidates from empirically validated rules.
- Each proposed rule has a semantic/evidence status and cartographic impact; a nominal 3D mode is never passed off as actual height.
- The next implementation scope is evidence-led and repeatable. Production/national conversion is deferred to Phase 3 and later.
- Current repository, generated artefacts and proposed diff are reviewed against [public repository policy](../AGENTS.md). Preserve required licence notices and remove incidental private information or unrelated project/site references.

## 9. Recommended execution model

Use High reasoning for the semantic and cartographic comparison and prioritisation; Medium for deterministic extraction, bounded MVT conversion, expression testing and rendering setup. Reserve Extra High for residual ambiguous geometrical correspondence and class/stacking interpretation. Run comparisons computationally, not by manually analysing every feature with an AI model.

Stop after a reviewable Phase 2 report and revised Phase 3 proposal. Do not automatically start the national conversion. The revised approach should reduce unnecessary spatial matching, but no reduction in effort or increase in coverage has yet been measured.
