#!/usr/bin/env python3
"""Inventory MapLibre style dependencies without fetching map tiles."""

from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from pathlib import Path


TOKEN = re.compile(r"\{([^{}]+)\}")
OPERATORS = {
    "!", "!=", "%", "*", "+", "-", "/", "<", "<=", "==", ">", ">=",
    "abs", "all", "any", "at", "boolean", "case", "coalesce", "concat",
    "downcase", "format", "get", "geometry-type", "has", "in", "index-of",
    "interpolate", "let", "length", "literal", "match", "max", "min", "number",
    "step", "string", "to-boolean", "to-color", "to-number", "to-string",
    "typeof", "upcase", "var", "within", "zoom",
}
LEGACY_COMPARISONS = {"==", "!=", ">", ">=", "<", "<=", "in", "!in", "has", "!has"}


def _impact(section: str, name: str) -> str:
    if section == "filter":
        return "visibility"
    if name in {"text-field", "text-font", "text-transform"}:
        return "label_content"
    if name in {"symbol-sort-key", "line-sort-key", "fill-sort-key", "circle-sort-key"}:
        return "sort_order"
    if name in {"icon-image", "text-optional", "icon-optional", "visibility"}:
        return "symbol_visibility"
    return "appearance"


def _record(result: list, field: str | None, operator: str, path: str, impact: str, dynamic=False):
    result.append({"field": field, "operator": operator, "path": path,
                   "impact": impact, "dynamic": dynamic})


def _walk(value, path: str, impact: str, refs: list, operators: set, unsupported: list):
    if isinstance(value, dict):
        for key, child in value.items():
            _walk(child, f"{path}/{key}", impact, refs, operators, unsupported)
    elif isinstance(value, list):
        if not value:
            return
        op = value[0] if isinstance(value[0], str) else None
        if (impact == "visibility" and path.startswith("/filter/")
                and op in LEGACY_COMPARISONS and len(value) > 1
                and isinstance(value[1], str)):
            _legacy(value, path, refs)
            return
        if op in OPERATORS:
            operators.add(op)
            if op in {"get", "has"}:
                field = value[1] if len(value) > 1 and isinstance(value[1], str) else None
                _record(refs, field, op, path, impact, field is None or len(value) > 2)
            elif op == "var":
                _record(refs, None, "var", path, impact, True)
            elif op == "geometry-type":
                _record(refs, "$type", op, path, impact)
            elif op == "literal":
                return
            for i, child in enumerate(value[1:], 1):
                _walk(child, f"{path}/{i}", impact, refs, operators, unsupported)
        elif op and len(value) > 1 and any(isinstance(v, list) for v in value[1:]):
            unsupported.append({"operator": op, "path": path})
            for i, child in enumerate(value[1:], 1):
                _walk(child, f"{path}/{i}", impact, refs, operators, unsupported)
        else:
            for i, child in enumerate(value):
                _walk(child, f"{path}/{i}", impact, refs, operators, unsupported)
    elif isinstance(value, str):
        # Mapbox token substitution is valid only in style property strings.
        for match in TOKEN.finditer(value):
            _record(refs, match.group(1), "property_token", path, impact)


def _legacy(value, path: str, refs: list):
    if not isinstance(value, list) or not value:
        return
    op = value[0]
    if op in {"all", "any", "none"}:
        for i, child in enumerate(value[1:], 1):
            _legacy(child, f"{path}/{i}", refs)
    elif op in LEGACY_COMPARISONS and len(value) > 1 and isinstance(value[1], str):
        _record(refs, "$type" if value[1] == "$type" else value[1],
                f"legacy_{op}", path, "visibility")


