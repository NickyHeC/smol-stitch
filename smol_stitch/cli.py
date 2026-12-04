"""smol-stitch: from a logo file to stitches on a Brother SE700, from a Mac.

    smol-stitch setup                       install the stitch engine (once)
    smol-stitch make logo.svg --for tshirt  logo -> PES file, preview, steps
    smol-stitch send out/logo-tshirt/LOGO.pes   over Wi-Fi to the machine
    smol-stitch usb  out/logo-tshirt/LOGO.pes   or onto a USB stick
"""

import argparse
import json
import os
import re
import sys
import textwrap

from . import engine, pes, prep, presets, usb, wlan

CONFIG = os.path.expanduser("~/.config/smol-stitch/config.json")
DOCS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs")

ON_MACHINE_WIFI = [
    "On the SE700 (embroidery unit attached, machine on):",
    "  1. On the screen where you pick the kind of embroidery pattern, touch the",
    "     pocket key (the one for saved patterns).",
    "  2. Touch the Wi-Fi pocket, touch your design, then touch Set.",
    "  The Wi-Fi pocket empties when the machine turns off or sleeps; to keep a",
    "  design, save it to the machine's memory from the same screen.",
]
ON_MACHINE_USB = [
    "On the SE700 (embroidery unit attached, machine on):",
    "  1. Plug the stick into the USB port on the right side of the machine.",
    "  2. On the screen where you pick the kind of embroidery pattern, touch the",
    "     pocket key, then the USB key, touch your design, then touch Set.",
]


def say(*lines):
    for line in lines:
        print(line, flush=True)


def fail(msg):
    print(f"\n  ✗ {msg}\n", file=sys.stderr)
    sys.exit(1)


def ask_yes(question):
    if not sys.stdin.isatty():
        return False
    return input(f"{question} [y/N] ").strip().lower() in ("y", "yes")


def load_config():
    try:
        with open(CONFIG) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_config(cfg):
    os.makedirs(os.path.dirname(CONFIG), exist_ok=True)
    with open(CONFIG, "w") as f:
        json.dump(cfg, f, indent=2)


def need_engine():
    binary = engine.find()
    if not binary:
        fail("The stitch engine (ZigZag) isn't installed. Run:  smol-stitch setup")
    return binary


# ---------------------------------------------------------------- setup

def cmd_setup(args):
    say("smol-stitch setup", "")
    ok = True
    if sys.version_info < (3, 9):
        say(f"  ✗ Python {sys.version.split()[0]} is too old; install Python 3.9 or newer.")
        ok = False
    else:
        say(f"  ✓ Python {sys.version.split()[0]}")

    binary = engine.find()
    if binary:
        say(f"  ✓ Stitch engine: {engine.version(binary)} ({binary})")
    else:
        say("  • The stitch engine (ZigZag, free and open source) isn't installed.")
        if args.yes or ask_yes("    Download it (about 63 MB) and install its 22 MB command-line tool now?"):
            binary = engine.install(say=lambda m: say("    " + m))
            say(f"  ✓ Stitch engine: {engine.version(binary)}")
        else:
            say("    Skipped. Install it later with: smol-stitch setup")
            ok = False

    if prep.have_pillow():
        say("  ✓ Pillow (for PNG and JPG logos)")
    else:
        say("  • Pillow isn't installed. SVG logos work without it; PNG/JPG logos")
        say("    work better with it. Install with:  python3 -m pip install --user Pillow")

    m = load_config().get("machine")
    if m:
        say(f"  ✓ Machine remembered: {m.get('name') or 'SE700'} at {m['ip']}")
    else:
        say("  • No machine remembered yet. When the SE700 is on and on Wi-Fi, run:",
            "    smol-stitch find")
    say("", "Ready." if ok else "Almost ready: see the items above.",
        f"Beginner guide: {os.path.join(DOCS, '00-start-here.md')}")


# ---------------------------------------------------------------- make

def _out_dir(args, stem):
    return args.out or os.path.join("out", f"{stem}-{args.item}")


def _short_name(stem):
    return re.sub(r"[^A-Za-z0-9]+", "_", stem).strip("_").upper()[:12] or "DESIGN"


