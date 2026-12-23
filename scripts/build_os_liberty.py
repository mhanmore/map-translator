#!/usr/bin/env python3
"""Build a Liberty-inspired style for native OS Open Zoomstack vector tiles."""

from __future__ import annotations

import argparse
from copy import deepcopy
import json
from pathlib import Path


LIBERTY_REVISION = "006ea5796803ba2df4330888836cb0a8f17473b4"
LIBERTY_URL = (
    "https://github.com/hyperknot/openfreemap-styles/blob/"
    f"{LIBERTY_REVISION}/styles/liberty/style.json"
)
OS_STYLE_REVISION = "d23143b4a36435680eda99b4febb3187398f594f"


def native_type(*values: str) -> list:
    return ["match", ["get", "type"], list(values), True, False]


def nonblank(field: str) -> list:
    return ["all", ["has", field], ["!=", ["get", field], ""]]


def road_filter(level: int, road_type: str) -> list:
    return ["all", ["==", ["get", "level"], level], ["==", ["get", "type"], road_type]]


def correlation(status: str, evidence: list[str], note: str) -> dict:
    return {
        "map-translator:correlation": status,
        "map-translator:evidence": evidence,
        "map-translator:note": note,
    }


def builder(liberty: dict):
    templates = {layer["id"]: layer for layer in liberty["layers"]}

    def adapt(template_id: str, layer_id: str, source_layer: str, *,
              filter_value=None, status="direct", evidence=None, note="",
              minzoom="inherit", maxzoom="inherit", layout=None, paint=None) -> dict:
        layer = deepcopy(templates[template_id])
        layer["id"] = layer_id
        layer["source"] = "zoomstack"
        layer["source-layer"] = source_layer
        if filter_value is None:
            layer.pop("filter", None)
        else:
            layer["filter"] = filter_value
        if minzoom != "inherit":
            if minzoom is None:
                layer.pop("minzoom", None)
            else:
                layer["minzoom"] = minzoom
        if maxzoom != "inherit":
            if maxzoom is None:
                layer.pop("maxzoom", None)
            else:
                layer["maxzoom"] = maxzoom
        if layout:
            layer.setdefault("layout", {}).update(layout)
        if paint:
            layer.setdefault("paint", {}).update(paint)
        layer["metadata"] = correlation(status, evidence or [], note)
        return layer

    return templates, adapt