def _literal_domains(value, domains: dict, legacy_filter=False):
    if isinstance(value, dict):
        for child in value.values():
            _literal_domains(child, domains, legacy_filter)
    elif isinstance(value, list) and value:
        op = value[0]
        if legacy_filter and op in LEGACY_COMPARISONS and len(value) > 2 and isinstance(value[1], str):
            for literal in value[2:]:
                if isinstance(literal, (str, int, float, bool)) or literal is None:
                    domains[value[1]].add(json.dumps(literal, sort_keys=True))
        if op in {"==", "!=", "<", "<=", ">", ">=", "in", "!in"} and len(value) > 2:
            sides = [(value[1], value[2:]), (value[2], [value[1]])]
            for side, literals in sides:
                if isinstance(side, list) and len(side) >= 2 and side[0] in {"get", "has"} and isinstance(side[1], str):
                    for literal in literals:
                        if isinstance(literal, (str, int, float, bool)) or literal is None:
                            domains[side[1]].add(json.dumps(literal, sort_keys=True))
        elif op == "match" and len(value) > 3 and isinstance(value[1], list):
            side = value[1]
            if len(side) >= 2 and side[0] == "get" and isinstance(side[1], str):
                for literal in value[2:-1:2]:
                    for item in literal if isinstance(literal, list) else [literal]:
                        if isinstance(item, (str, int, float, bool)) or item is None:
                            domains[side[1]].add(json.dumps(item, sort_keys=True))
        for child in value[1:]:
            _literal_domains(child, domains, legacy_filter)


def audit(style: dict, name: str, upstream_url: str) -> dict:
    layers = []
    requirements = defaultdict(lambda: {"fields": set(), "values": defaultdict(set), "layer_ids": []})
    for order, layer in enumerate(style.get("layers", [])):
        refs, operators, unsupported = [], set(), []
        domains = defaultdict(set)
        sections = {}
        for section in ("filter", "layout", "paint"):
            if section not in layer:
                continue
            props = layer[section] if section != "filter" else {"filter": layer[section]}
            sections[section] = list(props)
            for prop, value in props.items():
                path = f"/{section}/{prop}"
                if section == "filter" and isinstance(value, list) and len(value) > 1 and isinstance(value[1], str) and value[0] in LEGACY_COMPARISONS:
                    _legacy(value, path, refs)
                else:
                    _walk(value, path, _impact(section, prop), refs, operators, unsupported)
                _literal_domains(value, domains, section == "filter")
        source_layer = layer.get("source-layer")
        if source_layer:
            item = requirements[source_layer]
            item["layer_ids"].append(layer["id"])
            item["fields"].update(r["field"] for r in refs if r["field"] and r["field"] != "$type")
            for field, values in domains.items():
                item["values"][field].update(values)
        layers.append({
            "id": layer["id"], "order": order, "type": layer["type"],
            "source": layer.get("source"), "source_layer": source_layer,
            "minzoom": layer.get("minzoom"), "maxzoom": layer.get("maxzoom"),
            "visibility": layer.get("layout", {}).get("visibility", "visible"),
            "sections": sections, "filter": layer.get("filter"),
            "property_references": refs, "operators": sorted(operators),
            "literal_domains": {k: [json.loads(v) for v in sorted(vals)] for k, vals in sorted(domains.items())},
            "unsupported_expressions": unsupported,
            "icon_image": layer.get("layout", {}).get("icon-image"),
            "text_field": layer.get("layout", {}).get("text-field"),
        })
    return {
        "name": name, "upstream_url": upstream_url,
        "version": style.get("version"), "name_in_style": style.get("name"),
        "sources": style.get("sources", {}), "glyphs": style.get("glyphs"),
        "sprite": style.get("sprite"), "imports": style.get("imports", []),
        "layers": layers,
        "source_layer_requirements": {
            k: {"layer_ids": v["layer_ids"], "fields": sorted(v["fields"]),
                "literal_domains": {f: [json.loads(x) for x in sorted(vals)] for f, vals in sorted(v["values"].items())}}
            for k, v in sorted(requirements.items())
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--style", action="append", required=True, metavar="NAME=PATH")
    parser.add_argument("--upstream-base", required=True, help="Pinned upstream directory URL")
    parser.add_argument("--retrieved-date", help="UTC retrieval date, YYYY-MM-DD")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    styles = []
    for spec in args.style:
        name, sep, path = spec.partition("=")
        if not sep:
            parser.error("--style must be NAME=PATH")
        styles.append(audit(json.loads(Path(path).read_text()), name,
                            f"{args.upstream_base.rstrip('/')}/{name}/style.json"))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps({"retrieved_date": args.retrieved_date, "styles": styles},
                                      indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
