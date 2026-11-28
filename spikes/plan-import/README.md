# Plan import spike

Throwaway code for the [Claude-assisted plan import spike](../../docs/spikes/2026-11-29-claude-assisted-plan-import.md). It isn't merged, and isn't checked by CI.

```bash
uv run python truth.py                # out/truth/: the Northwind floors' true geometry
uv run python render.py               # out/northwind/<floor>/: clean.png, rough.jpg, plan.pdf
uv run python findlines.py <plan>     # <plan>.lines.json and <plan>.overlay.png
uv run python check.py                # the line finder against the truth
```

The real plans aren't in the repository: their links are in the spike's page.
