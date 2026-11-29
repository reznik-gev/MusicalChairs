"""Find the wall strokes in a floor plan: step 1 of the import, before Claude names anything.

For an image, walls are found as long, thick, dark strokes. Thin lines (furniture, dimensions,
door swings) and short marks (text) are dropped. The plan is straightened first, if it's tilted.
For a PDF, walls are the thin, dark, filled shapes stored in it, read directly.

Writes <name>.lines.json (segments in the file's own units: pixels, or PDF points),
<name>.overlay.png, which shows each segment and each gap between two segments in line, and
<name>.tiles/, the same at twice the size, numbered and cut into tiles small enough to read one
at a time. lines.json lists which segments and gaps each tile holds.

Only horizontal and vertical walls are found in images (after straightening). Most office plans
are like that; diagonal and curved walls are left for later.

Run: uv run python findlines.py <plan file> [--out DIR] [--min-wall-px N]
"""

import argparse
import json
import math
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import pymupdf

Segment = dict[str, Any]


def stroke_threshold(dark: np.ndarray) -> float:
    """The stroke width, in pixels, that splits thin lines from walls: Otsu's split of the
    widths of every stroke in the plan, measured along their middles."""
    dist = cv2.distanceTransform(dark, cv2.DIST_L2, 5)
    ridge = (dist >= cv2.dilate(dist, np.ones((3, 3), np.uint8))) & (dist > 0)
    widths = np.clip(dist[ridge] * 2, 0, 60).astype(np.uint8)
    split, _ = cv2.threshold(widths.reshape(-1, 1), 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return max(3.0, float(split))


def skew(mask: np.ndarray) -> float:
    """The plan's tilt in degrees, from the long straight strokes in it."""
    lines = cv2.HoughLinesP(mask, 1, np.pi / 1440, threshold=60, minLineLength=mask.shape[1] // 20, maxLineGap=10)
    if lines is None or len(lines) == 0:
        return 0.0
    angles, weights = [], []
    for x1, y1, x2, y2 in lines.reshape(-1, 4):
        a = math.degrees(math.atan2(y2 - y1, x2 - x1))
        a = (a + 45) % 90 - 45  # the same for horizontal and vertical strokes
        angles.append(a)
        weights.append(math.hypot(x2 - x1, y2 - y1))
    order = np.argsort(angles)
    cumulative = np.cumsum(np.array(weights)[order])
    return float(np.array(angles)[order][np.searchsorted(cumulative, cumulative[-1] / 2)])


def runs(mask: np.ndarray, horizontal: bool, min_length: int) -> list[Segment]:
    """Horizontal (or vertical) wall segments: what's left of the mask after opening it with
    a long line, split into connected pieces."""
    kernel = np.ones((1, min_length) if horizontal else (min_length, 1), np.uint8)
    opened = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    count, labels, stats, _ = cv2.connectedComponentsWithStats(opened, connectivity=4)
    found = []
    for n in range(1, count):
        x, y, w, h, area = stats[n]
        length, across = (w, h) if horizontal else (h, w)
        thickness = area / length
        if length < 2 * thickness:  # a solid block, such as a column or a pier
            continue
        piece = labels[y : y + h, x : x + w] == n
        profile = piece.sum(axis=1 if horizontal else 0)  # how far the piece reaches at each row
        middle = (y if horizontal else x) + float(np.average(np.arange(across), weights=profile))
        if horizontal:
            found.append({"a": [float(x), middle], "b": [float(x + w), middle], "thickness": float(thickness)})
        else:
            found.append({"a": [middle, float(y)], "b": [middle, float(y + h)], "thickness": float(thickness)})
    return found


def blocks(mask: np.ndarray, min_size: float) -> list[dict[str, Any]]:
    """Solid dark blocks: columns and piers, which walls often run into."""
    opened = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((int(min_size), int(min_size)), np.uint8))
    count, _, stats, _ = cv2.connectedComponentsWithStats(opened, connectivity=4)
    return [
        {"box": [float(x), float(y), float(x + w), float(y + h)]}
        for x, y, w, h, area in stats[1:count]
        if max(w, h) < 2.5 * min(w, h) and area > 0.6 * w * h
    ]


def split_hollow(s: Segment, dark: np.ndarray, min_gap: float) -> list[Segment]:
    """Cut a straightened wall segment where it's drawn hollow: two thin lines with paper
    between them, the way plans draw windows (and some glass partitions). Users leave windows
    like that after preparing a plan, and the line finder alone sees them as solid wall."""
    horizontal = abs(s["b"][1] - s["a"][1]) < abs(s["b"][0] - s["a"][0])
    grid = dark if horizontal else dark.T
    (x0, m), (x1, _) = (s["a"], s["b"]) if horizontal else ((s["a"][1], s["a"][0]), (s["b"][1], s["b"][0]))
    half = max(3, round(s["thickness"]))
    top, bottom = max(0, round(m) - half), min(grid.shape[0], round(m) + half + 1)
    start, end = round(min(x0, x1)), round(max(x0, x1))
    hollow = []
    for x in range(start, end):
        column = grid[top:bottom, x] > 0
        marked = np.flatnonzero(column)
        hollow.append(len(marked) >= 2 and marked[-1] - marked[0] >= 2 and not column[marked[0] : marked[-1] + 1].all())
    cuts, run_start = [], None
    for i, h in enumerate([*hollow, False]):
        if h and run_start is None:
            run_start = i
        elif not h and run_start is not None:
            if i - run_start >= min_gap:
                cuts.append((start + run_start, start + i))
            run_start = None
    if not cuts:
        return [s]
    pieces, pos = [], float(start)
    for c0, c1 in [*cuts, (end, end)]:
        if c0 - pos >= 2:
            a, b = (pos, m), (float(c0), m)
            pieces.append({"a": list(a if horizontal else a[::-1]), "b": list(b if horizontal else b[::-1]), "thickness": s["thickness"]})
        pos = float(c1)
    return pieces


def from_image(path: Path, min_wall_px: float | None) -> dict[str, Any]:
    gray = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
    blurred = cv2.GaussianBlur(gray, (3, 3), 0)
    _, dark = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    # Thin lines (furniture, dimensions, door swings) are 1 or 2 pixels wide in most plans at a
    # usable resolution, and walls are wider. Working the split out from the plan itself
    # (stroke_threshold) picked piers over partitions on real plans, so it's only a hint.
    split = min_wall_px or 3.0
    k = max(2, round(split * 0.8))
    thick = cv2.morphologyEx(dark, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    angle = skew(thick)
    h, w = gray.shape
    rotate = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1.0)
    straight = cv2.warpAffine(thick, rotate, (w, h), flags=cv2.INTER_NEAREST)
    dist = cv2.distanceTransform(straight, cv2.DIST_L2, 5)
    ridge = (dist >= cv2.dilate(dist, np.ones((3, 3), np.uint8))) & (dist > 0)
    typical = float(np.median(dist[ridge])) * 2 if ridge.any() else split
    min_length = max(15, round(3 * typical))
    segments = runs(straight, True, min_length) + runs(straight, False, min_length)
    dark_straight = cv2.warpAffine(dark, rotate, (w, h), flags=cv2.INTER_NEAREST)
    segments = [piece for s in segments for piece in split_hollow(s, dark_straight, max(8, 2 * typical))]
    solid = blocks(straight, max(4, 2.5 * typical))
    back = cv2.invertAffineTransform(rotate)

    def unrotate(p: list[float]) -> list[float]:
        x, y = p
        return [back[0, 0] * x + back[0, 1] * y + back[0, 2], back[1, 0] * x + back[1, 1] * y + back[1, 2]]

    for s in segments:
        s["a"], s["b"] = unrotate(s["a"]), unrotate(s["b"])
    for b in solid:
        x0, y0, x1, y1 = b["box"]
        b["center"] = unrotate([(x0 + x1) / 2, (y0 + y1) / 2])
    return {
        "source": path.name,
        "units": "px",
        "size": [w, h],
        "tilt_deg": -angle,
        "stroke_split_px": split,
        "stroke_split_hint_px": stroke_threshold(dark),
        "typical_wall_px": typical,
        "segments": segments,
        "blocks": solid,
    }


def from_pdf(path: Path) -> dict[str, Any]:
    page = pymupdf.open(path)[0]
    segments = []
    for d in page.get_drawings():
        fill = d.get("fill")
        if not fill or sum(fill) / 3 > 0.3:  # only dark, filled shapes
            continue
        points = []
        for item in d["items"]:
            if item[0] == "l":
                points += [item[1], item[2]]
            elif item[0] == "re":
                r = item[1]
                points += [r.tl, r.br, r.tr, r.bl]
            elif item[0] == "qu":
                points += list(item[1])
        if len(points) < 3:
            continue
        (cx, cy), (w, h), angle = cv2.minAreaRect(np.array([(p.x, p.y) for p in points], np.float32))
        length, thickness = max(w, h), min(w, h)
        if thickness == 0 or length < 2 * thickness:
            continue
        a = math.radians(angle if w >= h else angle + 90)
        dx, dy = math.cos(a) * length / 2, math.sin(a) * length / 2
        segments.append({"a": [cx - dx, cy - dy], "b": [cx + dx, cy + dy], "thickness": thickness})
    return {
        "source": path.name,
        "units": "pt",
        "size": [page.rect.width, page.rect.height],
        "tilt_deg": 0.0,
        "segments": segments,
        "blocks": [],
    }


def gaps(segments: list[Segment], max_ratio: float = 15) -> list[dict[str, Any]]:
    """Gaps between two segments in line with each other: places where a door or a window may be.
    For each segment end, the nearest segment that continues it in the same line, if the gap is
    at most `max_ratio` times the walls' thickness wide (a 900 mm door in a 100 mm wall is 9)."""
    found = []
    for i, s in enumerate(segments):
        for j, t in enumerate(segments):
            if j <= i:
                continue
            (ax, ay), (bx, by) = s["a"], s["b"]
            length = math.hypot(bx - ax, by - ay)
            ux, uy = (bx - ax) / length, (by - ay) / length
            (cx, cy), (dx, dy) = t["a"], t["b"]
            t_len = math.hypot(dx - cx, dy - cy)
            if abs(ux * (dy - cy) - uy * (dx - cx)) / t_len > 0.05:  # not parallel
                continue
            across = abs(-uy * (cx - ax) + ux * (cy - ay))
            if across > max(s["thickness"], t["thickness"]) * 0.75:
                continue
            t0 = ux * (cx - ax) + uy * (cy - ay)
            t1 = ux * (dx - ax) + uy * (dy - ay)
            t_end = "a" if t0 < t1 else "b"  # t's end nearest to s's start
            lo, hi = min(t0, t1), max(t0, t1)
            if lo > length:  # t continues past s's end b
                start, end, ends = length, lo, ((i, "b"), (j, t_end))
            elif hi < 0:  # t continues before s's start a
                start, end, ends = hi, 0.0, ((i, "a"), (j, "b" if t_end == "a" else "a"))
            else:
                continue
            if end - start > max_ratio * max(s["thickness"], t["thickness"]):
                continue
            found.append(
                {
                    "between": [i, j],
                    "ends": ends,
                    "a": [ax + ux * start, ay + uy * start],
                    "b": [ax + ux * end, ay + uy * end],
                    "width": end - start,
                }
            )
    # keep a gap only when it's the nearest continuation at both of the ends it joins
    best: dict[tuple[int, str], dict[str, Any]] = {}
    for g in found:
        for end in g["ends"]:
            if end not in best or g["width"] < best[end]["width"]:
                best[end] = g
    kept = [g for g in found if all(best[end] is g for end in g["ends"])]
    for g in kept:
        del g["ends"]
    return sorted(kept, key=lambda g: g["between"])


def annotate(path: Path, result: dict[str, Any]) -> tuple[np.ndarray, float]:
    """The plan, faded, at twice its size, with each segment in red and each gap in green,
    numbered. Returns the image and its zoom from the file's units."""
    if result["units"] == "pt":
        page = pymupdf.open(path)[0]
        zoom = 4.0
        pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom))
        image = np.frombuffer(pix.samples, np.uint8).reshape(pix.height, pix.width, pix.n)[:, :, :3].copy()
    else:
        zoom = 2.0
        image = cv2.resize(cv2.imread(str(path)), None, fx=zoom, fy=zoom, interpolation=cv2.INTER_CUBIC)
    faded = cv2.addWeighted(image, 0.35, np.full_like(image, 255), 0.65, 0)

    def label(text: str, at: tuple[int, int], colour: tuple[int, int, int]) -> None:
        cv2.putText(faded, text, at, cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 5, cv2.LINE_AA)
        cv2.putText(faded, text, at, cv2.FONT_HERSHEY_SIMPLEX, 0.7, colour, 2, cv2.LINE_AA)

    for b in result["blocks"]:
        x0, y0, x1, y1 = (round(v * zoom) for v in b["box"])
        cv2.rectangle(faded, (x0, y0), (x1, y1), (200, 120, 0), 2)
    for g in result["gaps"]:
        a = tuple(round(v * zoom) for v in g["a"])
        b = tuple(round(v * zoom) for v in g["b"])
        cv2.line(faded, a, b, (0, 170, 0), 5)
    for s in result["segments"]:
        a = tuple(round(v * zoom) for v in s["a"])
        b = tuple(round(v * zoom) for v in s["b"])
        cv2.line(faded, a, b, (0, 0, 220), max(3, round(min(s["thickness"], 12) * zoom * 0.5)))
    for n, g in enumerate(result["gaps"]):
        mid = (round((g["a"][0] + g["b"][0]) * zoom / 2) + 4, round((g["a"][1] + g["b"][1]) * zoom / 2) + 22)
        label(f"g{n}", mid, (0, 110, 0))
    for n, s in enumerate(result["segments"]):
        mid = (round((s["a"][0] + s["b"][0]) * zoom / 2) + 4, round((s["a"][1] + s["b"][1]) * zoom / 2) - 8)
        label(str(n), mid, (150, 0, 0))
    return faded, zoom


