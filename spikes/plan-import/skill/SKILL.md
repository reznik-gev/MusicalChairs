---
name: import-floor-plan
description: Import a floor plan image or PDF into Musical Chairs as a draft floor - walls, doors and windows only. The user prepares the image, a script finds the lines, you name them and read the scale, asking the user only what the drawing doesn't say. Spike version, for the demo.
---

# Import a floor plan

You turn a floor plan into walls, doors and windows on a new draft floor in the Musical Chairs demo. **You never write coordinates.** Scripts find the lines and do the geometry. Your job is to say what each line is, how to read the scale, and to ask the user when the drawing doesn't tell you.

Import **only walls, doors and windows.** No desks, seats, furniture or rooms.

All scripts are in `spikes/plan-import/` and run from there with `uv run python <script>`. Give each import its own run folder, `out/runs/<short-name>/`, and keep a log there (below).

## The log
Write `out/runs/<name>/log.md` as you go, so the spike can count what happened:
- the time you started and finished each step;
- **every question you ask the user, word for word, and their answer**;
- anything you got wrong and had to redo.

## 0. The user prepares the image
For an image (PNG, JPEG), **always start here**, before you run anything. Give the user the checklist in `skill/prepare.md` (link it, and sum up its seven steps in a few lines). Ask them to time themselves and tell you:
- where they saved the prepared PNG;
- how many minutes it took.

Write both in the log. Wait for them; don't run anything on the unprepared image.

For a PDF, skip this step: the script reads the walls stored in it, and text doesn't get in its way.

## 1. Find the lines
```bash
uv run python findlines.py <prepared plan> --out out/runs/<name>
```
It writes, in the run folder:
- `<plan>.lines.json`: the segments (numbered from 0) and the gaps between segments in line (`g0`, `g1`, ...), and which tile each is in;
- `<plan>.overlay.png`: the whole plan, faded, with segments in red and gaps in green;
- `<plan>.tiles/tile-<row>-<col>.png`: the same at twice the size, **with the numbers**, in overlapping tiles;
- `<plan>.grid.png`: the plan as it is, not faded, with a labelled grid like a map's: columns A, B, C... and rows 1, 2, 3..., and each grid line's position in pixels at the edges. Each segment and gap in `lines.json` has its `cell`, such as `C4`.

**Use the grid to point at places.** In every question, say which cell a segment or gap is in ("g12, in C4"), so the user can find it at once on the grid image; send them the grid image's path with your first questions. When the user answers with a place ("the wall in D2"), find it on the grid. Read `crop.py`'s coordinates off the grid's edges.

**The numbers:** segments are numbered from 0 in the order of `segments` in `lines.json`, and gap `gN` is entry N of `gaps` there; each gap's `between` says which two segments it joins. The tiles show the same numbers. A wall drawn hollow, the way windows are, is already cut into a gap by the script.

Look at the overlay first, for the whole picture. If walls you can see on the plan aren't red, the walls may be thinner than the script expects: run it again with `--min-wall-px 2`, and tell the user which walls were missed.

## 2. Read the scale
Look at the **prepared plan itself** (not the overlay, where the text is faded) for a written dimension or a scale bar. Text on a plan is often too small to read at once: **cut it out and enlarge it** before you trust it:
```bash
uv run python crop.py <prepared plan> <x0> <y0> <x1> <y1> --zoom 4
```
Prefer, in this order:
1. **The longest written dimension between two walls**, for example "32 000" across the whole floor. Find the two wall segments it runs between: `{"mm": 32000, "across": [21, 22]}`. Dimensions usually run between the walls' centre lines; if the plan shows they run to the outer faces, say so in the log.
2. **A scale bar**, made of segments end to end: `{"mm": 5000, "along": [18, 19, 20]}`. A bar is less exact, since it's short: an error of a pixel is a bigger share of it.

Units: "32 000" with no unit on an architect's plan is millimetres. Feet and inches: 1 ft = 304.8 mm, so 40'-6" = 12 344 mm. A scale written as "1/4 in = 1 ft" says nothing about pixels, so you can't use it on its own.

