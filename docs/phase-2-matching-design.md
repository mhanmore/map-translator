# Phase 2 spatial matching design

**Status:** Phase 1 design, 23 December 2026. No cross-dataset spatial comparison has been executed.

## Inputs and sampling

Use the fixed [sample manifest](../samples/manifest.yml), after recording exact OS and comparison releases, permitted access methods, tile counts and bytes. The seven sites cover urban, suburban, rural, woodland, coast, rail and tile-seam cases within Great Britain. Zooms 6, 10 and 14 are proposed for regional, intermediate and street-level behaviour. Check both datasets' native zoom ranges before acquisition; mark any overzoom observation distinctly. Apply the per-source limits in the manifest and stop if service terms or licences do not allow the planned access. A locally generated, appropriately licensed OMT dataset is the preferred comparison source when hosted tile access is restricted.

For each sampled tile record dataset revision, tile coordinate, byte hash, retrieval method, native/overzoom status, decoded layer counts and bounds. Store bulk tiles and any OSM-derived feature extracts outside version control. Review the ODbL implications of retaining or publishing derived OSM comparisons before persisting them.

## Normalisation and candidate generation

Decode MVT geometry using its stated extent, transform to WGS84 and then a suitable local projected CRS for metric comparisons. Keep original tile and feature provenance. Remove duplicate seam fragments using source identifiers only if their semantics are verified; otherwise use geometry and attribute evidence and preserve ambiguous cases. Compare features after accounting for clipping and buffer zones. Do not equate different zoom generalisations, or compare overzoom as if it were native source detail.

Partition by site, zoom, geometry kind and broad candidate family. Build an R-tree or equivalent spatial index for each partition. Query a family-specific buffered envelope and attribute candidates before calculating detailed geometry measures; record both the candidate denominator and any pruned counts. A zero-candidate result must remain distinguishable from a candidate rejected by the scorer.

| Geometry | Candidate measures | Review traps |
| --- | --- | --- |
| Points | Projected distance, compatible type and normalised name/reference where available | Dense POIs, moved labels and different ranking |
| Lines | Length-weighted overlap within a buffer, directed/undirected Hausdorff or sampled distance, bearing and network connectivity | Segmentation, generalisation, parallel carriageways and bridge levels |
| Polygons | Intersection-over-union, containment, boundary distance and area ratio | Split/merged polygons, coastline generalisation and slivers |

Derive tolerances empirically for each feature family and zoom from manually reviewed pairs; do not apply one universal distance threshold. Calibrate on one subset and evaluate on held-out sites. Geometry scores and semantic class agreement must be separate fields. A high geometry score cannot validate a class translation by itself.

## Assignment and outputs

Construct a bipartite candidate graph per partition. Resolve clear one-to-one pairs first, then connected components with one-to-many or many-to-one relationships; preserve competing plausible links as `ambiguous`. Record `unmatched` for no plausible match and `rejected` when examined candidates fail the criteria. Never force a unique match just to simplify counting. Shared identifiers, if any, are supporting evidence only unless their origin and stability are proven.

Each match record should include source and target dataset revisions, site/zoom/tile provenance, feature references, geometry scores, semantic class pair, decision status, reasons, thresholds, reviewer and uncertainty. Store representative counterexamples and the exact crosswalk rule under test.

Report candidate denominators, coverage and unmatched counts per family/site/zoom. Estimate precision from reviewed proposed matches and recall from an independently reviewed target sample, with uncertain cases shown separately. Report both geometric agreement and semantic agreement, including confidence intervals where counts support them. Do not invent acceptance percentages before observing the data.

## Manual review and hypothesis updates

Review a stratified sample of high, medium and low scores, all ambiguous matches, and examples where geometry agrees but classifications differ. Show source and target geometries, raw attributes, tile edges, zoom and surrounding context. A second reviewer should adjudicate disputed class mappings. Specifically seek plausible but wrong matches: parallel roads, adjacent buildings, woodland versus park, bridge versus ground-level transport, similarly named POIs and labels displaced from their features.

Feed accepted and rejected examples back into the candidate [crosswalk](../research/crosswalk.csv). Promote a rule only when its source evidence, target style requirement, observations, known losses and counterexamples are recorded. Keep the underlying match measurements separate from the rule status.
