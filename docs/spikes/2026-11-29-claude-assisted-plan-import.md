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