def _fit_width(preset, aspect_w, aspect_h, requested):
    width = requested or preset["width_mm"]
    height = width * aspect_h / aspect_w
    if height > preset["max_height_mm"]:
        width = preset["max_height_mm"] * aspect_w / aspect_h
    return min(width, pes.SE700_FIELD_MM - 5)


def cmd_make(args):
    src = args.input
    if not os.path.isfile(src):
        fail(f"Can't find {src}")
    binary = need_engine()
    preset = presets.get(args.item)
    stem = os.path.splitext(os.path.basename(src))[0]
    out = _out_dir(args, stem)
    os.makedirs(out, exist_ok=True)
    name = _short_name(stem)
    pes_path = os.path.join(out, f"{name}.pes")
    preview = os.path.join(out, f"{name}-preview.png")
    sheet = os.path.join(out, f"{name}-worksheet.html")
    hat = False

    say(f"Making {preset['label'].lower()} embroidery from {src}")

    if prep.is_raster(src):
        target = min(args.width or preset["width_mm"], prep.TRACE_WIDTH_MM)
        if (args.width or preset["width_mm"]) > prep.TRACE_WIDTH_MM:
            say(f"  • Image logos come out at most {prep.TRACE_WIDTH_MM:.0f} mm wide; "
                "use an SVG for bigger.")
        if not prep.have_pillow():
            say("  • Pillow isn't installed, so the image is used as is (its size may be off).")
        staged = os.path.join(out, f"{name}-prepped.png")

        def build(width):
            prep.prep_raster(src, staged, width)
            return engine.convert(binary, staged, [pes_path], fabric=preset["fabric"], hat=hat)
    else:
        try:
            aw, ah = prep.svg_aspect(src)
        except Exception as e:
            fail(f"Can't read {src} as an SVG: {e}")
        target = _fit_width(preset, aw, ah, args.width)
        staged = os.path.join(out, f"{name}-prepped.svg")

        def build(width):
            removed, kept = prep.prep_svg(src, staged, width, keep_white=args.keep_white,
                                          thread=args.thread, satin=args.satin)
            if kept == 0:
                fail("Nothing left to stitch: every shape was white. If the logo is meant "
                     "to be white thread, add --keep-white (and pick a dark garment).")
            build.removed = removed
            return engine.convert(binary, staged, [pes_path], fabric=preset["fabric"], hat=hat)

    # Build, measure, and correct the size once: logos often have empty
    # margins, so the stitched art is narrower than the file.
    width = target
    notes = build(width)
    for _ in range(2):
        got_w, got_h = pes.read(pes_path).size_mm
        if not got_w or abs(got_w - target) / target < 0.03:
            break
        width *= target / got_w
        if got_h * target / got_w > preset["max_height_mm"]:
            width *= preset["max_height_mm"] / (got_h * target / got_w)
        if prep.is_raster(src):
            width = min(width, prep.TRACE_WIDTH_MM)
        notes = build(width)

    engine.convert(binary, staged, [preview, sheet], fabric=preset["fabric"], hat=hat)
    design = pes.read(pes_path)
    if pes.is_light(design):
        # The engine draws on light fabric, where pale thread disappears.
        pes.render_png(design, os.path.join(out, f"{name}-preview-dark.png"))
    if getattr(build, "removed", 0):
        say(f"  • Took out {build.removed} white background shape(s): the fabric shows there.")
    _report(design, pes_path, preset, notes, out, name)


