"""How well findlines.py did on the Northwind floors, against the true walls and openings.

This checks the line finder on its own, before Claude names anything. It uses the true mapping
from millimetres to the file's pixels or points (meta.json); in the real import, the scale comes
from the plan's own dimensions or scale bar, and is checked on day 3.

- found: share of the true walls' length (openings left out) that a segment lies along;
- extra: share of the segments' length that isn't on any true wall (the scale bar, for example);
- offset: average distance from a segment to the true wall it lies along;
- openings: true doors and windows with a gap of about the right place and width.

Run: uv run python check.py
"""

import json
import math
import sys
from pathlib import Path
from typing import Any

import numpy as np

HERE = Path(__file__).parent
NORTHWIND = HERE / "out" / "northwind"
TRUTH = HERE / "out" / "truth"
NEAR = 100  # mm: a segment within this of a true wall lies along it
STEP = 50  # mm between sample points


def to_mm(matrix: list[list[float]]) -> Any:
    full = np.linalg.inv(np.array([*matrix, [0, 0, 1]]))
    return lambda p: (full @ np.array([p[0], p[1], 1.0]))[:2]


def pieces(floor: dict[str, Any]) -> list[tuple[np.ndarray, np.ndarray]]:
    """Each wall's solid stretches between its openings."""
    found = []
    for w in floor["wall"]:
        a, b = np.array(w["a"], float), np.array(w["b"], float)
        length = float(np.linalg.norm(b - a))
        u = (b - a) / length
        start = 0.0
        for cut in sorted((o["offset_mm"], o["offset_mm"] + o["width_mm"]) for o in floor["opening"] if o["wall_id"] == w["id"]):
            found.append((a + u * start, a + u * cut[0]))
            start = cut[1]
        found.append((a + u * start, b))
    return [(p, q) for p, q in found if np.linalg.norm(q - p) > 1]


def distance(point: np.ndarray, p: np.ndarray, q: np.ndarray) -> float:
    d = q - p
    t = float(np.clip(np.dot(point - p, d) / np.dot(d, d), 0, 1))
    return float(np.linalg.norm(point - (p + t * d)))


def samples(p: np.ndarray, q: np.ndarray) -> list[np.ndarray]:
    n = max(1, int(np.linalg.norm(q - p) // STEP))
    return [p + (q - p) * (i + 0.5) / n for i in range(n)]


def check(floor: dict[str, Any], lines: dict[str, Any], matrix: list[list[float]]) -> dict[str, Any]:
    mm = to_mm(matrix)
    truth = pieces(floor)
    found = [(mm(s["a"]), mm(s["b"])) for s in lines["segments"]]
    truth_points = [pt for p, q in truth for pt in samples(p, q)]
    found_points = [pt for p, q in found for pt in samples(p, q)]
    hit = [min(distance(pt, p, q) for p, q in found) for pt in truth_points]
    near = [min(distance(pt, p, q) for p, q in truth) for pt in found_points]
    on = [d for d in near if d <= NEAR]
    walls = {w["id"]: w for w in floor["wall"]}
    openings_found = 0
    for o in floor["opening"]:
        w = walls[o["wall_id"]]
        a, b = np.array(w["a"], float), np.array(w["b"], float)
        u = (b - a) / np.linalg.norm(b - a)
        middle = a + u * (o["offset_mm"] + o["width_mm"] / 2)
        for g in lines["gaps"]:
            ga, gb = mm(g["a"]), mm(g["b"])
            if np.linalg.norm((ga + gb) / 2 - middle) < 200 and abs(np.linalg.norm(gb - ga) - o["width_mm"]) < 200:
                openings_found += 1
                break
    return {
        "found": sum(d <= NEAR for d in hit) / len(hit),
        "extra": 1 - len(on) / len(near) if near else 0.0,
        "offset_mm": float(np.mean(on)) if on else math.nan,
        "openings": f"{openings_found}/{len(floor['opening'])}",
    }


def main() -> None:
    print(f"{'floor':<16} {'file':<10} {'found':>6} {'extra':>6} {'offset':>7} {'openings':>9}")
    results = {}
    for folder in sorted(NORTHWIND.iterdir()):
        floor = json.loads((TRUTH / f"{folder.name}.json").read_text())
        meta = json.loads((folder / "meta.json").read_text())
        for name in ("clean.png", "rough.jpg", "plan.pdf", "clean-prepared.png", "rough-prepared.jpg"):
            stem = name.rsplit(".", 1)[0]
            lines = json.loads((folder / f"{stem}.lines.json").read_text())
            r = check(floor, lines, meta[name])
            results[f"{folder.name}/{name}"] = r
            print(f"{folder.name:<16} {name:<10} {r['found']:>6.0%} {r['extra']:>6.0%} {r['offset_mm']:>5.0f}mm {r['openings']:>9}")
    (HERE / "out" / "check.json").write_text(json.dumps(results, indent=1))




def check_built(floor: dict[str, Any], ops: list[dict[str, Any]]) -> dict[str, Any]:
    """A built changeset (build.py) against the true floor, in millimetres. The two share an
    origin, the south-west corner of the outer walls, so no fitting is done: an error in the
    scale shows up as offset growing across the floor."""
    truth = [(np.array(w["a"], float), np.array(w["b"], float)) for w in floor["wall"]]
    built = [(np.array(o["data"]["a"], float), np.array(o["data"]["b"], float)) for o in ops if o["kind"] == "wall"]
    truth_points = [pt for p, q in truth for pt in samples(p, q)]
    built_points = [pt for p, q in built for pt in samples(p, q)]
    hit = [min(distance(pt, p, q) for p, q in built) for pt in truth_points]
    near = [min(distance(pt, p, q) for p, q in truth) for pt in built_points]
    walls = {o["id"]: o["data"] for o in ops if o["kind"] == "wall"}

    def middle(wall: dict[str, Any], opening: dict[str, Any]) -> np.ndarray:
        a, b = np.array(wall["a"], float), np.array(wall["b"], float)
        return a + (b - a) / np.linalg.norm(b - a) * (opening["offset_mm"] + opening["width_mm"] / 2)

    true_walls = {w["id"]: w for w in floor["wall"]}
    built_openings = [(middle(walls[o["data"]["wall_id"]], o["data"]), o["data"]) for o in ops if o["kind"] == "opening"]
    matched = 0
    for o in floor["opening"]:
        m = middle(true_walls[o["wall_id"]], o)
        if any(np.linalg.norm(bm - m) < 200 and bo["type"] == o["type"] and abs(bo["width_mm"] - o["width_mm"]) < 200 for bm, bo in built_openings):
            matched += 1
    return {
        "walls_within_10cm": sum(d <= 100 for d in hit) / len(hit),
        "worst_mm": round(max(hit)),
        "average_mm": round(float(np.mean(hit))),
        "extra": sum(d > 100 for d in near) / len(near) if near else 0.0,
        "openings": f"{matched}/{len(floor['opening'])}",
        "extra_openings": len(built_openings) - matched,
    }


def built_main() -> None:
    """uv run python check.py --built <floor name> <ops.json>"""
    floor = json.loads((TRUTH / f"{sys.argv[2]}.json").read_text())
    ops = json.loads(Path(sys.argv[3]).read_text())["ops"]
    print(json.dumps(check_built(floor, ops)))


if __name__ == "__main__":
    if sys.argv[1:2] == ["--built"]:
        built_main()
    else:
        main()
