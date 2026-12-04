---
name: embroidery-design
description: Use when someone wants a logo, text or artwork turned into something that embroiders well on the Brother SE700's 4x4 inch hoop. Covers simplifying artwork, sizing, colors, fill vs satin, and editing the SVG before running smol-stitch make. Trigger on "make our logo into embroidery", "will this embroider well", "simplify this design", "design a patch", "make it work on a cap".
---

# Embroidery design for the SE700

The person likely has no embroidery experience. Make decisions for them,
explain each in one plain sentence, and show the preview image every time.

## Limits (Brother's SE700 manual)

- Sewing field 100 x 100 mm; keep designs at 95 mm or less per side.
- At most 100,000 stitches; reads `.pes` (use this), `.phc`, `.dst`, `.pen`.

## Rules to apply (full list: docs/03-designing.md)

- Flat colors only; 1 to 4 threads. Each color is a hand re-thread.
- Capital letters at least 6 mm tall, medium or bold weight.
- Lines at least 1 mm wide; shapes at least 2 mm across; gaps at least 1 mm.
- No white background: white is the fabric. `make` drops near-white shapes
  unless `--keep-white`.
- Sizes: tee chest 65 to 90 mm (76 classic), hoodie 75 to 90, tote up to 95,
  cap patch 45 to 60 wide by 45 tall, sleeve 40 to 60.
- Dark garment: one-color designs use `--thread white`.

## Steps

1. Look at the source. Prefer SVG. For PNG/JPG, note it will be traced and
   capped at 80 mm wide.
2. Ask only what you can't infer: what item (tee, hoodie, tote, cap,
   patch, sleeve) and garment color. Default to a tee, light garment.
3. If the art breaks the rules, propose the fix before editing: drop a
   tagline that would be under 6 mm, thicken hairlines, merge near-identical
   colors, remove outlines around text. Say what you'll drop and why.
4. Edit the SVG in a copy under `designs/<name>/`, never the original.
   Stitch types come from group or layer names (ZigZag tokens):
   - `fill` (default): areas and anything over about 7 mm wide.
   - `satin`: strokes and narrow shapes 1 to 7 mm wide (glossy, smooth).
     Bold letters sew well as satin; if a letter comes out ragged in the
     preview, sew that text as fill.
   - `run`: hairlines under 1 mm (`r=3` for a bold triple run).
   - Settings in the same name: `a=45` fill angle, `pc=0.3` pull
     compensation, `t=000000` thread color.
   Example: `<g id="hand satin">...</g><g id="wordmark satin">...</g>`
   (this is how `designs/smol/smol-logo.svg` is built).
5. Run `./smol-stitch make <svg> --for <item>` and read the output:
   size, stitches, threads, and the engine notes file. Notes like "Only
   1.3 mm wide: Satin looks cleaner" are hints for step 4; "too small to
   fill" means enlarge or drop that piece. "more than one hole ... filled
   instead" on a shape that sewed as satin at another size: try a
   slightly smaller `--width`.
6. Show the `-preview.png` (`-preview-dark.png` for white thread; Read it,
   then send it to the person). Compare
   it with the original. Iterate on step 4 until it reads well at actual
   size; two or three rounds is normal.
7. Hand off: the `.pes` path and its `-steps.md` checklist. Offer to send
   it (embroidery-file skill).

## Don'ts

- Don't promise photo-real results or gradients.
- Don't embroider logos the person has no rights to for anything beyond
  personal use; say so once if it comes up.
- Don't edit files in `designs/smol/source/`: they're the originals.
