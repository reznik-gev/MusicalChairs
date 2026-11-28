"""Draw each Northwind floor from out/truth/ the way an architect's plan looks, in three versions:

- clean.png: a clean image, as if exported from CAD;
- rough.jpg: the same plan, slightly tilted and blurred, with a scanned look;
- plan.pdf: a PDF that holds the lines, as a CAD or Visio export does;
- clean-prepared.png and rough-prepared.jpg: the two images as a user leaves them after the
  preparation checklist (skill/prepare.md), done perfectly: no text, furniture or columns, and
  one dimension and the scale bar kept.

Furniture, room names, dimensions and a scale bar are drawn too, because real plans have them
and the import must cope with them. meta.json says how millimetres map to pixels in each version,
so the results can be checked against the truth.

Run: uv run python render.py
"""

import json
import math
import re
from pathlib import Path
from typing import Any

import cv2
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import Arc, Circle, Polygon, Rectangle  # noqa: E402

HERE = Path(__file__).parent
TRUTH = HERE / "out" / "truth"
OUT = HERE / "out" / "northwind"
PX_PER_M = 50  # 1 px = 20 mm
MARGIN = 3000  # mm around the floor, for dimensions and the title

SIZES = {  # catalog key -> (width, depth) in mm, for keys without a size in their name
    "task_chair": (500, 500),
    "locker_tall": (450, 500),
    "plant_large": (600, 600),
    "printer_mfp": (650, 600),
    "wall_tv_65": (1450, 80),
    "monitor_27": (620, 200),
}


def along(wall: dict[str, Any], offset: float) -> tuple[float, float]:
    (ax, ay), (bx, by) = wall["a"], wall["b"]
    length = math.hypot(bx - ax, by - ay)
    return ax + (bx - ax) * offset / length, ay + (by - ay) * offset / length


def strip(p: tuple[float, float], q: tuple[float, float], width: float, extend: float = 0) -> np.ndarray:
    """The rectangle of `width` around the segment p-q, extended by `extend` at both ends."""
    (px, py), (qx, qy) = p, q
    length = math.hypot(qx - px, qy - py)
    ux, uy = (qx - px) / length, (qy - py) / length
    nx, ny = -uy * width / 2, ux * width / 2
    px, py, qx, qy = px - ux * extend, py - uy * extend, qx + ux * extend, qy + uy * extend
    return np.array([(px + nx, py + ny), (qx + nx, qy + ny), (qx - nx, qy - ny), (px - nx, py - ny)])