def build_style(liberty: dict, tile_url: str) -> dict:
    templates, adapt = builder(liberty)
    layers = []

    background = deepcopy(templates["background"])
    background["metadata"] = correlation(
        "direct", [], "Liberty background retained without a data predicate."
    )
    layers.append(background)
    layers.append(adapt(
        "water", "sea", "sea", evidence=["CW-117"],
        note="World-covering sea foundation; kept below all land geometry.",
    ))
    layers.append(adapt(
        "landuse_residential", "urban-areas", "urban_areas",
        status="cartographic_approximation", evidence=["CW-027"],
        note="Neutral urban backdrop only; no residential meaning is asserted.",
        maxzoom=None,
    ))
    layers.append(adapt(
        "landcover_sand", "foreshore", "foreshore",
        status="cartographic_approximation", evidence=["CW-111"],
        note="Liberty sand colour used for native foreshore geometry; sand is not inferred.",
        paint={"fill-opacity": 0.55},
    ))
    layers.extend([
        adapt(
            "park", "national-parks", "national_parks", evidence=["CW-030"],
            note="National park polygons correspond directly to the target park purpose.",
        ),
        adapt(
            "park_outline", "national-parks-outline", "national_parks", evidence=["CW-030"],
            note="Outline paired with the national park fill.",
        ),
        adapt(
            "landcover_wood", "woodland", "woodland", evidence=["CW-021", "CW-111"],
            note="Native woodland geometry shown with Liberty wood treatment.",
        ),
        adapt(
            "park", "public-parks", "greenspaces",
            filter_value=["==", ["get", "type"], "Public Park Or Garden"],
            status="cartographic_approximation", evidence=["CW-030"],
            note="Useful park depiction; protected-area equivalence is not asserted.",
        ),
        adapt(
            "park_outline", "public-parks-outline", "greenspaces",
            filter_value=["==", ["get", "type"], "Public Park Or Garden"],
            status="cartographic_approximation", evidence=["CW-030"],
            note="Outline paired with the provisional public-park depiction.",
        ),
        adapt(
            "landuse_cemetery", "cemeteries", "greenspaces",
            filter_value=["==", ["get", "type"], "Cemetery"],
            evidence=["CW-024", "CW-112"],
            note="Exact observed cemetery category.",
        ),
        adapt(
            "landuse_pitch", "sports-and-recreation", "greenspaces",
            filter_value=native_type(
                "Bowling Green", "Golf Course", "Other Sports Facility", "Play Space",
                "Playing Field", "Tennis Court",
            ),
            status="cartographic_approximation", evidence=["CW-026"],
            note="Broad recreation depiction; target pitch semantics are not asserted.",
        ),
        adapt(
            "landcover_grass", "other-greenspaces", "greenspaces",
            filter_value=native_type(
                "Allotments Or Community Growing Spaces", "Religious Grounds",
            ),
            status="cartographic_approximation", evidence=["CW-023"],
            note="Native green-space geometry shown without assigning a target landcover class.",
        ),
        adapt(
            "landuse_school", "education-sites", "sites",
            filter_value=["==", ["get", "type"], "Education"],
            status="cartographic_approximation", evidence=["CW-028"],
            note="Education is broader than school; Liberty colour is used only for depiction.",
        ),
        adapt(
            "landuse_hospital", "medical-sites", "sites",
            filter_value=["==", ["get", "type"], "Medical Care"],
            status="cartographic_approximation", evidence=["CW-025"],
            note="Medical care is broader than hospital; Liberty colour is used only for depiction.",
        ),
    ])

    buildings_2d = adapt(
        "building", "buildings-2d", "buildings", evidence=["CW-110"],
        note="Native building footprints; no use or height fields are inferred.",
    )
    layers.append(buildings_2d)
    layers.append(adapt(
        "building-3d", "buildings-illustrative-3d", "buildings",
        status="cartographic_approximation", evidence=["CW-015", "CW-016", "CW-110"],
        note="Nominal OS style convention: 0 m at z14 to 8 m at z15; not measured height.",
        filter_value=None,
        paint={
            "fill-extrusion-base": 0,
            "fill-extrusion-height": ["interpolate", ["linear"], ["zoom"], 14, 0, 15, 8],
        },
    ))
    layers.append(adapt(
        "boundary_3", "contours", "contours",
        status="native_supplement", evidence=[],
        note="No Liberty contour equivalent; native contours use a subdued supplemental line.",
        filter_value=None, minzoom=10,
        paint={
            "line-color": "rgba(138, 119, 96, 0.35)",
            "line-width": ["interpolate", ["linear"], ["zoom"], 10, 0.25, 16, 0.7],
            "line-opacity": 0.65,
        },
    ))

    ordinary_rail = ["!=", ["get", "type"], "Tunnel"]
    tunnel_rail = ["==", ["get", "type"], "Tunnel"]
    layers.extend([
        adapt(
            "road_major_rail", "rail", "rail", filter_value=ordinary_rail,
            status="conditional", evidence=["CW-066"],
            note="Broad rail family retained; service and transit distinctions are unavailable.",
        ),
        adapt(
            "road_major_rail_hatching", "rail-hatching", "rail", filter_value=ordinary_rail,
            status="conditional", evidence=["CW-066"],
            note="Liberty hatching applied to the broad native rail family.",
        ),
        adapt(
            "tunnel_major_rail", "rail-tunnels", "rail", filter_value=tunnel_rail,
            evidence=["CW-058", "CW-066"], note="Exact native Tunnel category.",
        ),
        adapt(
            "tunnel_major_rail_hatching", "rail-tunnels-hatching", "rail", filter_value=tunnel_rail,
            evidence=["CW-058", "CW-066"], note="Tunnel hatching for the exact native category.",
        ),
        adapt(
            "tunnel_minor", "road-tunnels", "roads",
            filter_value=["==", ["get", "type"], "Tunnels"],
            status="conditional", evidence=["CW-058"],
            note="Tunnel fact is direct; ordinary road class is unavailable on these segments.",
            paint={"line-dasharray": [2, 2], "line-opacity": 0.75},
        ),
        adapt(
            "boundary_2", "national-boundaries", "boundaries",
            filter_value=["==", ["get", "type"], "National"],
            status="ambiguous", evidence=["CW-008", "CW-109"],
            note="National line shown with Liberty boundary treatment; admin level is not emitted.",
        ),
    ])

    road_classes = (
        ("motorway", "Motorway", "road_motorway_casing", "road_motorway", 5, "direct", ["CW-061"]),
        ("primary", "Primary", "road_trunk_primary_casing", "road_trunk_primary", None, "ambiguous", ["CW-065"]),
        ("a-road", "A Road", "road_secondary_tertiary_casing", "road_secondary_tertiary", None, "ambiguous", ["CW-069"]),
        ("b-road", "B Road", "road_secondary_tertiary_casing", "road_secondary_tertiary", None, "ambiguous", ["CW-067"]),
        ("minor", "Minor", "road_minor_casing", "road_minor", 11, "ambiguous", ["CW-060"]),
        ("local", "Local", "road_minor_casing", "road_minor", 12, "ambiguous", ["CW-060"]),
        ("restricted", "Restricted", "road_minor_casing", "road_minor", 14, "ambiguous", ["CW-060", "CW-062"]),
    )

    def add_road_level(level: int):
        for suffix, source_type, casing_template, _, minzoom, status, evidence in road_classes:
            layers.append(adapt(
                casing_template, f"roads-{level}-{suffix}-casing", "roads",
                filter_value=road_filter(level, source_type), minzoom=minzoom,
                status=status, evidence=evidence + ["CW-057"],
                note=(
                    f"Native {source_type} at relative drawing level {level}; "
                    "the Liberty tier is a visual approximation unless marked direct."
                ),
            ))
        layers.append(adapt(
            "road_minor_casing", f"roads-{level}-guided-busway-casing", "roads",
            filter_value=road_filter(level, "Guided Busway"), minzoom=11,
            status="native_supplement", evidence=[],
            note=f"Native Guided Busway at relative drawing level {level}; no OMT class is inferred.",
        ))
        for suffix, source_type, _, inner_template, minzoom, status, evidence in road_classes:
            layers.append(adapt(
                inner_template, f"roads-{level}-{suffix}", "roads",
                filter_value=road_filter(level, source_type), minzoom=minzoom,
                status=status, evidence=evidence + ["CW-057"],
                note=(
                    f"Native {source_type} at relative drawing level {level}; "
                    "positive level is not classified as a bridge."
                ),
            ))
        layers.append(adapt(
            "road_minor", f"roads-{level}-guided-busway", "roads",
            filter_value=road_filter(level, "Guided Busway"), minzoom=11,
            status="native_supplement", evidence=[],
            note=f"Native Guided Busway centreline at relative drawing level {level}.",
            paint={"line-color": "#8b6ea8"},
        ))

    add_road_level(0)
    layers.extend([
        adapt(
            "water", "surface-water", "surfacewater", evidence=["CW-117"],
            note="Bounded surface water is promoted above ordinary level-0 geometry.",
        ),
        adapt(
            "waterway_other", "waterlines", "waterlines",
            filter_value=native_type("National", "Regional", "District", "Local"),
            status="ambiguous", evidence=["CW-119"],
            note="Native water hierarchy lines shown without assigning river or stream class.",
        ),
    ])
    add_road_level(1)
    add_road_level(2)

    major_roads = native_type("Motorway", "Primary", "A Road", "B Road")
    minor_roads = native_type("Minor", "Local", "Restricted")
    layers.extend([
        adapt(
            "highway-name-major", "major-road-names", "roads",
            filter_value=["all", major_roads, nonblank("name")],
            status="conditional", evidence=["CW-087", "CW-116"],
            note="Native road names on fragmented source lines; duplicate placement remains possible.",
            layout={"text-field": ["get", "name"]},
        ),
        adapt(
            "highway-name-minor", "minor-road-names", "roads",
            filter_value=["all", minor_roads, nonblank("name")],
            status="conditional", evidence=["CW-087", "CW-116"],
            note="Native minor/local names; source fragmentation may repeat labels.",
            layout={"text-field": ["get", "name"]},
        ),
        adapt(
            "highway-shield-non-us", "road-references", "roads",
            filter_value=["all", major_roads, nonblank("number"), ["<=", ["length", ["get", "number"]], 6]],
            status="cartographic_approximation", evidence=["CW-094", "CW-095"],
            note="Uses native number directly; reference formatting and line placement remain provisional.",
            layout={
                "icon-image": ["concat", "road_", ["to-string", ["length", ["get", "number"]]]],
                "text-field": ["get", "number"],
            },
        ),
        adapt(
            "airport", "airports", "airports", filter_value=nonblank("name"),
            status="adapted_style", evidence=["CW-001", "CW-002"],
            note="Liberty normally requires IATA; native named airport points are shown by adaptation.",
            layout={"text-field": ["get", "name"]},
        ),
        adapt(
            "poi_transit", "railway-stations", "railwaystations",
            filter_value=["all", ["==", ["get", "type"], "Railway Station"], nonblank("name")],
            status="adapted_style", evidence=["CW-045", "CW-047"],
            note="Native station point shown without target POI rank.",
            layout={"icon-image": "rail", "text-field": ["get", "name"]},
        ),
        adapt(
            "water_name_point_label", "water-names", "names",
            filter_value=["all", ["==", ["get", "type"], "Water"], nonblank("name1")],
            evidence=["CW-097", "CW-118"], note="Native Water point names.",
            layout={"text-field": ["get", "name1"]},
        ),
    ])

    place_layers = (
        ("country-names", "Country", "label_country_1", None, "direct", ["CW-034", "CW-038"]),
        ("capital-names", "Capital", "label_city_capital", 3, "conditional", ["CW-031", "CW-038"]),
        ("city-names", "City", "label_city", 3, "direct", ["CW-032", "CW-038"]),
        ("town-names", "Town", "label_town", 6, "direct", ["CW-036", "CW-038"]),
        ("village-names", ("Village", "Hamlet"), "label_village", 9, "conditional", ["CW-037", "CW-038"]),
        ("small-settlement-names", "Small Settlements", "label_other", 10, "conditional", ["CW-040"]),
        ("suburban-area-names", "Suburban Area", "label_other", 10, "conditional", ["CW-040"]),
        ("national-park-names", "National Park", "label_other", 7, "conditional", ["CW-030"]),
        ("greenspace-names", "Greenspace", "label_other", 13, "conditional", ["CW-040"]),
        ("site-names", "Sites", "label_other", 13, "conditional", ["CW-040"]),
        ("landform-names", "Landform", "label_other", 9, "native_supplement", []),
        ("woodland-names", "Woodland", "label_other", 11, "conditional", ["CW-040"]),
    )
    for layer_id, source_type, template, minzoom, status, evidence in place_layers:
        values = source_type if isinstance(source_type, tuple) else (source_type,)
        layers.append(adapt(
            template, layer_id, "names",
            filter_value=["all", native_type(*values), nonblank("name1")],
            minzoom=minzoom, status=status, evidence=evidence,
            note="Native name category shown without population rank or inferred aliases.",
            layout={"text-field": ["get", "name1"]},
        ))

    return {
        "version": 8,
        "name": "OS Open Zoomstack — Liberty adaptation",
        "metadata": {
            "map-translator:profile": "adapted_style",
            "map-translator:purpose": "Liberty-inspired cartography over native OS Open Zoomstack MVT.",
            "map-translator:liberty-revision": LIBERTY_REVISION,
            "map-translator:liberty-source": LIBERTY_URL,
            "map-translator:liberty-licence": (
                "Liberty code BSD 3-Clause and design CC BY 4.0; "
                "see the pinned upstream LICENSE.md."
            ),
            "map-translator:os-style-evidence-revision": OS_STYLE_REVISION,
            "map-translator:rules": "../rules/phase-2-mappings.yml",
            "map-translator:limitations": [
                "This is a native-source style adaptation, not an OpenMapTiles-compatible tile source.",
                "Ambiguous road tiers are visual approximations and positive road levels are not bridge classifications.",
                "Building extrusion is a nominal style convention, not measured height.",
                "Ranks, IATA, access, surface, ramp, one-way and missing POI facts are not invented.",
            ],
        },
        "center": [-0.125, 51.52],
        "zoom": 13,
        "sources": {
            "zoomstack": {
                "type": "vector",
                "tiles": [tile_url],
                "minzoom": 0,
                "maxzoom": 14,
                "attribution": "Contains OS data © Crown copyright and database right 2026.",
            }
        },
        "glyphs": liberty.get("glyphs", "").replace("__TILEJSON_DOMAIN__", "tiles.openfreemap.org"),
        "sprite": liberty.get("sprite", "").replace("__TILEJSON_DOMAIN__", "tiles.openfreemap.org"),
        "layers": layers,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--liberty", type=Path, required=True, help="pinned Liberty style.json")
    parser.add_argument("--output", type=Path, required=True, help="generated OS style path")
    parser.add_argument(
        "--tile-url", default="http://127.0.0.1:3000/zoomstack/{z}/{x}/{y}",
        help="XYZ URL for the native Zoomstack vector source",
    )
    args = parser.parse_args(argv)
    liberty = json.loads(args.liberty.read_text())
    if liberty.get("version") != 8:
        parser.error("Liberty input must be a MapLibre v8 style")
    style = build_style(liberty, args.tile_url)
    args.output.write_text(json.dumps(style, indent=2, ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