**If you find both a dimension and a bar,** try each in step 5 and compare the floor's size. If they differ by more than 1%, ask the user which to trust. **If you find neither,** ask the user for one real length, naming segments you can point at: the length of a long wall (`{"mm": ..., "along": [n]}`), or the width of a room between two parallel walls (`"across"`). A longer length gives a better scale.

The scale bar's own segments aren't walls, and the gaps between them aren't openings: leave them out.

## 3. Name the lines, tile by tile
Go through the tiles one at a time. `lines.json` lists which segments and gaps each tile holds. For each:
- **Segment:** a wall, or not. Not walls: the scale bar, dimension lines, the paper's edge, leftover marks the user missed.
- **Gap**, if both its segments are walls:
  - `door`: there's a door's swing (a thin quarter circle) at the gap, or the plan shows a door leaf;
  - `window`: the gap is in an outer wall and shows thin parallel lines across it, or is drawn like the plan's other windows;
  - `passage`: an opening with no door or window, such as an archway;
  - `wall`: the wall runs on and the script just broke it, for example where another wall joins;
  - leave it out if the two segments aren't the same wall.

**Name a gap yourself only when the drawing shows what it is:** a door's swing or leaf, or window lines like the plan's other windows. **Every other gap is a question for the user** (step 4), with your best guess. That includes a gap with nothing drawn in it, a gap you'd call `wall`, and lines that might be partitions or might be something else (lift doors, glass, a counter). On older or hand-drawn plans, most gaps have no swing; expect many questions, and that's fine. A wrong guess costs the user more time in the editor than a question does.

A wall cut by several doors is several segments joined by gaps; the script joins them. You don't need to.

## 4. Ask what the drawing doesn't say
Ask whenever you can't tell (step 3 says when). **Ask in rounds of at most five questions**, each with the segment or gap number, where it is, and what you think, so they can answer in a word. For example: "g12, in C4, in the south wall: a door or a passage? I think a passage, since there's no swing." Group gaps that look alike into one question ("g5 to g15, the dashed line along the north corridor: what are they?"). Ask as many rounds as you need; write every question and answer in the log.

Don't ask what the drawing shows. Don't ask about furniture or rooms. If you have nothing to ask, write "no questions" in the log and go on.

## 5. Build the changeset
Write `out/runs/<name>/answers.json`:
```json
{
  "lines": "<plan>.lines.json",
  "scale": {"mm": 32000, "across": [21, 22]},
  "walls": [0, 1, 2],
  "gaps": {"g0": "window", "g6": "door", "g9": "passage", "g2": "wall"}
}
```
Then:
```bash
uv run python build.py out/runs/<name>/answers.json
```
It prints the floor's size in metres and how many walls, doors, passages and windows it made. **Check the size against the plan's written dimensions.** If it's off by more than 1%, the scale is wrong: go back to step 2.

It also prints `scale_check`: how wide the doors come out and how thick the inner walls, which real buildings keep within known ranges. **If `looks_wrong` lists anything, don't send the draft.** Tell the user what looks wrong, with the numbers ("at this scale, the doors are mostly 34 cm wide; real doors are 70 to 120 cm"), and ask them to check the length they gave you, or another one. A wrong figure from the user is likely when the plan has no written scale. If the scale is right, the gaps you called doors may not all be doors: look again at the narrow ones. Send only when the check is clear, or the user confirms the scale anyway.

## 6. Send it to the demo
Tell the user what you're about to send (the size, and the counts), then:
```bash
uv run python send.py out/runs/<name>/answers.ops.json --name "<a short name for the floor>"
```
If it can't connect, the demo may still be starting: wait a minute and try again, up to three times, then tell the user. It makes a new floor in the demo's "Import spike" building, with your walls as an open **draft**, and prints a link to the floor in the editor. It never publishes.

Give the user the link, and tell them to check the draft against the plan and fix what's wrong in the editor, **timing themselves**. Write the time they report in the log.
