# Preparing a floor plan image for import

Before Musical Chairs reads your plan, clean it up so only the walls are left. You know which lines are walls; the import doesn't have to guess. Plan on 10 to 15 minutes for one floor.

You need any image editor. The steps below use **Paint**, which comes with Windows. Other editors have the same tools under similar names.

**Time yourself** from when you open the image to when you save it.

## Before you start
- Use the sharpest copy you have. A scan at 150 to 300 dpi works; a phone photo taken straight from above can work.
- For a PDF, open it and export the page as a PNG first, or skip this checklist: the import reads PDFs from CAD or Visio as they are.

## The checklist
1. **Crop to one floor.** If the sheet has several plans, keep only the floor you're importing.
   *Paint: Select → drag a box around the floor → Crop.*
2. **Keep the scale.** Leave the scale bar, or one written dimension with its line (for example "32 000" along a whole side). Everything else written goes in the next step.
3. **Erase text and furniture.** Room names and numbers, desks, chairs, toilets, the legend, the title, north arrows, dimension lines you aren't keeping.
   *Paint: Select → drag a box → Delete. It fills with white. For text close to a wall, use a smaller box, or the Eraser at a small size.*
4. **Erase other thick marks that aren't walls:** hatching, stair treads, lift shafts' crosses, shading, stains.
5. **Thicken thin walls.** Every wall should be clearly thicker than the thinnest lines on the plan, at least about 3 pixels. Walls drawn as two thin parallel lines need filling in.
   *Paint: Line tool, black, size 3 px or more. Hold Shift to keep the line straight, and draw along the wall. To fill a two-line wall, use Fill (the bucket) inside it, or draw a thick line between the two.*
6. **Leave doors and windows as gaps.** A door is a gap in a wall; its swing (the thin arc) can stay or go. A window can stay as drawn, or be a gap.
7. **Save with a new name**, so the original stays as it was. PNG keeps lines sharpest; JPEG works too.

## Check before you save
- Zoom out: do you see only walls, the gaps in them, and the scale?
- Is every wall you want in Musical Chairs still there, and thicker than any line left?