def _report(design, pes_path, preset, notes, out, name):
    w, h = design.size_mm
    blockers = pes.problems(design)
    warns = pes.warnings(design)
    rows = pes.thread_list(design)
    say("",
        f"  Design:    {w:.0f} x {h:.0f} mm ({w / 25.4:.1f} x {h / 25.4:.1f} in), "
        f"fits the 4x4 hoop: {'yes' if not blockers else 'NO'}",
        f"  Stitches:  {design.stitch_count:,}  (about {design.minutes():.0f} minutes of sewing)",
        f"  Threads:   {len(rows)} color(s), in this order:")
    for step, tname, count in rows:
        say(f"               {step}. {tname}  ({count:,} stitches)")
    for b in blockers:
        say(f"  ✗ {b}")
    for wmsg in warns:
        say(f"  • {wmsg}")
    if notes:
        with open(os.path.join(out, f"{name}-engine-notes.txt"), "w") as f:
            f.write("\n".join(notes) + "\n")
        say(f"  • The engine left {len(notes)} technical note(s) in {name}-engine-notes.txt "
            "(safe to ignore for a first try).")
    steps = os.path.join(out, f"{name}-steps.md")
    with open(steps, "w") as f:
        f.write(steps_sheet(design, preset, name))
    say("",
        f"  Files in {out}/:",
        f"    {name}.pes               the file for the machine",
        f"    {name}-preview.png       what it will look like",
        *([f"    {name}-preview-dark.png  the same on a dark garment"]
          if pes.is_light(design) else []),
        f"    {name}-worksheet.html    printable thread list",
        f"    {name}-steps.md          your step-by-step checklist",
        "",
        "  Next, send it to the machine:",
        f"    smol-stitch send {pes_path}      (Wi-Fi)",
        f"    smol-stitch usb  {pes_path}      (USB stick)")
    if blockers:
        sys.exit(1)


def steps_sheet(design, preset, name):
    w, h = design.size_mm
    # Inserted text keeps the template's 4-space indent so dedent works.
    threads_md = "\n    ".join(f"{s}. **{t}** ({c:,} stitches)" for s, t, c in pes.thread_list(design))
    topper = f"- Topper: {preset['topper']}\n    " if preset["topper"] else ""
    return textwrap.dedent(f"""\
    # {name}: {preset['label']}

    Design {w:.0f} x {h:.0f} mm, {design.stitch_count:,} stitches, about
    {design.minutes():.0f} minutes. Full guide: `docs/00-start-here.md`.

    ## Have ready
    - Stabilizer: {preset['stabilizer']}
    {topper}- Needle: {preset['needle']}
    - Bobbin: white 60 wt embroidery bobbin thread (the pre-wound one that came with the machine is fine).
    - Top thread, in sewing order:

    {threads_md}

    ## Mark where it goes
    {preset['placement']}

    Mark the center with a chalk pencil or a washable marker: a small cross,
    one line straight down the garment and one straight across.

    ## Hoop it
    1. Loosen the hoop screw and take the inner ring out.
    2. Lay the outer ring flat, put the stabilizer on it, then the garment
       right side up, with the cross in the middle.
    3. Press the inner ring in. The cross lines should line up with the
       marks on the hoop's edges (or use the clear embroidery sheet).
    4. Tighten the screw. The fabric should be smooth and tap like a drum,
       but not stretched: knit shirts must look the same as when lying flat.

    ## Sew it
    1. Embroidery foot "Q" and a 75/11 needle on; embroidery unit attached
       (machine off while attaching it).
    2. Load the design ({name}) from Wi-Fi or USB, check it shows centered,
       touch Set, then the embroidery key.
    3. Slide the hoop in until it clicks. Roll the rest of the garment so it
       can't get under the needle or hang off the table.
    4. Thread color 1. Hold the thread end lightly, lower the foot, press
       Start/Stop. After 5 or 6 stitches press it again and snip the tail.
    5. Press Start/Stop. The machine stops and cuts the thread at the end
       of each color. Re-thread the next color and repeat.
    6. When it says it's finished, snip any loose jumps between parts.

    ## Finish
    {preset['notes']}
    Unhoop, cut the stabilizer about 6 mm (1/4 in) outside the stitching
    (tear-away: tear it), and press from the back with a cloth over it.
    """)


# ---------------------------------------------------------------- check

def cmd_check(args):
    try:
        design = pes.read(args.file)
    except (OSError, ValueError) as e:
        fail(str(e))
    out = os.path.dirname(args.file) or "."
    name = os.path.splitext(os.path.basename(args.file))[0]
    preview = os.path.join(out, f"{name}-check.png")
    pes.render_png(design, preview)
    w, h = design.size_mm
    blockers = pes.problems(design)
    say(f"{args.file}",
        f"  {w:.1f} x {h:.1f} mm, {design.stitch_count:,} stitches, "
        f"{len(design.colors)} color(s), about {design.minutes():.0f} min",
        f"  Longest stitch {design.max_stitch_mm:.1f} mm, {design.jump_count} jumps/cuts")
    for step, tname, count in pes.thread_list(design):
        say(f"    {step}. {tname} ({count:,} stitches)")
    for b in blockers:
        say(f"  ✗ {b}")
    for wmsg in pes.warnings(design):
        say(f"  • {wmsg}")
    say(f"  Preview: {preview}", "  OK for the SE700." if not blockers else "")
    if blockers:
        sys.exit(1)


