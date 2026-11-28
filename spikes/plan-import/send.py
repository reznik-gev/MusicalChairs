"""Send a built changeset (build.py) to the running Northwind demo, as a draft on a new floor.

The floor goes in an "Import spike" building on the Tel Aviv site, made the first time. The
draft is left open, never published, so it can be checked and cleaned up in the editor. Signs in
as the demo's admin, dana.levin, the way the demo's seed does.

Run: uv run python send.py <ops.json> --name "Harbor Tower 3, scan"
"""

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent.parent / "deploy" / "demo"))
import seed  # noqa: E402

BUILDING = "Import spike"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("ops", type=Path)
    parser.add_argument("--name", required=True, help="the new floor's name")
    args = parser.parse_args()
    ops = json.loads(args.ops.read_text())["ops"]
    mc = seed.MusicalChairs("dana.levin")
    buildings = [b for b in mc.get("/buildings", limit=200)["items"] if b["name"] == BUILDING]
    if buildings:
        building = buildings[0]
    else:
        site = next(s for s in mc.get("/sites", limit=200)["items"] if "Tel Aviv" in s["name"])
        building = mc.post("/buildings", {"site_id": site["id"], "name": BUILDING, "code": "IS"})
    floors = mc.get("/floors", building_id=building["id"], limit=200)["items"]
    level = max((f["level_index"] for f in floors), default=-1) + 1
    floor = mc.post("/floors", {"building_id": building["id"], "name": args.name, "level_index": level})
    path = f"/floors/{floor['id']}"
    mc.post(f"{path}/lock")
    try:
        result = mc.post(f"{path}/draft/changesets", {"base_revision": 0, "ops": ops})
    finally:
        mc.delete(f"{path}/lock")
    print(json.dumps({"floor": floor["id"], "revision": result["revision"], "warnings": result.get("warnings", [])}))
    print(f"Open: http://localhost:{seed.APP_PORT}/floors/{floor['id']}/edit")


if __name__ == "__main__":
    main()
