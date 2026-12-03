# Spike: importing a floor plan from an image, with Claude's help

- **Date:** 2026-11-29
- **Status:** Planned
- **For:** point 2 of the [second client demo's feedback](../demos/feedback-2026-11-15.md#2-importing-plans-from-autocad-visio-and-images)

## The question
How good would a plan imported from an image or PDF be, with Claude doing most of the work and the user answering its questions? Good enough to build, or should onboarding rely on tracing over an image by hand?

## What the import does
A Claude skill, followed in a Claude session, the way the owner suggested. The session runs on **Sonnet 5.5 at medium effort**, the setup that fits the client best, so the results show what they would get.
0. **The user prepares the image.** Every import starts with this, before anything else (the owner's choice, after day 1). The skill gives the user a checklist to follow in any image editor:
   - crop to the one floor being imported;
   - erase written text, room numbers, furniture and the legend, **but keep the scale bar, or one written dimension**, since the scale comes from it;
   - thicken thin walls until every wall is at least about 3 pixels wide, and fill in walls drawn as two thin lines;
   - erase anything else drawn thick that isn't a wall, such as hatching and stair treads.
   The user knows which lines are walls, so the script doesn't have to guess.
1. **Find the lines.** A script finds the lines in the file. For a PDF exported from CAD or Visio, it reads the lines stored in the PDF. For an image, it finds them in the pixels. The geometry comes from the script, not from Claude's guesses.
2. **Name them.** Claude looks at the plan and the lines, and decides which are walls, doors and windows. It reads the written measurements to set the scale.
3. **Ask.** When something is unclear, Claude asks the user, for example "Is this a door or a gap?" or "Is this wall 4.20 m?"
4. **Import as a draft.** The result goes to a new floor on the demo as a **draft**, through the normal changeset API ([0081](../decisions/0081-2026-10-10-drafts-and-changesets.md)). It is never published.

**Only walls, doors and windows.** No desks, seats or other furniture: the layout is the admin's, and furniture is the team lead's ([point 1](../demos/feedback-2026-11-15.md#1-keeping-seating-data-up-to-date)).

## What we test on
- **Three Northwind floors we draw ourselves,** so we know every wall's true position. Each floor comes in three versions:
  - a clean image;
  - a roughened image: slightly tilted, blurred, with a scanned look;
  - a PDF that holds the lines, like an export from CAD.
- **Four real plans from Wikimedia Commons,** judged by eye. The owner picked them, since the client's plans aren't available. They stay out of the repository.

  | # | Plan | Licence | Why |
  |---|---|---|---|
  | 1 | [Koppers Building, 11th to 20th floors](https://commons.wikimedia.org/wiki/File:Koppers_Building_11th_to_20th_floor_plan.png), Pittsburgh, 1930 | Public domain | A clean printed plan of offices along corridors |
  | 2 | [Society for Savings Building, 9th floor](https://commons.wikimedia.org/wiki/File:Historic_American_Buildings_Survey,_PHOTOCOPY_OF_ARCHITECTS%27_DRAWING_OF_THE_NINTH_FLOOR_PLAN._ORIGINAL_IN_THE_POSSESSION_OF_THE_SOCIETY_NATIONAL_BANK,_CLEVELAND,_OHIO._-_HABS_OHIO,18-CLEV,14-10.tif), Cleveland | Public domain | A stained photocopy of an architect's drawing: the hard scan |
  | 3 | [Benedum-Trees Building, typical office floor](https://commons.wikimedia.org/wiki/File:Benedum_Trees_Building_floor_plans_a.png), Pittsburgh, 1907 | Public domain | Clean line art with many small offices |
  | 4 | [A modern civic building, ground floor](https://commons.wikimedia.org/wiki/File:Floor_Plan_1.png), Ottawa | CC BY-SA 4.0, KWC Architects and Diamond and Schmitt Architects | Coloured and busy: the challenging one |

  No public, freely licensed plan was a modern office PDF, so the Northwind PDFs are the only PDF case.

## What we measure, per floor
- How far each wall is from its true position.
- Walls missed, and walls invented.
- Doors and windows found, missed and misplaced.
- How many questions Claude asked.
- **Preparation time:** minutes the user spends on the checklist before the import. The owner prepares and times the four real plans and the Northwind floor they watch. For the other Northwind runs, a script draws the prepared version directly (no text or furniture, walls thick enough), as a perfect preparation would; those aren't timed.
- **Cleanup time:** minutes to fix the draft into a correct plan in the editor. The owner times this on a few floors, about 30 to 45 minutes in all, on day 3.

## When it passes
On a floor, the import passes when all of these hold:
- the user prepares the image in **at most 15 minutes** (a separate limit, chosen by the owner; Claude set the 15 from the example it offered, so it may change);
- an admin fixes the draft into a correct plan in **under 15 minutes**;
- before cleanup, walls are **within 10 cm** of their true position;
- **no more than 1 wall in 10** is missed.

We report the result for each kind of file separately: clean image, roughened image, PDF and real plans.

## Time box
**3 working days**, then we stop and report what we have.
- **Day 1:** the test files, and the script that finds lines.
- **Day 2:** the skill: naming lines, asking questions, sending the draft.
- **Day 3:** running every sample, the timed cleanup, and the write-up.

## What comes out
- The results, added to this page, and a recommendation for point 2.
- The script and skill stay on a spike branch, and aren't merged. If we build it, we start again from what we learned.

## Things to know
- **Not every client can use it.** Musical Chairs runs on the client's own servers ([0005](../decisions/0005-2026-10-07-deployment-model.md)). Some clients won't send their plans to an outside AI service. So this can only ever be an extra, next to tracing by hand.
- **A background image is needed either way.** Checking an imported draft means seeing it on top of the original plan ([0048](../decisions/0048-2026-10-08-no-plan-underlay.md)'s revisit). The spike checks against the true positions instead, so it doesn't need one.

## Day 1 results (2026-11-29)
The code is in [`spikes/plan-import/`](../../spikes/plan-import/README.md), on the `spike/plan-import` branch:
- `truth.py` takes the three Northwind floors from the demo's own seed script, with no demo running.
- `render.py` draws each floor as an architect's plan would look, with furniture, room names, dimensions and a scale bar: a clean image, a roughened scan (tilted 1.4°, blurred, stained) and a PDF that holds the lines.
- `findlines.py` finds the wall strokes and the gaps between them (where doors and windows may be), and draws a numbered overlay for Claude to look at.
- `check.py` measures the line finder against the true walls. It uses the true scale; reading the scale from the plan is checked on day 3.

### Our own Northwind drawings: the line finder is close to perfect
| Floor | File | Walls found | Extra | Offset | Openings found |
|---|---|---|---|---|---|
| Haifa lab | clean / scan / PDF | 100% / 100% / 100% | 10% / 4% / 4% | 11 / 17 / 1 mm | 10 of 10 in each |
| Harbor Tower 3 | clean / scan / PDF | 100% / 100% / 100% | 18% / 3% / 3% | 11 / 15 / 1 mm | 14 of 14 in each |
| Harbor Tower 4 | clean / scan / PDF | 100% / 100% / 100% | 19% / 3% / 2% | 11 / 13 / 1 mm | 15 of 15 in each |

"Extra" is mostly the scale bar and the edges of desks drawn side by side; Claude is meant to drop those. Every result is far inside the 10 cm bar. But these drawings are cleaner than any real plan, so they say little on their own.

### The four real plans: the main walls are there, buried in noise
| Plan | Segments | What went right | What went wrong |
|---|---|---|---|
| Koppers | 292 | Outer walls, piers and most partitions | Letters of the room names, stair treads and lift outlines also come out as walls |
| Society for Savings (scan) | 200 | Outer walls, piers and most solid partitions | The scan's paper edges come out as long walls. Partitions drawn as two thin lines (glass) are missed. Piers turn into crosses |
| Benedum-Trees | 448 | Most walls of both plans on the sheet | Dark hatched areas (toilets, stairs) and the titles' letters come out as fat walls |
| Civic building | 461 | Some outer walls | Most walls are thin coloured lines and are missed; the legend's text is found instead. As expected, the hardest |

What this means for day 2:
- **On our own drawings the geometry is solved;** the question is only Claude's part.
- **On real plans, Claude would have to sort 200 to 460 segments,** and one overlay with every number on it is unreadable. Day 2 starts by cutting the overlay into zoomed tiles, and by dropping obvious noise first (text-sized marks, the paper's edges).
- **Walls drawn as two thin lines aren't found at all.** Finding them is a different method. If day 2 shows Claude can sort the noise, this is the next gap; otherwise the civic plan is likely a fail.
- The automatic choice of how thick a wall is picked the piers over the partitions on Koppers, so the script now assumes 3 pixels and Claude can change it with `--min-wall-px`.

## Day 2 plan
After day 1, the owner changed the skill: **the user always prepares the image first** (step 0 above). That replaces most of the noise filtering planned after day 1, since the user erases text and hatching themselves.
1. **Preparation:** write the checklist the skill gives the user, with how to do each step in a common image editor. Draw the prepared version of each Northwind floor (clean and scan): no text or furniture, walls kept, scale bar kept. **PDFs skip preparation:** the line finder reads only filled shapes from them, so text doesn't get in the way, and editing a PDF needs other tools (Claude's lower-confidence choice).
2. **Make plans readable for Claude:** cut the overlay into zoomed tiles of a dozen or two lines each.
3. **The skill (`SKILL.md`):** give the user the checklist and wait for the prepared image; run the line finder; find the scale from the written dimensions or the scale bar; name each line (wall or not) and each gap (door, window or open passage), tile by tile; ask the user only what the drawing doesn't say; hand the answers to a script that joins each wall's pieces across its openings, closes the corners and writes a changeset.
4. **Send it to the demo** as a draft on a new floor per plan, through the normal API. Never published.
5. **A first run** on one prepared Northwind floor, and on one real plan that the owner prepares with the checklist (about 15 minutes of their time on day 2).

**Who prepares the images** (the owner chose this): the owner prepares and times the four real plans and the Northwind floor they watch, up to about 75 minutes on day 3. A script draws the prepared version of the other Northwind floors.

**Who answers the skill's questions** (the owner chose this): the 9 Northwind runs go to a Sonnet 5.5 helper at medium effort, and Claude answers as a user would, from the plan image only, never from the true geometry. The 4 real plans run in a separate Sonnet 5.5 session that the owner talks to, so they see what a client would. The owner also watches at least one Northwind run, start to finish, to see how Claude's answers compare with a real user's.

## Day 2 results (2026-11-29)
Built, in `spikes/plan-import/`:
- **`skill/prepare.md`:** the checklist the user follows before the import, with how to do each step in Paint.
- **`skill/SKILL.md`:** the skill. Claude never writes coordinates: it names segments and gaps, says how to read the scale, and asks the user what the drawing doesn't say.
- **`build.py`** turns those answers into a changeset. It joins each wall's pieces across its openings, closes corners and T-junctions, straightens a tilted scan and converts to millimetres. **`send.py`** makes a draft floor in the demo's "Import spike" building. **`crop.py`** enlarges small text.
- **`findlines.py`** now cuts its overlay into numbered tiles, and cuts a gap wherever a wall is drawn hollow, the way plans draw windows.
- **`render.py`** also draws the Northwind floors already prepared.

### The first run: Harbor Tower 4, scan, on Sonnet 5.5 at medium effort
Run by a Sonnet 5.5 helper following the skill, from the prepared scan only, with no access to the true geometry:

| | Result | Bar |
|---|---|---|
| Walls within 10 cm | 100% (worst 2.7 cm, average 0.5 cm) | at least 90% |
| Doors and windows | 15 of 15, none invented | |
| Questions to the user | 0 | |
| Time | about 4 minutes, including 2 waiting for the demo to start | |

It read the scale from the written "32 000", and checked it against the scale bar, which came out 0.4% short. My own test of the builder showed why that matters: with the bar alone, the far walls were up to 15 cm off; with the dimension, 2 cm. The skill prefers the longest written dimension.

It found these gaps in the skill, now fixed: small text needs enlarging before it can be read (`crop.py`); how the numbers on the tiles match `lines.json`; what to do with the scale bar's own gaps; and that the demo may still be starting.

### The owner's preparation of Koppers
The owner prepared Koppers in **7 min 17 s**, inside the 15-minute limit. The line finder found almost every wall (151 segments instead of 292 on the unprepared plan). The owner pointed out that windows were left as two thin lines, which is what a user following the checklist would leave. These merged into solid wall, so there was no gap to call a window. **`findlines.py` now cuts a gap wherever a wall is drawn hollow** (two lines with paper between them), and Koppers' windows come out as gaps. The checklist didn't change. Koppers has no scale at all, neither a dimension nor a bar, so the skill will have to ask the owner for one real length.

### Left for day 3
- The Koppers run, in a Sonnet 5.5 session the owner talks to, then the owner's timed cleanup in the editor.
- The other real plans, the remaining Northwind runs, including one the owner watches, and the write-up.

## The Koppers run, with the owner (2026-11-29)
A Sonnet 5.5 session at medium effort followed the skill on the owner's prepared Koppers plan; the owner answered its questions. The log is in `out/runs/koppers/log.md` (not in the repository).

| | Result | Bar |
|---|---|---|
| Preparation | 7 min 17 s | at most 15 min: passes |
| Cleanup, measured | 8 min, on the first draft, which had the wrong scale | under 15 min |
| Cleanup, final draft | 10 to 20 min, the owner's estimate, not measured | under 15 min: not shown |
| Wall accuracy | can't be measured: Koppers has no true geometry | within 10 cm |
| Questions | 5, then four rounds of corrections | |

What went wrong:
- **The scale.** Koppers has no dimension or scale bar, so Claude asked for one length. The first figure given (18 m) was later corrected to 31 m. Claude noticed the result looked too small (corridors about 0.5 m wide) but built the draft anyway. A real user may well give a rough figure, so the skill should check the scale against sizes it knows, such as doors of about 90 cm and corridors of at least 1.2 m, and push back before building.
- **Naming the lines.** On the first draft, "most of them" weren't right: lift openings taken for dashed partitions, walls invented across corridors, doors put in open gaps, and some windows and walls missed. On Northwind the drawing answered every question; on a 1930 plan, Claude's guesses about gaps with no door swing were often wrong, and it asked about only 5 of them.
- **Corrections were slow.** The owner marked up a photo of the draft in colours, and Claude matched the marks to its numbered gaps by eye. It took three more rounds to get to "better". The skill has no way to take such corrections, and no way to add a wall the line finder missed: Claude edited the lines file by hand.

The owner suggested **splitting a wall in the editor**: it would have let them make a door they marked on a solid wall, which the import couldn't. That's a feature of the editor, separate from the import.

**So far:** the geometry isn't the problem; the weak part is Claude's judgement on real, older plans, and the scale when the plan has none. Day 3's other real plans will show whether Koppers is typical.

## Fixes before day 3 (2026-11-29)
Two fixes to the skill, from the Koppers run. Day 3 moves to the next day, at the owner's word.
- **A scale check.** `build.py` now reports how wide the doors come out and how thick the inner walls, and flags them when they're outside what real buildings have: doors 700 to 1200 mm, inner walls 70 to 300 mm. The skill doesn't send a draft while the check flags something: it shows the user the numbers and asks them to check the length they gave. On Koppers, the check flags both drafts: doors were mostly 344 mm at the first scale (18 m), and still 505 mm at the corrected one (31 m). So either many gaps called doors weren't doors, or the floor is wider than 31 m.
- **Ask about every gap the drawing doesn't explain.** Claude names a gap itself only when it shows a door's swing or leaf, or is drawn like the plan's other windows. Every other gap is a question, grouped when gaps look alike, in as many rounds of five as needed.

Day 3 runs the fixed skill, so Koppers' results came from the skill before these fixes.
- **A grid image, at the owner's request.** `findlines.py` also writes `<plan>.grid.png`: the plan, not faded, with a grid labelled like a map (columns A, B, C..., rows 1, 2, 3..., and pixel positions at the edges). Every segment and gap gets its cell, such as `C4`. Claude names the cell in each question and sends the user the grid image, so they can find each place at once and answer with a place of their own ("the wall in D2"). It also gives Claude coordinates for enlarging text.

## Day 3: the Northwind runs (2026-12-04)
Eight Sonnet 5.5 helpers at medium effort ran the fixed skill (with the scale check, the gap rule and the grid) on every Northwind file except the Harbor Tower 3 scan, which the owner watches. Each worked from the prepared image or the PDF only, and was checked afterwards against the true floor with `check.py --built`.

| Floor | File | Walls within 10 cm | Worst | Doors and windows | Questions |
|---|---|---|---|---|---|
| Haifa lab | clean | 100% | 0 mm | 10 of 10 | 0 |
| Haifa lab | scan | 100% | 1 mm | 10 of 10 | 0 |
| Haifa lab | PDF | 100% | 0 mm | 10 of 10 | 0 |
| Harbor Tower 3 | clean | 100% | 0 mm | 14 of 14 | 0 |
| Harbor Tower 3 | PDF | 100% | 0 mm | 14 of 14 | 0 |
| Harbor Tower 4 | clean | 100% | 0 mm | 15 of 15 | 0 |
| Harbor Tower 4 | scan | 100% | 27 mm | 15 of 15 | 0 |
| Harbor Tower 4 | PDF | 100% | 0 mm | 15 of 15 | 0 |

None invented a door or window, and each took 1 to 2 minutes. Every one read the scale from a written dimension, and those that also measured the scale bar found it within 0.4%. On the scans, the small text had to be enlarged to read. Every gap on these plans shows a door swing or window lines, so the gap rule never needed a question. These drawings are far cleaner than real plans, so they show what the method can do at best, not what a client will get.

The helpers' notes on the skill, for if it's built for real:
- `crop.py` saves next to the plan, not in the run folder.
- Comparing two scales leaves two answer files side by side, which are easy to mix up when sending.
- "Check the size against the written dimensions" is circular when the same dimension set the scale; only the scale bar or a second dimension is an independent check.
- The skill doesn't say whether the tiles may be skipped when the overlay is clear (most helpers skipped them on these plans), or what to do when step 0 was done before the session started.
- One helper's first send failed with a server error, probably because several helpers created the "Import spike" building at once; its retry worked. This comes from running the tests side by side, not from the skill.

## Day 3: Society for Savings, with the owner (2026-12-04)
A Sonnet 5.5 session at medium effort ran the fixed skill on the owner's prepared plan; the owner answered its questions. Log: `out/runs/society/log.md` (not in the repository).

| | Result | Bar |
|---|---|---|
| Preparation | 8 min 15 s | at most 15 min: passes |
| Questions and build | about 25 min: 11 questions in 3 rounds | |
| Cleanup in the editor | about 18 min, estimated: 8 min measured (4 to 5 of them on feedback), plus 10 more the owner expects; not finished | under 15 min: fails, narrowly |
| Draft | 69 walls, 25 doors, 3 passages, 39 windows; scale check clear (doors about 0.99 m, inner walls 0.2 m) | |

The scale came from the owner's overall size, 132 by 110 ft. The fixed skill did its job here: Claude asked about every unexplained gap instead of guessing, and its own guesses for wide gaps with nothing drawn (passages) were wrong in most cases, so asking was right. What still went wrong:
- **Windows lost to preparation.** Filling in a wall drawn as two lines, as the checklist says, also filled the east wall's windows, so they were no longer gaps and couldn't be named. The checklist should say to leave windows open.
- **One label per gap, but this plan has doors beside windows** in the same opening. Claude labelled each gap by its larger part; the rest is left for the editor.
- **No way to say a gap is in the wrong place or the wrong length.** Those were left out, to be redrawn in the editor.
- **Tiny breaks** (1 to 5 pixels) should simply take the label of the gap next to them, which is what the owner asked for; the skill doesn't say so.
- **The size check** can't work against an overall size given by the user without knowing if it's to outer faces or centre lines: the floor came out 3% larger than 132 by 110 ft for that reason.
- **Rounding:** imported coordinates come from pixels (339.83 mm). The owner wants them rounded when they come in through the API.

The owner's feedback on the editor itself, separate from the import: windows should be resizable by dragging, like walls; measurements should be round; dragging a wall's end should leave its windows in place and add wall from the dragged end; and the owner wonders whether windows are worth mapping at all.
