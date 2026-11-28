"""The true geometry of the three Northwind floors, taken from the demo's own seed script.

The seed builds each floor as changeset operations and sends them to the API. Here the API is
a stub that keeps the operations instead, so no demo needs to be running. The result is one
JSON file per floor in out/truth/, in millimetres, with y pointing north.

Run: uv run python truth.py
"""

import json
import sys
import types
from collections import defaultdict
from pathlib import Path
from typing import Any

HERE = Path(__file__).parent
SEED_DIR = HERE.parent.parent / "deploy" / "demo"
OUT = HERE / "out" / "truth"

# seed.py imports these at the top, but the floor functions don't use them.
for name in ("httpx2", "openpyxl"):
    sys.modules[name] = types.ModuleType(name)
sys.modules["openpyxl"].Workbook = object  # type: ignore[attr-defined]
settings = types.ModuleType("demo_settings")
settings.APP_PORT, settings.DATABASE, settings.DATABASE_URL = 0, "", ""  # type: ignore[attr-defined]
sys.modules["demo_settings"] = settings
sys.path.insert(0, str(SEED_DIR))
import seed  # noqa: E402


class Recorder:
    """Stands in for the API: keeps every changeset's operations, in order."""

    def __init__(self) -> None:
        self.ops: list[dict[str, Any]] = []

    def post(self, path: str, body: Any = None, **_: Any) -> Any:
        if path.endswith("/draft/changesets"):
            self.ops.extend(body["ops"])
        return {"revision": 1}

    def delete(self, path: str) -> None:
        return None


class Keys(defaultdict[str, str]):
    """A catalog or zone-type lookup that answers with the key itself."""

    def __missing__(self, key: str) -> str:
        return key


def floor(name: str, build: Any, *args: Any) -> dict[str, Any]:
    recorder = Recorder()
    plan = seed.Plan(Keys(), Keys(), prefix=name)
    build(recorder, plan, "floor", *args)
    elements: dict[str, dict[str, Any]] = {}
    for op in recorder.ops:
        if op["op"] == "add":
            elements[op["id"]] = {"kind": op["kind"], **op["data"]}
        elif op["op"] == "update":
            elements[op["id"]].update(op["data"])
    by_kind: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for id_, element in elements.items():
        by_kind[element.pop("kind")].append({"id": id_, **element})
    return {"name": name, **by_kind}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    monitors = [f"monitor-{n}" for n in range(20)]
    floors = [
        floor("harbor-tower-3", seed.floor_3, monitors, "printer"),
        floor("harbor-tower-4", seed.floor_4, "printer", "display"),
        floor("haifa-lab", seed.haifa, "printer"),
    ]
    for f in floors:
        (OUT / f"{f['name']}.json").write_text(json.dumps(f, indent=1))
        print(f"{f['name']}: {len(f['wall'])} walls, {len(f['opening'])} openings, {len(f['object'])} objects")


if __name__ == "__main__":
    main()