def draw(floor: dict[str, Any], ax: Any, prepared: bool = False) -> None:
    walls = {w["id"]: w for w in floor["wall"]}
    line = {"color": "black", "linewidth": 0.6}
    # Walls are drawn in solid pieces between their openings, as a CAD export draws them, so a
    # PDF holds the pieces themselves rather than whole walls with white patches on top.
    for w in walls.values():
        length = math.hypot(w["b"][0] - w["a"][0], w["b"][1] - w["a"][1])
        t = w["thickness_mm"]
        cuts = sorted((o["offset_mm"], o["offset_mm"] + o["width_mm"]) for o in floor["opening"] if o["wall_id"] == w["id"])
        start = -t / 2
        for cut_start, cut_end in [*cuts, (length + t / 2, None)]:
            if cut_start > start:
                p, q = along(w, start), along(w, cut_start)
                ax.add_patch(Polygon(strip(p, q, t), color="black", lw=0))
            start = cut_end if cut_end is not None else start
    for o in floor["opening"]:
        w = walls[o["wall_id"]]
        p, q = along(w, o["offset_mm"]), along(w, o["offset_mm"] + o["width_mm"])
        t = w["thickness_mm"]
        if o["type"] == "window":
            for side in (-1, 1):
                shift = strip(p, q, t * 0.6)[0 if side > 0 else 3] - np.array(p)
                ax.plot([p[0] + shift[0], q[0] + shift[0]], [p[1] + shift[1], q[1] + shift[1]], **line)
            ax.add_patch(Polygon(strip(p, q, t), fill=False, **line))
        else:
            r = o["width_mm"]
            angle = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
            leaf = (p[0] + r * math.cos(math.radians(angle + 90)), p[1] + r * math.sin(math.radians(angle + 90)))
            ax.plot([p[0], leaf[0]], [p[1], leaf[1]], **line)
            ax.add_patch(Arc(p, 2 * r, 2 * r, theta1=angle, theta2=angle + 90, **line))
    if prepared:
        return
    for c in floor.get("column", []):
        ax.add_patch(Polygon(c["footprint"], color="black", lw=0))
    for obj in floor["object"]:
        key = obj["catalog_item_rev_id"]
        x, y, _ = obj["position"]
        if key in ("task_chair", "plant_large"):
            ax.add_patch(Circle((x, y), SIZES[key][0] / 2, fill=False, **line))
            continue
        if key == "monitor_27":
            continue
        size = re.search(r"(\d+)x(\d+)$", key)
        w, d = (int(size[1]), int(size[2])) if size else SIZES[key]
        rect = Rectangle((x - w / 2, y - d / 2), w, d, fill=False, **line)
        rect.set_transform(
            matplotlib.transforms.Affine2D().rotate_deg_around(x, y, obj["rotation_ddeg"] / 10) + ax.transData
        )
        ax.add_patch(rect)
    for z in floor["zone"]:
        xs, ys = zip(*z["boundary"], strict=True)
        ax.text(sum(xs) / 4, max(ys) - 500, z["name"].upper(), ha="center", va="top", fontsize=7, family="sans-serif")


def dimensions(floor: dict[str, Any], ax: Any, prepared: bool = False) -> tuple[float, float]:
    xs = [p[0] for w in floor["wall"] for p in (w["a"], w["b"])]
    ys = [p[1] for w in floor["wall"] for p in (w["a"], w["b"])]
    width, depth = max(xs) - min(xs), max(ys) - min(ys)
    style = {"color": "black", "linewidth": 0.5}
    y = min(ys) - 1500
    ax.plot([min(xs), max(xs)], [y, y], **style)
    for x in (min(xs), max(xs)):
        ax.plot([x, x], [y - 250, y + 250], **style)
    ax.text((min(xs) + max(xs)) / 2, y + 150, f"{width:,}".replace(",", " "), ha="center", va="bottom", fontsize=7)
    x = min(xs) - 1500
    if not prepared:
        ax.plot([x, x], [min(ys), max(ys)], **style)
        for yy in (min(ys), max(ys)):
            ax.plot([x - 250, x + 250], [yy, yy], **style)
        ax.text(x - 150, (min(ys) + max(ys)) / 2, f"{depth:,}".replace(",", " "), rotation=90, ha="right", va="center", fontsize=7)
    bar_x, bar_y = max(xs) - 5000, min(ys) - 2400
    for n in range(5):
        ax.add_patch(Rectangle((bar_x + n * 1000, bar_y), 1000, 200, color="black" if n % 2 == 0 else "white", ec="black", lw=0.5))
    ax.text(bar_x, bar_y - 150, "0", ha="center", va="top", fontsize=6)
    ax.text(bar_x + 5000, bar_y - 150, "5 m", ha="center", va="top", fontsize=6)
    if prepared:
        return width, depth
    title = floor["name"].replace("-", " ").title()
    ax.text(min(xs), max(ys) + 1200, f"{title}  —  plan, dimensions in mm", fontsize=9, va="bottom")
    return width, depth


