# Candidate coverage diagnostic

[`os-candidate-coverage.json`](os-candidate-coverage.json) is a standalone MapLibre v8 diagnostic style consuming the **original OS Open Zoomstack 2026-12 vector tiles**, not translated OpenMapTiles tiles. It answers how much of the source map can be drawn from the Phase 1 candidate feature families. It does not demonstrate schema compatibility or any verified spatial match.

The companion HTML viewer offers both JSON styles in this directory through its **Map style** selector. Serve the directory over HTTP so the browser can load a selected JSON file; the viewer preserves its configured Zoomstack source when switching styles. The optional side-by-side comparison loads the official hosted Liberty style against its native OpenMapTiles/OSM source and synchronises both viewports; it therefore requires internet access and carries separate OpenFreeMap and OpenStreetMap attribution.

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

## Liberty adaptation

[`OS-liberty.json`](OS-liberty.json) applies the pinned OpenFreeMap Liberty visual language to the native Zoomstack schema. It is an adapted source style, not evidence that Zoomstack implements the OpenMapTiles schema. Each data layer records whether its correlation is direct, conditional, ambiguous, a cartographic approximation or a native supplement.

The style keeps the sea foundation below land, promotes bounded surface water above ordinary level-0 geometry, and draws native road levels 1 and 2 afterwards. Positive road levels preserve relative drawing order but are not classified as bridges. Motorway is the only direct road-tier correlation; the other Liberty-like road tiers remain visibly tagged approximations. The z14–15 building extrusion is the original OS nominal convention and does not represent measured height.

The example source URL expects a local vector-tile endpoint. Update `sources.zoomstack.tiles[0]` for the actual server. Glyphs and sprites use OpenFreeMap resources and retain their separate upstream licensing obligations.

To regenerate the style from the pinned Liberty input:

```sh
python3 scripts/build_os_liberty.py \
  --liberty path/to/pinned/liberty/style.json \
  --output styles/OS-liberty.json
```