def tiles(image: np.ndarray, zoom: float, result: dict[str, Any], folder: Path, most: int = 25) -> list[dict[str, Any]]:
    """Cut the annotated plan into a grid of overlapping tiles, fine enough that no tile holds
    more than `most` segments and gaps, so each tile can be read on its own."""
    h, w = image.shape[:2]
    marks = [((s["a"][0] + s["b"][0]) / 2 * zoom, (s["a"][1] + s["b"][1]) / 2 * zoom) for s in result["segments"]]
    marks += [((g["a"][0] + g["b"][0]) / 2 * zoom, (g["a"][1] + g["b"][1]) / 2 * zoom) for g in result["gaps"]]
    for n in range(1, 9):
        rows, cols = n, max(1, round(n * w / h))
        if all(
            sum(c * w / cols <= x < (c + 1) * w / cols and r * h / rows <= y < (r + 1) * h / rows for x, y in marks) <= most
            for r in range(rows)
            for c in range(cols)
        ):
            break
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("tile-*.png"):
        old.unlink()
    found = []
    pad_x, pad_y = w / cols * 0.1, h / rows * 0.1
    for r in range(rows):
        for c in range(cols):
            x0, x1 = max(0, round(c * w / cols - pad_x)), min(w, round((c + 1) * w / cols + pad_x))
            y0, y1 = max(0, round(r * h / rows - pad_y)), min(h, round((r + 1) * h / rows + pad_y))
            name = f"tile-{r}-{c}.png"
            cv2.imwrite(str(folder / name), image[y0:y1, x0:x1])
            box = [x0 / zoom, y0 / zoom, x1 / zoom, y1 / zoom]
            inside = lambda p: box[0] <= p[0] <= box[2] and box[1] <= p[1] <= box[3]  # noqa: E731
            found.append(
                {
                    "file": name,
                    "box": box,
                    "segments": [i for i, s in enumerate(result["segments"]) if inside(s["a"]) or inside(s["b"])],
                    "gaps": [i for i, g in enumerate(result["gaps"]) if inside(g["a"]) or inside(g["b"])],
                }
            )
    return found