# ---------------------------------------------------------------- wifi

def _pick_machine(args):
    cfg = load_config()
    if args.to:
        if re.fullmatch(r"\d+\.\d+\.\d+\.\d+", args.to):
            return args.to, None
        say(f"Looking for a machine named {args.to!r} ...")
        for ip, i in wlan.find():
            if (i.get("name") or "").strip().lower() == args.to.strip().lower():
                return ip, i
        fail(f"No machine named {args.to!r} answered. Is it on and on the same Wi-Fi?")
    if cfg.get("machine"):
        return cfg["machine"]["ip"], None
    return _find_one()


def _find_one():
    say("Looking for the machine on this Wi-Fi (up to 45 seconds if it's asleep) ...")
    hits = wlan.find()
    if not hits:
        fail("No Brother machine answered. Check:\n"
             "    - the machine is on and its screen is awake (touch it)\n"
             "    - its Wi-Fi is on and on the same network as this Mac (2.4 GHz)\n"
             "    - macOS allowed Terminal to find devices on the local network\n"
             "      (System Settings > Privacy & Security > Local Network)\n"
             "  Or use a USB stick:  smol-stitch usb FILE.pes")
    if len(hits) == 1:
        return hits[0]
    for n, (ip, i) in enumerate(hits, 1):
        say(f"  {n}. {i.get('name') or 'Brother machine'} at {ip}")
    choice = input("Which one? ").strip() if sys.stdin.isatty() else "1"
    ip, i = hits[int(choice) - 1]
    return ip, i


def cmd_find(args):
    ip, i = _find_one()
    cfg = load_config()
    cfg["machine"] = {"ip": ip, "name": (i or {}).get("name")}
    save_config(cfg)
    field = wlan.field_mm(i or {})
    say(f"  ✓ {(i or {}).get('name') or 'Brother machine'} at {ip}"
        + (f", sewing field {field[0]:.0f} x {field[1]:.0f} mm" if field else ""),
        "  Remembered. `smol-stitch send FILE.pes` will use it.")


def cmd_send(args):
    path = args.file
    if not os.path.isfile(path):
        fail(f"Can't find {path}")
    if path.lower().endswith(".pes"):
        blockers = pes.problems(pes.read(path))
        if blockers:
            fail("This file won't work on the SE700:\n    " + "\n    ".join(blockers))
    ip, i = _pick_machine(args)
    try:
        if i is None:
            say("Waking the machine's Wi-Fi (it sleeps when idle; up to 35 seconds) ...")
            i = wlan.wake_and_ask(ip)
            if i is None:
                raise OSError("no answer")
        if not wlan.takes_designs(i):
            fail(f"The machine at {ip} doesn't take designs over Wi-Fi.")
        size = wlan.send(ip, path)
    except (wlan.MachineError, OSError) as e:
        binary = engine.find()
        if binary and isinstance(e, wlan.MachineError) and "HTTP" in str(e):
            say(f"  • {e}; trying the engine's Wi-Fi sender ...")
            try:
                engine.send_wlan(binary, path, ip)
                size = os.path.getsize(path)
            except engine.EngineError as e2:
                fail(f"Couldn't send: {e2}\n  Use a USB stick instead:  smol-stitch usb {path}")
        else:
            cfg = load_config()
            if cfg.get("machine", {}).get("ip") == ip and not args.to:
                say(f"  • The remembered machine at {ip} didn't answer: {e}")
                ip, i = _find_one()
                size = wlan.send(ip, path)
            else:
                fail(f"Couldn't send: {e}\n  Use a USB stick instead:  smol-stitch usb {path}")
    cfg = load_config()
    cfg["machine"] = {"ip": ip, "name": (i or {}).get("name")}
    save_config(cfg)
    say(f"  ✓ Sent {os.path.basename(path)} ({size:,} bytes) to "
        f"{(i or {}).get('name') or 'the machine'} at {ip}", "", *ON_MACHINE_WIFI)


