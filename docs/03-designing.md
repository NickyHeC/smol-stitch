# What sews well on a 4 x 4 inch hoop

Thread is not ink. Every line is made of stitches about 0.4 mm apart, and
thread is 0.3 to 0.4 mm thick, so small details close up and gradients
can't exist. Designs that look great as stickers often look muddy as
embroidery. These rules keep it clean.

## The SE700's limits (Brother's numbers)

- Sewing area: **100 x 100 mm** (4 x 4 in). Keep designs at **95 mm or
  less** on each side: hooping is never perfectly square.
- At most **100,000 stitches** per design (a full 4 x 4 filled square is
  about 25,000, so this is rarely the limit).
- Files: `.pes` (best), `.phc`, `.dst`, `.pen`.

`smol-stitch make` and `smol-stitch check` test all of these for you.

## Design rules

| Rule | Why |
|---|---|
| **Flat colors, no gradients, no photos** | Each color is a separate thread. |
| **1 to 4 colors** | Every color is a stop where you re-thread by hand. |
| **Text at least 6 mm tall** (capital letters), bold or medium weight | Smaller letters close up; thin fonts break into dots. |
| **Lines at least 1 mm wide** | Thinner lines can only be a single running stitch, which looks faint. |
| **Shapes at least 2 mm across** | Smaller dots vanish into the fabric. |
| **Gaps at least 1 mm** between shapes | Thread spreads and fills small gaps. |
| **No white background** | White parts are the fabric showing through. `make` removes white shapes for you. |
| **Outlines around text: skip them** | A thin outline 0.5 mm off a letter sews as a blur. |
| **Bold beats delicate** | When in doubt, thicker lines and bigger text. |

## Picking colors

- Think **thread on fabric**, not ink on paper. Black logo on a white tee,
  white logo on a black hoodie. Contrast matters more than exact hue.
- A one-color logo is the easiest first project.
- `make` matches colors to Brother's thread names; the thread list it
  prints is what to buy or pull from your box. The machine itself doesn't
  care: it pauses between colors and you can load any spool.

## Sizes that look right

| Item | Width |
|---|---|
| Left chest on a tee | 65 to 90 mm (2.5 to 3.5 in); 76 mm is classic |
| Left chest on a hoodie | 75 to 90 mm |
| Center of a tote | 80 to 95 mm (the 4 x 4 hoop is the limit) |
| Cap patch | 45 to 60 mm |
| Sleeve | 40 to 60 mm |

## File types

- **SVG** (vector) is best: every edge is exact and size is free.
  Export from Figma, Illustrator, Inkscape, Affinity or Canva as SVG.
  Turn text into outlines first ("Outline stroke", "Create outlines",
  "Object to path") so the right font is used.
- **PNG or JPG** works: it's traced into flat shapes. Use a large,
  sharp image (1000 px or more wide) with a plain white or transparent
  background and few flat colors. Comes out at most 80 mm wide.
- **AI, PDF, EPS**: open in any of the apps above and export as SVG.

## Working with Claude on a design

Open this repo in Claude Code and describe what you want: "make our logo
work as a 60 mm cap patch", "simplify this to two colors", "the text is too
small, what can we drop?". The `embroidery-design` skill follows these
rules, edits the SVG, runs `make`, and shows you the preview.

## Using someone else's art

Embroidering a logo you don't have rights to, for anything beyond
yourself, is a trademark and copyright problem. The Smol Machines files in
this repo are for Smol Machines merch.