def grid(path: Path, result: dict[str, Any], out: Path) -> None:
    """The plan as it is (not faded), with a labelled grid, like a map's: columns A, B, C...
    and rows 1, 2, 3..., with each grid line's position in the file's units at the edges. Gives
    each segment and gap the cell its middle is in ("C4"), so Claude and the user can point at
    places, and crop.py can be given coordinates read off the grid."""
    if result["units"] == "pt":
        zoom = 2.0
        pix = pymupdf.open(path)[0].get_pixmap(matrix=pymupdf.Matrix(zoom, zoom))
        image = np.frombuffer(pix.samples, np.uint8).reshape(pix.height, pix.width, pix.n)[:, :, :3].copy()
    else:
        zoom = 1.0
        image = cv2.imread(str(path))
    h, w = image.shape[:2]
    # About 12 columns, with the step rounded to a round number of file units.
    raw = w / zoom / 12
    step = min((s for s in (10, 20, 25, 50, 75, 100, 150, 200, 250, 500) if s >= raw), default=1000)
    margin = 60
    canvas = np.full((h + 2 * margin, w + 2 * margin, 3), 255, np.uint8)
    canvas[margin : margin + h, margin : margin + w] = image
    colour = (200, 80, 0)

    def label(text: str, at: tuple[int, int]) -> None:
        cv2.putText(canvas, text, at, cv2.FONT_HERSHEY_SIMPLEX, 0.5, colour, 1, cv2.LINE_AA)

    columns = range(0, int(w / zoom) + step, step)
    rows = range(0, int(h / zoom) + step, step)
    for n, x in enumerate(columns):
        px = margin + round(x * zoom)
        if px > margin + w:
            break
        cv2.line(canvas, (px, margin), (px, margin + h), colour, 1)
        label(str(x), (px + 2, margin - 8))
        if px + step * zoom / 2 < margin + w:
            label(chr(ord("A") + n), (px + round(step * zoom / 2) - 5, margin - 28))
    for n, y in enumerate(rows):
        py = margin + round(y * zoom)
        if py > margin + h:
            break
        cv2.line(canvas, (margin, py), (margin + w, py), colour, 1)
        label(str(y), (2, py - 3))
        if py + step * zoom / 2 < margin + h:
            label(str(n + 1), (margin - 22, py + round(step * zoom / 2) + 5))
    cv2.imwrite(str(out), canvas)

    def cell(p: list[float]) -> str:
        return f"{chr(ord('A') + int(p[0] // step))}{int(p[1] // step) + 1}"

    for item in result["segments"] + result["gaps"]:
        item["cell"] = cell([(item["a"][0] + item["b"][0]) / 2, (item["a"][1] + item["b"][1]) / 2])
    result["grid"] = {"step": step, "columns": "A is from 0; each column and row is `step` file units"}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("plan", type=Path)
    parser.add_argument("--out", type=Path, help="folder for the results; default: next to the plan")
    parser.add_argument("--min-wall-px", type=float, help="thinnest stroke that counts as a wall; default: worked out")
    args = parser.parse_args()
    out = args.out or args.plan.parent
    out.mkdir(parents=True, exist_ok=True)
    if args.plan.suffix.lower() == ".pdf":
        result = from_pdf(args.plan)
    else:
        result = from_image(args.plan, args.min_wall_px)
    result["gaps"] = gaps(result["segments"])
    stem = args.plan.stem
    image, zoom = annotate(args.plan, result)
    small = cv2.resize(image, None, fx=1 / zoom, fy=1 / zoom, interpolation=cv2.INTER_AREA)
    cv2.imwrite(str(out / f"{stem}.overlay.png"), small)
    result["tiles"] = tiles(image, zoom, result, out / f"{stem}.tiles")
    grid(args.plan, result, out / f"{stem}.grid.png")
    (out / f"{stem}.lines.json").write_text(json.dumps(result, indent=1))
    print(f"{args.plan.name}: {len(result['segments'])} segments, {len(result['gaps'])} gaps, {len(result['blocks'])} blocks, tilt {result['tilt_deg']:.2f}°")


if __name__ == "__main__":
    main()
