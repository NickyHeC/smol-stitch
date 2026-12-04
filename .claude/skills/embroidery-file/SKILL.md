---
name: embroidery-file
description: Use to make, check or send an embroidery file for the Brother SE700 with the smol-stitch CLI. Covers setup, make, check, find, send over Wi-Fi, and copying to a USB stick. Trigger on "make the PES", "send it to the machine", "put it on a USB stick", "check this file", "the machine isn't found", or any .pes file the person mentions.
---

# Making and moving embroidery files

Run commands yourself from the repo root (`./smol-stitch ...` works without
install). Tell the person what each result means in plain words.

## 0. Ready?

`./smol-stitch setup` prints what's missing. If the engine is missing, it
asks before downloading ZigZag (about 63 MB from GitHub; it keeps only the
22 MB command-line tool, not the editor): that download is
the person's call, so ask them first. Pillow is optional (better PNG/JPG
sizing); suggest `python3 -m pip install --user Pillow` only for image
input.

## 1. A file

- Smol Machines merch: use `designs/smol/ready/*.pes` as is (table in
  README.md). Nothing to make.
- Anything else: `./smol-stitch make <file> --for <tshirt|hoodie|tote|patch|cap|sleeve>`
  with `--thread white` for dark garments, `--width MM` to override size.
  For design changes, use the embroidery-design skill first.
- Read the output. Lines starting `✗` are blockers (too big, too many
  stitches): fix and remake. Lines starting `•` are advice.
- Show the person `<out>/<NAME>-preview.png`, or `<NAME>-preview-dark.png`
  for white thread (pale thread vanishes on the light preview).

## 2. Check any PES

`./smol-stitch check FILE.pes`: size, stitches, colors in order with
Brother thread names, sewing time, longest stitch, SE700 limits, and a
`-check.png` drawing. Use this for files from Etsy or other software too.

## 3. Send

Wi-Fi:
1. `./smol-stitch find` (once): scans the Mac's networks for the machine
   and remembers it in `~/.config/smol-stitch/config.json`.
2. `./smol-stitch send FILE.pes` (or `--to NAME_OR_IP`).
3. Tell them the on-machine steps the command prints (pocket key, Wi-Fi
   pocket, design, Set). The Wi-Fi pocket empties at power-off.

The machine's Wi-Fi sleeps when idle, so `find` and `send` may wait up to
about 45 seconds for it to wake; that's normal. If `find` finds nothing,
go through, in order: machine screen awake; its
Wi-Fi on and on the same 2.4 GHz network (not a guest network); macOS
Local Network permission for Terminal (System Settings > Privacy &
Security > Local Network); then `--to` with the IP shown in the machine's
Wi-Fi settings. If `send` gets an HTTP error, the CLI retries with ZigZag's
sender automatically. Last resort: USB.

USB:
- `./smol-stitch usb FILE.pes`: copies to the one stick plugged in, removes
  the macOS `._` sidecar file, ejects. Warns if the stick isn't FAT32;
  reformatting erases the stick, so the person decides.
- On the machine: pocket key, USB key, design, Set.

## Facts to keep straight

- The SE700 reads `.pes`, `.phc`, `.dst`, `.pen`; 100 x 100 mm; 100,000
  stitches; Wi-Fi is 2.4 GHz only (manual 888-P10).
- Thread colors in a PES are labels; the machine sews whatever is
  threaded.
- The Wi-Fi protocol is unofficial (reverse-engineered); if a firmware
  update breaks it, USB still works.
