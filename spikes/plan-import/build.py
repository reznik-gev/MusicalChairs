"""Turn Claude's answers about a plan into a Musical Chairs changeset: step 3 of the import.

Claude doesn't write coordinates. It says which segments from findlines.py are walls, what each
gap is, and how to read the scale, in an answers file:

    {
      "lines": "plan.lines.json",
      "scale": {"mm": 32000, "across": [21, 22]},      # two parallel walls this far apart
           or {"mm": 5000, "along": [18, 19, 20]},     # these segments end to end span this
      "walls": [3, 4, 5, ...],                          # segment numbers that are walls
      "gaps": {"g3": "window", "g6": "door", "g9": "passage", "g2": "wall"},
      "wall_height_mm": 3000                            # optional
    }

A gap's kinds: "door", "window", "passage" (an opening with no door) and "wall" (the line finder
broke one wall in two). Gaps left out aren't openings, and the walls on either side stay apart.

This script then works out the geometry: it joins each wall's pieces across its openings, meets
walls at corners and T-junctions, turns pixels into millimetres (y pointing north, the origin at
the plan's south-west corner) and writes the changeset's operations.

Run: uv run python build.py <answers.json> [--out ops.json]
"""

import argparse
import json
import math
import uuid
from pathlib import Path
from typing import Any

import numpy as np

KINDS = {"door", "window", "passage", "wall"}
SNAP = 1.5  # a wall's end within this many thicknesses of another wall meets it


def cross(u: np.ndarray, v: np.ndarray) -> float:
    """The 2D cross product: how far v turns left of u."""
    return float(u[0] * v[1] - u[1] * v[0])


def direction(s: dict[str, Any]) -> tuple[np.ndarray, np.ndarray, float]:
    a, b = np.array(s["a"], float), np.array(s["b"], float)
    length = float(np.linalg.norm(b - a))
    return a, (b - a) / length, length


def scale(answers: dict[str, Any], segments: list[dict[str, Any]]) -> float:
    """Millimetres per unit of the plan file (pixel or PDF point)."""
    spec = answers["scale"]
    if "across" in spec:
        i, j = spec["across"]
        a, u, _ = direction(segments[i])
        c = np.array(segments[j]["a"], float)
        units = abs(float(cross(u, c - a)))
    else:
        ids = spec["along"]
        a, u, _ = direction(segments[ids[0]])
        ts = [float(np.dot(np.array(segments[n][end], float) - a, u)) for n in ids for end in ("a", "b")]
        units = max(ts) - min(ts)
    return spec["mm"] / units


def chains(answers: dict[str, Any], lines: dict[str, Any]) -> list[dict[str, Any]]:
    """Wall segments joined across the gaps between them into whole walls, in file units, each
    with its openings as (offset from the wall's start, width, kind)."""
    segments, gaps = lines["segments"], lines["gaps"]
    walls = set(answers["walls"])
    kinds = {int(k.lstrip("g")): v for k, v in answers.get("gaps", {}).items()}
    for k, v in kinds.items():
        if v not in KINDS:
            raise SystemExit(f"g{k}: unknown kind {v!r}; use one of {sorted(KINDS)}")
    links: dict[int, list[tuple[int, int]]] = {n: [] for n in walls}
    for g, kind in kinds.items():
        i, j = gaps[g]["between"]
        if i in walls and j in walls:
            links[i].append((j, g))
            links[j].append((i, g))
    seen: set[int] = set()
    found = []
    for start in sorted(walls):
        if start in seen:
            continue
        group, todo = [], [start]
        while todo:
            n = todo.pop()
            if n in seen:
                continue
            seen.add(n)
            group.append(n)
            todo += [m for m, _ in links[n]]
        a, u, _ = direction(segments[group[0]])
        ts = [float(np.dot(np.array(segments[n][e], float) - a, u)) for n in group for e in ("a", "b")]
        lo, hi = min(ts), max(ts)
        # the line through all pieces: their length-weighted average offset across the wall
        normal = np.array([-u[1], u[0]])
        lengths = [direction(segments[n])[2] for n in group]
        across = sum(float(np.dot((np.array(segments[n]["a"], float) + np.array(segments[n]["b"], float)) / 2 - a, normal)) * w for n, w in zip(group, lengths, strict=True)) / sum(lengths)
        base = a + normal * across
        thickness = sum(segments[n]["thickness"] * w for n, w in zip(group, lengths, strict=True)) / sum(lengths)
        openings = []
        for g in {g for n in group for _, g in links[n]}:
            if kinds[g] == "wall":
                continue
            t0 = float(np.dot(np.array(gaps[g]["a"], float) - a, u))
            t1 = float(np.dot(np.array(gaps[g]["b"], float) - a, u))
            openings.append((min(t0, t1) - lo, abs(t1 - t0), kinds[g]))
        found.append({"a": base + u * lo, "b": base + u * hi, "thickness": thickness, "openings": sorted(openings), "segments": sorted(group)})
    return found