def figure(floor: dict[str, Any], prepared: bool) -> tuple[Any, list[float], tuple[int, int]]:
    xs = [p[0] for w in floor["wall"] for p in (w["a"], w["b"])]
    ys = [p[1] for w in floor["wall"] for p in (w["a"], w["b"])]
    x0, y0 = min(xs) - MARGIN, min(ys) - MARGIN
    x1, y1 = max(xs) + MARGIN, max(ys) + MARGIN
    w_px, h_px = round((x1 - x0) / 1000 * PX_PER_M), round((y1 - y0) / 1000 * PX_PER_M)
    fig = plt.figure(figsize=(w_px / 100, h_px / 100), dpi=100)
    ax = fig.add_axes((0, 0, 1, 1))
    ax.set_xlim(x0, x1)
    ax.set_ylim(y0, y1)
    ax.set_aspect("equal")
    ax.axis("off")
    draw(floor, ax, prepared)
    dimensions(floor, ax, prepared)
    return fig, [x0, y0, x1, y1], (w_px, h_px)


def render(floor: dict[str, Any]) -> dict[str, Any]:
    out = OUT / floor["name"]
    out.mkdir(parents=True, exist_ok=True)
    fig, (x0, _, _, y1), (w_px, h_px) = figure(floor, prepared=False)
    fig.savefig(out / "clean.png", dpi=100)
    fig.savefig(out / "plan.pdf")
    plt.close(fig)
    fig, _, _ = figure(floor, prepared=True)
    fig.savefig(out / "clean-prepared.png", dpi=100)
    plt.close(fig)
    # mm -> clean px: (x - x0) * s, (y1 - y) * s
    s = PX_PER_M / 1000
    to_clean = [[s, 0, -x0 * s], [0, -s, y1 * s]]
    # PDF points: the figure is w_px/100 inches wide at 72 points per inch
    p = 72 / 100
    to_pdf = [[s * p, 0, -x0 * s * p], [0, -s * p, y1 * s * p]]
    rough, to_rough = roughen(out / "clean.png", seed=len(floor["name"]))
    cv2.imwrite(str(out / "rough.jpg"), rough, [cv2.IMWRITE_JPEG_QUALITY, 55])
    rough, _ = roughen(out / "clean-prepared.png", seed=len(floor["name"]))
    cv2.imwrite(str(out / "rough-prepared.jpg"), rough, [cv2.IMWRITE_JPEG_QUALITY, 55])
    to_rough_mm = (np.array(to_rough + [[0, 0, 1]]) @ np.array(to_clean + [[0, 0, 1]]))[:2].tolist()
    meta = {"clean.png": to_clean, "plan.pdf": to_pdf, "rough.jpg": to_rough_mm, "clean-prepared.png": to_clean, "rough-prepared.jpg": to_rough_mm, "size_px": [w_px, h_px]}
    (out / "meta.json").write_text(json.dumps(meta, indent=1))
    return meta


def roughen(path: Path, seed: int) -> tuple[np.ndarray, list[list[float]]]:
    """Tilt, shrink a little, blur, stain and add grain, like a scan of a printout."""
    rng = np.random.default_rng(seed)
    image = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE).astype(np.float32)
    h, w = image.shape
    angle, scale = 1.4, 0.9
    m = cv2.getRotationMatrix2D((w / 2, h / 2), angle, scale)
    image = cv2.warpAffine(image, m, (w, h), borderValue=255)
    image = cv2.GaussianBlur(image, (0, 0), 1.1)
    paper = cv2.GaussianBlur(rng.normal(0, 1, (h // 20 + 1, w // 20 + 1)).astype(np.float32), (0, 0), 2)
    paper = cv2.resize(paper, (w, h)) * 18
    image = image * 0.82 + 30 + paper + rng.normal(0, 9, (h, w))
    image = np.clip(image, 0, 255).astype(np.uint8)
    return image, m.tolist()


def main() -> None:
    for path in sorted(TRUTH.glob("*.json")):
        floor = json.loads(path.read_text())
        meta = render(floor)
        print(f"{floor['name']}: {meta['size_px'][0]}x{meta['size_px'][1]} px")


if __name__ == "__main__":
    main()
