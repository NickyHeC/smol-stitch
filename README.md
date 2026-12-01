# smol-stitch

Make merch on a **Brother SE700** embroidery machine from a **Mac**, with
no embroidery experience. Logo in, stitches out:

```bash
smol-stitch make logo.svg --for tshirt     # logo -> .pes file, preview, checklist
smol-stitch send out/logo-tshirt/LOGO.pes  # over Wi-Fi, no Windows needed
```

or drag the `.pes` file onto a USB stick. Then hoop the shirt and press
Start.

**New here? Read [docs/00-start-here.md](docs/00-start-here.md).** It
covers everything from the shopping list to the finished shirt.

## Smol Machines merch, ready to sew

No setup needed: put one of these on a USB stick (or `smol-stitch send`
it) and follow its `-steps.md` checklist.

| File | For |
|---|---|
| [SMOL-TEE.pes](designs/smol/ready/SMOL-TEE.pes) | T-shirt, left chest, 76 mm |
| [SMOL-HOODIE.pes](designs/smol/ready/SMOL-HOODIE.pes) | Hoodie, left chest, 85 mm |
| [SMOL-HOODIE-WHITE.pes](designs/smol/ready/SMOL-HOODIE-WHITE.pes) | Same, white thread for dark hoodies |
| [SMOL-LINE-WHITE.pes](designs/smol/ready/SMOL-LINE-WHITE.pes) | "smol machines" on one line in satin (Montserrat), 95 x 9 mm, white thread for a dark sweatshirt |
| [SMOL-TOTE.pes](designs/smol/ready/SMOL-TOTE.pes) | Tote bag, 95 mm |
| [SMOL-CAP-PATCH.pes](designs/smol/ready/SMOL-CAP-PATCH.pes) | Hand patch for a cap, 42 x 46 mm |
| [SMOL-HAND-PATCH.pes](designs/smol/ready/SMOL-HAND-PATCH.pes) | Bigger hand patch, 66 x 70 mm |

![SMOL-TEE preview](designs/smol/ready/SMOL-TEE-preview.png)

## Install (Mac)

```bash
git clone https://github.com/NickyHeC/smol-stitch.git
cd smol-stitch
./install.sh
```

Needs Python 3.9+ (macOS offers to install it). `install.sh` puts
`smol-stitch` on your PATH and installs the stitch engine,
[ZigZag](https://github.com/simpsoka/zigzag) (free, open source, signed by
its developer), after checking its checksum and Apple signature.

## Commands

| Command | What it does |
|---|---|
| `smol-stitch setup` | Checks this Mac, installs the stitch engine |
| `smol-stitch make FILE --for ITEM` | SVG/PNG/JPG to a checked `.pes`, preview, thread sheet and checklist. ITEM: `tshirt` `hoodie` `tote` `patch` `cap` `sleeve` |
| `smol-stitch check FILE.pes` | Size, stitches, threads, sewing time, SE700 limits, preview. Works on any PES |
| `smol-stitch find` | Finds the SE700 on your Wi-Fi and remembers it |
| `smol-stitch send FILE.pes` | Sends to the machine's Wi-Fi pocket |
| `smol-stitch usb FILE.pes` | Copies to a USB stick and ejects it |
| `smol-stitch items` | Lists what you can make |

## Guides

1. [Start here](docs/00-start-here.md): the whole job on one page
2. [Shopping list](docs/01-shopping-list.md): thread, needles, stabilizer
3. [Machine setup](docs/02-machine-setup.md): embroidery foot, bobbin, Wi-Fi
4. [Designing](docs/03-designing.md): what sews well on a 4 x 4 hoop
5. [Hoop and stitch](docs/04-hoop-and-stitch.md): placement, hooping, sewing, finishing
6. [Troubleshooting](docs/05-troubleshooting.md)
7. [Research notes](docs/research.md): how this works and why

## With Claude

Open this folder in Claude Code. Three skills load automatically:

- **embroidery-design**: turns a logo into something that sews well, then
  runs `make` and shows the preview.
- **embroidery-file**: makes, checks and sends files.
- **embroidery-coach**: walks a beginner through setup, hooping, sewing
  and fixes, one step at a time.

## How it works

- **Stitches**: ZigZag's command line does the digitizing (fill with
  underlay, satin, pull compensation). `smol-stitch` adds the beginner
  layer: sizing in millimetres, removing white backgrounds, per-item
  fabric settings, checks and checklists.
- **Wi-Fi**: Brother's transfer app is Windows only. The SE700 runs a small
  HTTPS server; `smol_stitch/wlan.py` speaks it from the Mac using only
  Python's standard library (protocol credits in [NOTICE](NOTICE)).
- **Checks**: `smol_stitch/pes.py` reads PES files with the standard
  library, so any file can be checked against the SE700's limits.

Tests: `python3 -m unittest discover tests` (includes a stand-in SE700
that speaks the machine's TLS).

Not affiliated with Brother.
