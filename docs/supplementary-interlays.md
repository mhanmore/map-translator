# Supplementary vector sources and interlays

Extend OS-Liberty without changing the native Zoomstack schema. Keep supplementary sources independently configurable and optional; preserve a working OS-only style. This is a design specification, not an implemented integration.

## Public rights of way

Use Natural England's aggregated Public Rights of Way network as the initial England-wide source (subject to coverage, release and licence verification). Source documentation: https://designatedsites.naturalengland.org.uk/GreenInfrastructure/UserGuide/GreenInfrastructureModules.aspx (module 3.1). Retain source attribution and release metadata. Normalise line geometry and route class (footpath, bridleway, restricted byway, byway open to all traffic, unknown), retaining authority and route reference where available. Do not equate legal rights of way with all physical paths or infer paths from gaps in greenspace polygons. Missing coverage must not be interpreted as absence of rights.

Initial display thresholds: z12 for bridleways and byways, z13 for footpaths, increasing legibility at z14–16. Use restrained Liberty-like dashed line styling, with distinct patterns rather than colour alone; avoid labels by default. Review thresholds against rural and urban samples. Place trails above land, greenspace and water fills but below road casings/fills and buildings; do not imply bridge or tunnel levels where absent. Check overlap with native restricted/local roads and avoid visually doubling coincident lines without deleting legally distinct source features.

## INSPIRE cadastral polygon interlay

Reuse the INSPIRE polygon data pipeline from the live planning data repository through a configurable source adapter. Do not hard-code private repository URLs, credentials, deployment addresses or project-specific locations into this public repository. Confirm the upstream endpoint, schema, coverage, update cadence, licence and attribution before implementation. INSPIRE index polygons are indicative title extents, not definitive legal boundaries or ownership evidence.

Render polygon boundaries only, using a MapLibre line layer on polygon geometry (no fill layer, no labels). Use a thin, subdued neutral outline, initially visible at z15, fading in towards z16, with detailed geometry retained through z18+ overzoom where appropriate. Deduplicate identical shared boundary segments for rendering where practical; retain holes and overlapping title boundaries. No opaque or translucent polygon fill. Provide an independent visibility toggle.

## Drawing order (bottom to top)

1. Sea/background, land, urban and greenspace/site fills, foreshore and surface water (preserve native OS water/land compositing).
2. INSPIRE wireframe interlay.
3. Rights of way lines.
4. Native road casings and fills, buildings and other foreground infrastructure, preserving their existing relative order and level-dependent compositing.
5. Labels and symbols.

The interlays must be inserted into the style layer array, not added as a topmost overlay. Inspect all native road passes, including tunnels and level-zero roads: where the native water/road sequence prevents a single insertion point above every fill and below every road, prioritise correct native compositing and explicitly test whether masking or a separate pass is necessary. Do not reorder native layers blindly. Use stable layer anchors in the style generator and regression-test ordering.

## Delivery and validation

Expose separate TileJSON/vector tile sources (or compatible local equivalents); reproject source geometry as needed for Web Mercator tiling. Select source tile zoom ranges independently of display zoom; avoid shipping dense cadastral geometry at overview scales. Cache/version source releases, preserve attribution, and avoid embedding credentials. Validate at representative rural paths, urban parks, dense cadastral areas, roads, buildings, water crossings and tile boundaries. Compare source-on/off screenshots at z12–18, check performance and verify no polygon fill or cadastral lines drawn over roads/buildings. Exact thresholds and line widths are provisional pending visual testing. Upstream INSPIRE integration contract remains to be verified.
