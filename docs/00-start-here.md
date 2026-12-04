# Start here

You have a Brother SE700, a Mac, and a logo. This page takes you from
nothing to a finished shirt. No embroidery experience needed. Read it once
top to bottom before you start; it takes ten minutes.

## How embroidery works, in one paragraph

The machine can't print a picture. It sews a **stitch file** (`.pes`): a
list of needle positions, one per stitch, with a pause wherever you change
thread color. Your fabric is clamped tight in a plastic **hoop**, the hoop
clicks onto an arm that moves it under the needle, and the machine sews the
file. A sheet of **stabilizer** under the fabric keeps it from stretching
or puckering. That's the whole trick: right file, right stabilizer, fabric
hooped flat.

## The whole job

| Step | What you do | Time | Guide |
|---|---|---|---|
| 0 | Buy supplies (once) | | [01-shopping-list.md](01-shopping-list.md) |
| 1 | Set up the machine for embroidery (once) | 20 min | [02-machine-setup.md](02-machine-setup.md) |
| 2 | Get a stitch file: use a ready one, or make one | 2 min | below |
| 3 | Send the file to the machine (Wi-Fi or USB stick) | 1 min | below |
| 4 | Mark the garment, hoop it, sew it | 20 to 40 min | [04-hoop-and-stitch.md](04-hoop-and-stitch.md) |
| 5 | Something went wrong | | [05-troubleshooting.md](05-troubleshooting.md) |

**Do a practice run first.** Sew your first design on a scrap of plain
cotton (an old pillowcase) with tear-away stabilizer (cut-away works too),
not on the shirt you care about. It costs 15 minutes and shows you every
step.

## Step 2: get a stitch file

### Reference files: the Smol Machines logo

These are already made and checked, one for each item. They show what a
finished file looks like; the logo is for reference only, not for use
(see [NOTICE](../NOTICE)). For your own logo, see "Your own logo" below.

| File | For | Size |
|---|---|---|
| `designs/smol/ready/SMOL-TEE.pes` | T-shirt, left chest | 76 x 34 mm |
| `designs/smol/ready/SMOL-HOODIE.pes` | Hoodie or sweatshirt, left chest | 85 x 38 mm |
| `designs/smol/ready/SMOL-HOODIE-WHITE.pes` | Same, labeled for white thread (dark garments) | 85 x 38 mm |
| `designs/smol/ready/SMOL-LINE-WHITE.pes` | Sweatshirt or hoodie, left chest: "smol machines" on one line in satin (Montserrat), white thread. Use a topper on fleece. | 95 x 9 mm |
| `designs/smol/ready/SMOL-TOTE.pes` | Canvas tote, center | 95 x 42 mm |
| `designs/smol/ready/SMOL-CAP-PATCH.pes` | Hand patch to put on a cap | 42 x 46 mm |
| `designs/smol/ready/SMOL-HAND-PATCH.pes` | Bigger hand patch | 66 x 70 mm |

Each has a `-preview.png` (what it will look like), a `-worksheet.html`
(print it: the thread list) and a `-steps.md` (your checklist for that
item). Thread color is only a label: the machine sews whatever thread you
put on it, so `SMOL-TEE.pes` sewn with white thread on a black shirt works.

### Your own logo

On a Mac, once:

```bash
git clone https://github.com/NickyHeC/smol-stitch.git
cd smol-stitch
./install.sh
```

`install.sh` checks Python, installs the stitch engine (ZigZag, free) and
puts `smol-stitch` on your PATH. Then, any time:

```bash
smol-stitch make my-logo.svg --for tshirt
```

`--for` is one of `tshirt`, `hoodie`, `tote`, `patch`, `cap`, `sleeve`
(`smol-stitch items` lists them). It picks the size and the stitch settings
for that fabric, then prints the size, stitch count, sewing time and the
threads in order, and writes a folder `out/my-logo-tshirt/` with the `.pes`
file, a preview, a printable thread sheet and a checklist made for that
item.

**SVG is best.** A PNG or JPG works (it's traced into shapes first), but
comes out at most 80 mm wide and edges are less crisp. Before you make your
own design, read [03-designing.md](03-designing.md): one page on what
sews well on a 4 x 4 inch hoop.

Useful options:
- `--thread white`: one-color design in white, for a dark garment.
- `--width 60`: a different width, in millimetres.
- `--satin`: sew line drawings as glossy satin columns instead of fill.

## Step 3: send the file to the machine

### Wi-Fi (no stick needed)

The SE700 has Wi-Fi. Brother's own app for it is Windows only, so
`smol-stitch` speaks to the machine directly. One time: join the machine
to your Wi-Fi ([02-machine-setup.md](02-machine-setup.md), part 6), then on
the Mac:

```bash
smol-stitch find
```

It finds the machine and remembers it. Then, for each design:

```bash
smol-stitch send out/my-logo-tshirt/MY_LOGO.pes
```

The first time, macOS asks whether Terminal may find devices on your local
network: click **Allow**.

On the machine: on the screen where you pick the kind of embroidery
pattern, touch the **pocket** key (saved patterns), then the **Wi-Fi
pocket**, your design, then **Set**. The Wi-Fi pocket empties when the
machine turns off, so send again next time (or save it to the machine's
memory from that screen).

### USB stick

Any small USB stick formatted **MS-DOS (FAT)** (FAT32). Plug it into the
Mac:

```bash
smol-stitch usb out/my-logo-tshirt/MY_LOGO.pes
```

It copies the file and ejects the stick. Or just drag the `.pes` file onto
the stick in Finder and eject it. Plug the stick into the USB port on the
right side of the machine, touch the **pocket** key, then the **USB** key,
your design, **Set**.

No Mac at all? Email the `.pes` file to yourself, save it to a USB stick
from any computer, done.

## Step 4: hoop and sew

[04-hoop-and-stitch.md](04-hoop-and-stitch.md) walks through it with
placement for each item. Short version:

1. Mark the center of where the logo goes with a small chalk cross.
2. Stabilizer under, garment on top, inner ring pressed in, screw
   tightened: smooth, flat, not stretched.
3. Hoop onto the machine, roll the rest of the garment out of the way.
4. Thread color 1, hold the tail, press Start/Stop, stop after 5 or 6
   stitches, snip the tail, Start/Stop again.
5. The machine stops and cuts the thread after each color. Change thread,
   press Start/Stop.
6. Unhoop, trim the stabilizer, press it from the back.

## Asking Claude for help

This repo includes Claude skills (in `.claude/skills/`). Open the folder
with Claude Code and say things like "make the smol logo for a hoodie",
"my thread keeps breaking", or "walk me through hooping a tote". Claude
will run the commands and coach you step by step.
