"""Cut out part of a plan and enlarge it, to read small text such as a dimension or a scale bar.

Run: uv run python crop.py <plan> <x0> <y0> <x1> <y1> [--zoom 3] [--out crop.png]
Coordinates are the plan file's pixels (the same as in lines.json for an image).
"""

import argparse
from pathlib import Path

import cv2


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("plan", type=Path)
    parser.add_argument("box", type=int, nargs=4, metavar=("X0", "Y0", "X1", "Y1"))
    parser.add_argument("--zoom", type=float, default=3)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    x0, y0, x1, y1 = args.box
    image = cv2.imread(str(args.plan))
    part = cv2.resize(image[y0:y1, x0:x1], None, fx=args.zoom, fy=args.zoom, interpolation=cv2.INTER_CUBIC)
    out = args.out or args.plan.with_name(f"{args.plan.stem}.crop-{x0}-{y0}.png")
    cv2.imwrite(str(out), part)
    print(out)


if __name__ == "__main__":
    main()
