# OS-Liberty.json
- water/land/building rendering doesn't seem as simple as we thought. Blackfriar's bridge is a userul check, also Clifton Suspension Bridge. Both areas show mixture of land and water polygons, it looks like OS intends some of the land to render as islands? But some OS rendering of mudflats is working correctly, e.g. off Portishead in the Severn. land/water relationship needs better understanding.
- OS has much richer UK placenames and rural building data, though city buildings are crude polygons and lack height data
- OS water bodies are much more complete - mapped extends for smaller streams where OS only carries a centreline
- OpenStreetMap tiles seem to implement rounder road geometries - OS look more segmented
- footpaths/minor ways don't seem to be picked up - either missing from the OS zoomestack vectors or perhaps not yet mapped in our translation
- OS airports are not reflected, missing both land use polygons and airfield detail

## Composite OS sources — proposed validation

### Roads: zoom-dependent source selection

Treat Zoomstack as the national/regional road source and OS Open Roads as the candidate detailed road source. Open Roads retains richer road function, classification and form-of-way attribution, including carriageway configuration and slip roads. Do not infer dual carriageways from Zoomstack class alone.

- Initial trial: Zoomstack below z14; Open Roads from z14 upwards, including overzoom where necessary. Compare handovers at z12, z13 and z14 before fixing the threshold.
- Use the supplied Open Roads vector tiles first; inspect actual layer names, attributes, native zoom coverage and geometry before implementing mappings. If required fields are absent from MVT, evaluate the GeoPackage and custom tile generation.
- Switch the complete road rendering family coherently (casings, fills, tunnels, bridges, names, references and junction symbols); avoid double drawing and duplicate labels. Preserve relative grade separation where supported; do not assume road structure alone provides complete stacking information.
- Distinguish separate carriageway geometries from collapsed dual carriageways; use a cartographic central divider only for the latter where supported by explicit attribution. Do not fabricate road edges, widths or access rights.
- Keep a Zoomstack-only profile for comparison and fallback. Test urban and rural networks, motorway junctions, mixed single/dual A roads, roundabouts, bridges and tile seams. Record source versions, attribution, zoom discontinuities and remaining gaps.

Reference: [OS Open Roads documentation](https://docs.os.uk/os-downloads/products/transport-network-portfolio/os-open-roads).

### Greenspace: supplementary recreational-site detail

Zoomstack Greenspace already represents sites likely to be publicly accessible, rather than all vegetated land. OS Open Greenspace is therefore a candidate for richer site classification, names, boundaries and entrance symbols, not an independent guarantee of access.

- Retain Zoomstack greenspace at smaller scales; trial Open Greenspace site polygons from z13–14 and access symbols from z15, subject to visual testing. Its published MBTiles schema supplies sites and access points at native z9–14.
- Keep ordinary woodland and land cover distinct from recreational-site designation. At detailed zooms replace overlapping Zoomstack greenspace fills where appropriate, rather than stacking identical fills; retain unmatched features only after checking coverage and provenance.
- Trial a subtle green/teal outline or restrained patterned fill for recreational sites, with distinct treatment for public parks/gardens versus potentially restricted sports facilities, allotments and similar uses. Avoid relying on hue alone. Place site fills above land cover and below roads/buildings; place entrance symbols in the symbol stack with collision handling.
- Label the designation as “likely publicly accessible recreational greenspace”, not a legal right of access. Neither site inclusion nor an entrance point guarantees access; opening hours, charges and restrictions may apply. Distinguish pedestrian, vehicular and combined access points.
- Handle nested site polygons without cumulative opacity or duplicate names. If a site-to-entrance join is needed, check the full GeoPackage schema: the published MVT access-point attributes do not list the site reference.
- Compare native and composite renders, including nested parks/play spaces, sports grounds, woodland and entrance locations. Record licences, versions, source coverage and any residual uncertainty.

References: [Zoomstack layer definitions](https://docs.os.uk/os-downloads/products/maps-and-imagery-portfolio/os-open-zoomstack/os-open-zoomstack-technical-specification/list-of-layers), [Open Greenspace vector schema](https://docs.os.uk/os-downloads/products/land-and-terrain-portfolio/os-open-greenspace/os-open-greenspace-technical-specification/vector-tiles-overview), [access and completeness limitations](https://docs.os.uk/os-downloads/products/land-and-terrain-portfolio/os-open-greenspace/os-open-greenspace-overview/data-creation).

Both proposals are optional composite-source experiments, not validated translation rules. Preserve the existing Zoomstack-only baseline and evaluate the impact on unchanged-style compatibility separately.
