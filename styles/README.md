# Candidate coverage diagnostic

[`os-candidate-coverage.json`](os-candidate-coverage.json) is a standalone MapLibre v8 diagnostic style consuming the **original OS Open Zoomstack 2026-12 vector tiles**, not translated OpenMapTiles tiles. It answers how much of the source map can be drawn from the Phase 1 candidate feature families. It does not demonstrate schema compatibility or any verified spatial match.

## Use

1. Serve the official OS Open Zoomstack MBTiles through a local vector tile server, e.g. Martin.
2. Replace `sources.zoomstack.tiles[0]` in the JSON with that server's actual XYZ vector endpoint; the loopback address and source ID supplied are examples only. Keep the native source maxzoom of 14 for the pinned release.
3. Import the JSON into Maputnik or load it as a MapLibre style. Labels use OpenFreeMap's Noto Sans font resource; replace the glyph URL with a permitted local equivalent if required. No OpenFreeMap geographic tiles or raster backgrounds are requested.
4. Inspect several scales and sample settings; use the layer list to turn provisional feature families off and on. At zooms above 14, the native geometry is overzoomed rather than more detailed.

## Scope

- 32 rendering layers (including a neutral background), using 12 observed OS source layers.
- Water, woodland, buildings, selected greenspaces and sites, national boundaries, rail, road classes, airport and railway station points, and selected names.
- Local/minor/other road classes are rendered using native OS classes, not assigned an unproven OMT classification; road labels use observed names or numbers, not computed shield metadata.
- The world-covering sea foundation remains below land. Bounded surface-water fills are drawn above ordinary feature geometry, while roads with a positive native drawing level are repeated above them to preserve the source's relative stacking; this treatment does not assert that every such segment is a bridge.
- Selected green/education/medical categories are candidates, not definitive OMT classes. Public parks follow the separate draft park candidate even though the crosswalk's park presence is blocked.
- Deliberately excluded: undocumented or unestablished equivalents such as unclassified urban areas, foreshore, contours, power lines, national park geometries, waterlines, guided busway, unmatched greenspace types, unmatched POIs and names. A blank background does not imply the complete source has no other features.
- Colours, widths and label sizes are a neutral diagnostic cartography, not copied from an existing style.

Each data-driven style layer identifies its provisional crosswalk rule(s) in metadata. The JSON's source layer, property and literal class references were checked against the bounded OS sample inventory. No live rendering or independent MapLibre runtime validation is claimed. Preserve the OS data attribution; font assets may have separate licence obligations.