# ---------------------------------------------------------------- usb

def cmd_usb(args):
    path = args.file
    if not os.path.isfile(path):
        fail(f"Can't find {path}")
    if path.lower().endswith(".pes"):
        blockers = pes.problems(pes.read(path))
        if blockers:
            fail("This file won't work on the SE700:\n    " + "\n    ".join(blockers))
    if args.volume:
        vol, info = args.volume, {}
    else:
        found = usb.sticks()
        if not found:
            fail("No USB stick found. Plug one into this Mac and try again.")
        if len(found) > 1:
            for n, (v, _) in enumerate(found, 1):
                say(f"  {n}. {v}")
            choice = input("Which one? ").strip() if sys.stdin.isatty() else "1"
            vol, info = found[int(choice) - 1]
        else:
            vol, info = found[0]
    if info and not usb.fs_ok(info):
        say(f"  • {vol} is formatted {usb.fs_name(info)}. Brother machines read FAT32; if the",
            "    machine doesn't list the design, reformat the stick in Disk Utility as",
            "    \"MS-DOS (FAT)\" (this erases it) and run this again.")
    dest = usb.copy(path, vol)
    say(f"  ✓ Copied to {dest}")
    if not args.no_eject:
        usb.eject(vol)
        say("  ✓ Ejected. You can unplug the stick.")
    say("", *ON_MACHINE_USB)


# ---------------------------------------------------------------- misc

def cmd_items(args):
    for key, p in presets.PRESETS.items():
        say(f"  {key:8} {p['label']}  (logo up to {p['width_mm']} mm wide)")


def cmd_guide(args):
    say("Guides (open in any text editor, or on GitHub):")
    for f in sorted(os.listdir(DOCS)):
        if f.endswith(".md"):
            say(f"  {os.path.join(DOCS, f)}")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="smol-stitch", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("setup", help="check this Mac and install the stitch engine")
    p.add_argument("-y", "--yes", action="store_true", help="install without asking")
    p.set_defaults(fn=cmd_setup)

    p = sub.add_parser("make", help="turn an SVG or PNG logo into a PES file")
    p.add_argument("input", help="logo file: .svg (best) or .png/.jpg")
    p.add_argument("--for", dest="item", default="tshirt", choices=sorted(presets.PRESETS),
                   help="what you're embroidering (default: tshirt)")
    p.add_argument("--width", type=float, help="logo width in mm (default: right for --for)")
    p.add_argument("--thread", help="sew everything in one color, e.g. white for a black shirt")
    p.add_argument("--keep-white", action="store_true",
                   help="keep white shapes (only for white thread)")
    p.add_argument("--satin", action="store_true",
                   help="sew shapes as satin columns (glossy; good for line drawings)")
    p.add_argument("-o", "--out", help="output folder (default: out/NAME-ITEM)")
    p.set_defaults(fn=cmd_make)

    p = sub.add_parser("check", help="check any PES file against the SE700 and draw it")
    p.add_argument("file")
    p.set_defaults(fn=cmd_check)

    p = sub.add_parser("find", help="find the machine on Wi-Fi and remember it")
    p.set_defaults(fn=cmd_find)

    p = sub.add_parser("send", help="send a PES file to the machine over Wi-Fi")
    p.add_argument("file")
    p.add_argument("--to", help="machine name or IP address (default: the remembered one)")
    p.set_defaults(fn=cmd_send)

    p = sub.add_parser("usb", help="copy a PES file to a USB stick and eject it")
    p.add_argument("file")
    p.add_argument("--volume", help="the stick, e.g. /Volumes/STICK (default: the one plugged in)")
    p.add_argument("--no-eject", action="store_true")
    p.set_defaults(fn=cmd_usb)

    sub.add_parser("items", help="list what you can make").set_defaults(fn=cmd_items)
    sub.add_parser("guide", help="list the beginner guides").set_defaults(fn=cmd_guide)

    args = ap.parse_args(argv)
    try:
        args.fn(args)
    except KeyboardInterrupt:
        sys.exit(130)
    except (engine.EngineError, wlan.MachineError) as e:
        fail(str(e))