def meet(walls: list[dict[str, Any]]) -> None:
    """Move each wall end that stops just short of (or just past) another wall onto that wall's
    centre line, so corners and T-junctions close. Openings keep their place along the wall."""
    for w in walls:
        for end in ("a", "b"):
            p = w[end]
            other_end = w["b" if end == "a" else "a"]
            u = (p - other_end) / np.linalg.norm(p - other_end)
            best = None
            for v in walls:
                if v is w:
                    continue
                va, vb = v["a"], v["b"]
                d = vb - va
                denom = float(cross(u, d))
                if abs(denom) < 0.2:  # nearly parallel
                    continue
                # where the wall's line crosses v's centre line
                s = float(cross(va - p, d)) / denom
                t = float(cross(va - p, u)) / denom
                reach = SNAP * max(w["thickness"], v["thickness"])
                if abs(s) <= reach and -reach / np.linalg.norm(d) <= t <= 1 + reach / np.linalg.norm(d):
                    if best is None or abs(s) < abs(best):
                        best = s
            if best is not None:
                w[end] = p + u * best
                if end == "a":  # openings are measured from a, which moved -best along the wall
                    w["openings"] = [(o + best, width, kind) for o, width, kind in w["openings"]]


def build(answers: dict[str, Any], lines: dict[str, Any]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    mm = scale(answers, lines["segments"])
    walls = chains(answers, lines)
    meet(walls)
    # Straighten a tilted plan: turn it back by the tilt findlines.py measured, about the
    # middle of the file, as findlines.py did before finding the walls.
    tilt = -math.radians(lines.get("tilt_deg", 0.0))
    cx, cy = lines["size"][0] / 2, lines["size"][1] / 2
    turn = np.array([[math.cos(tilt), math.sin(tilt)], [-math.sin(tilt), math.cos(tilt)]])
    for w in walls:
        for end in ("a", "b"):
            w[end] = turn @ (w[end] - (cx, cy)) + (cx, cy)
    points = np.array([p for w in walls for p in (w["a"], w["b"])])
    x0, y1 = points[:, 0].min(), points[:, 1].max()

    def to_mm(p: np.ndarray) -> list[int]:  # file units, y down -> mm, y up, origin south-west
        return [round((p[0] - x0) * mm), round((y1 - p[1]) * mm)]

    height = answers.get("wall_height_mm", 3000)
    ops: list[dict[str, Any]] = []
    for w in walls:
        wall_id = str(uuid.uuid4())
        a, b = to_mm(w["a"]), to_mm(w["b"])
        if a == b:
            continue
        thickness = int(min(600, max(50, round(w["thickness"] * mm / 10) * 10)))
        ops.append({"op": "add", "kind": "wall", "id": wall_id, "data": {"a": a, "b": b, "thickness_mm": thickness, "height_mm": height}})
        length = math.dist(a, b)
        for offset, width, kind in w["openings"]:
            offset_mm, width_mm = max(0, round(offset * mm)), round(width * mm)
            width_mm = min(width_mm, round(length) - offset_mm)
            if width_mm <= 0:
                continue
            data: dict[str, Any] = {"wall_id": wall_id, "offset_mm": offset_mm, "width_mm": width_mm}
            if kind == "window":
                data |= {"type": "window", "height_mm": 1500, "sill_mm": 900, "swing": "none"}
            else:
                data |= {"type": "door", "height_mm": 2100, "swing": "left_in" if kind == "door" else "none"}
            ops.append({"op": "add", "kind": "opening", "id": str(uuid.uuid4()), "data": data})
    summary = {
        "mm_per_unit": mm,
        "walls": sum(op["kind"] == "wall" for op in ops),
        "doors": sum(op["kind"] == "opening" and op["data"]["type"] == "door" and op["data"]["swing"] != "none" for op in ops),
        "passages": sum(op["kind"] == "opening" and op["data"]["swing"] == "none" and op["data"]["type"] == "door" for op in ops),
        "windows": sum(op["kind"] == "opening" and op["data"]["type"] == "window" for op in ops),
        "size_m": [round(float((points[:, 0].max() - x0) * mm) / 1000, 2), round(float((y1 - points[:, 1].min()) * mm) / 1000, 2)],
    }
    summary["scale_check"] = scale_check(ops)
    return ops, summary


def scale_check(ops: list[dict[str, Any]]) -> dict[str, Any]:
    """Sizes that real buildings keep within known ranges, to catch a wrong scale: a door with a
    swing is 700 to 1200 mm wide, and an inner wall 70 to 300 mm thick. The middle value of
    each is compared, so a few odd ones don't matter."""
    doors = sorted(op["data"]["width_mm"] for op in ops if op["kind"] == "opening" and op["data"]["swing"] not in ("none",) and op["data"]["type"] == "door")
    walls = sorted(op["data"]["thickness_mm"] for op in ops if op["kind"] == "wall")
    check: dict[str, Any] = {"door_width_mm": None, "wall_thickness_mm": None, "looks_wrong": []}
    if doors:
        check["door_width_mm"] = {"middle": doors[len(doors) // 2], "smallest": doors[0], "largest": doors[-1]}
        middle = doors[len(doors) // 2]
        if not 700 <= middle <= 1200:
            check["looks_wrong"].append(f"doors are mostly {middle} mm wide; real doors are 700 to 1200 mm")
    if walls:
        thinnest = walls[len(walls) // 4]  # inner walls are usually the thinner ones
        check["wall_thickness_mm"] = {"thinner_quarter": thinnest, "middle": walls[len(walls) // 2]}
        if not 70 <= thinnest <= 300:
            check["looks_wrong"].append(f"inner walls are about {thinnest} mm thick; real ones are 70 to 300 mm")
    return check


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("answers", type=Path)
    parser.add_argument("--out", type=Path, help="default: <answers>.ops.json")
    args = parser.parse_args()
    answers = json.loads(args.answers.read_text())
    lines = json.loads((args.answers.parent / answers["lines"]).read_text())
    ops, summary = build(answers, lines)
    out = args.out or args.answers.with_suffix(".ops.json")
    out.write_text(json.dumps({"ops": ops, "summary": summary}, indent=1))
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
