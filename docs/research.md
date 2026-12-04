# Research notes: how this was put together

Written 2026-11-30. What was checked, what was chosen, and why.

## The machine

From Brother's SE700 Operation Manual (product code 888-P10, also covers
the SE725 and LB5500), Specifications and Chapter 4:

- Embroidery area: 10 x 10 cm max. One hoop size (4 x 4 in) in the box.
- Embroidery files it reads: `.pes`, `.phc`, `.dst`, `.pen`. Saves as
  `.phc`.
- Up to 100,000 stitches per pattern; memory up to 1024 KB or 20 patterns.
- Max embroidery speed 400 stitches per minute.
- USB port for a flash drive; Brother doesn't list a file system and says
  some drives won't work. FAT32 is the safe choice (every Brother machine
  reads it). Folders are allowed on the SE700.
- Wireless LAN: 802.11 b/g/n, **2.4 GHz only**, no WPA/WPA2 Enterprise.
  Brother's computer-side software is **Design Database Transfer
  (Windows only)** or PE-DESIGN 11+ (Windows).
- Designs sent over Wi-Fi land in a "wireless function pocket" that empties
  when the machine turns off.
- Embroidery foot "Q", 75/11 needle, 60 wt bobbin thread (class 15 SA156
  bobbins), tension dial 2 to 6 for embroidery.
- Automatic thread cutting at the end of each color (on by default). Jump
  threads within a color are trimmed by hand.

## Getting from Mac to machine without Windows

The question was whether a Windows VM (or a Windows box elsewhere) was
needed to use the Wi-Fi. It isn't.

| Option | Verdict |
|---|---|
| **Windows VM on the Mac** running Design Database Transfer | Works in principle, but it's a 20+ GB Windows install, a license on Apple Silicon (Windows 11 ARM), bridged networking so the VM can reach the machine, and a second app to learn. Too heavy for friends. |
| **Windows machine elsewhere** | Same software, plus file syncing. No. |
| **Artspira (Brother's phone app)** | Brother lists the SE700 among Artspira machines and third-party guides say it imports PES. Good for a phone-only friend, but it's a separate account-based app and the Mac workflow can't drive it. Mentioned as an alternative only. |
| **Speak the machine's protocol from the Mac** | Chosen. The machine runs a small HTTPS server; several open-source projects documented what Design Database Transfer sends. It needs no pairing or password and was reported working on an SE700 by Mac Stitch Drop. |
| **USB stick** | Always works. Kept as the fallback. |

The protocol, as implemented in `smol_stitch/wlan.py`:

- HTTPS on port 443, self-signed certificate, TLS 1.2. Firmware differs:
  our SE700 (firmware 1.72, tested 2026-11-30) accepts only ECDHE-RSA
  ciphers and refuses static RSA; other projects report machines that
  accept only static RSA, which Python's defaults refuse (a test in
  `tests/` proves that part). `wlan.py` allows both for that one local
  connection and falls back to the system `curl` if needed.
- The machine's Wi-Fi sleeps when idle. Measured on our SE700: the first
  knock went unanswered for about 20 seconds, then it answered in under
  one. `find` asks every address, then keeps knocking on the devices
  present on the network for up to 35 seconds; `send` wakes the
  remembered machine the same way.
- `GET /info`: JSON naming the machine, its field (0.1 mm units) and APIs
  (`pedxml` means it takes designs).
- `POST /sewing/sewing.cgi` with `req_appstate=2`: memory status.
- Same with `req_appstate=3` and a multipart body built byte for byte as
  the Windows app sends it: the design goes to the Wi-Fi pocket.
- The machine only answers the User-Agent `Design Database Transfer`.
- Finding the machine: there's no announcement (no Bonjour), so we ask
  every address on the Mac's /24 networks, as the Windows app does.

**Not yet verified on our own machine.** Tested against a local stand-in
(`tests/fake_machine.py`) that enforces the same TLS. The first real send
to the SE700 is the remaining check. If our request is refused,
`smol-stitch send` retries with ZigZag's own sender, which handles a
second request format some firmware versions want.

Sources for the protocol (read for behavior; our code is our own):
Mac Stitch Drop (github.com/george-vice/mac-stitch-drop, MIT, reports an
SE700), ZigZag's `wlan.rs` (github.com/simpsoka/zigzag, Apache-2.0),
Ember Bridge (github.com/EmberSoftwareInc/ember-bridge, MIT), Brother
Embroidery Connect (github.com/evozago/brother-embroidery-connect, MIT),
Brother WiFi Transfer's PROTOCOL.md (github.com/tminichetti/brother-wifi-transfer).

## Turning PNG/SVG into stitches

"Digitizing" is the real work: choosing fill vs satin vs running stitch,
underlay, pull compensation, stitch order, lock stitches. Options:

| Tool | Mac | Command line | Notes |
|---|---|---|---|
| **ZigZag** (github.com/simpsoka/zigzag) | Yes, signed and notarized | `zigzag convert logo.svg -o logo.pes -o preview.png -o sheet.html` | Apache-2.0, Rust, very active (v0.1.15 on 2026-11-30). Fill with underlay, satin columns, pull compensation, fabric presets, Brother thread palette, PNG tracing, design checks, an SE700 machine profile, Wi-Fi and USB send, an MCP server. **Chosen as the engine.** |
| **Ink/Stitch** (inkstitch.org) | Yes, as an Inkscape extension | Possible but awkward (the CLI writes a zip, and parameters come from the last GUI session) | The most established free digitizer. Good if you want a visual editor; heavy to automate. |
| **pyembroidery** | Python library | Yes | Reads and writes every format, but doesn't digitize: you'd write fill and satin yourself. |
| **Embrilliance, Hatch, PE-DESIGN** | Embrilliance yes; others Windows | No | Commercial, GUI only. |
| Writing our own digitizer | | | Months of work to reach what ZigZag already does. No. |

### Is ZigZag good enough, or should we build our own?

Use ZigZag for the stitches; build the beginner flow around it. ZigZag is
a full editor with a command line, aimed at someone who knows embroidery.
What it doesn't do is what this repo adds:

- Pick size and fabric settings from "what are you making" (`--for`).
- Take out white backgrounds automatically and resize to the exact
  millimetres asked (its CLI has no size option: we set the SVG's size,
  measure the result and correct once; for images we crop and pad, since
  its tracer always makes images 80 mm wide).
- A per-item checklist (stabilizer, needle, placement, thread order).
- Independent checks of any PES against the SE700's limits, with a
  preview, using only Python's standard library.
- The beginner guides, troubleshooting, and Claude skills.

Measured on the Smol Machines logo (website SVG, black on white):

| Version | Result |
|---|---|
| Website SVG as is | 3 thread colors, about 11,000 stitches: the white shapes were sewn in white thread. |
| White shapes removed, all fill | 1 color, about 2,900 stitches, clean. ZigZag warns some 1.3 mm lines would look cleaner as satin. |
| Hand satin, wordmark fill | Clean, about 2,600 stitches at 76 mm. ZigZag suggests satin for the narrow letter strokes. |
| **Hand and wordmark satin** (`designs/smol/smol-logo.svg`) | **Best.** Glossier letters, about 2,300 stitches at 76 mm. Used for the ready-made files. ZigZag warns that parts of some letters are under 1 mm wide; the preview shows them clean. |
| Traced from a PNG render | Works, 1 color, but letter edges are less crisp and size is capped at 80 mm. |

One catch: at the tee's default size (it lands at 76.2 mm), ZigZag 0.1.15
reads one part of the hand as a shape with holes and sews it as fill, not
satin, which looks worse. `SMOL-TEE` is made with `--width 75.5`, which
avoids it. The hoodie and tote sizes don't have the problem.

## PES files

`smol_stitch/pes.py` reads PES v1 (the `#PES` header points to the PEC
section; color indices at PEC+48; stitches at PEC+532). The layout matches
pyembroidery's writer, which ZigZag ported. Our reader was checked against
ZigZag's own numbers (size to 0.1 mm) and on hand-built stitch streams
covering short, long, jump and color-change records. The 64-color PEC
palette is in `smol_stitch/threads.py`.

## The Smol wordmark's font

The logo files name no font: the wordmark is outlines traced from an image.
Laid over the same words typed in Montserrat (Julieta Ulanovsky's own files,
github.com/JulietaUla/Montserrat, SIL Open Font License), every letter
shape matches, at the font's default spacing. On the variable font the best
weight is 650 (between SemiBold 600 and Bold 700): 83.5% overlap for
"machines" and 79.4% for "smol"; the rest is the tracing's lumpy edges.

`designs/smol/smol-line.svg` is set in Montserrat 650, so its edges are the
font's own and sew cleaner than the traced logo. Its outlines were made with
macOS CoreText from the variable font. Sewn as satin at 9 mm tall, the "e"
and "s" end 1.2 mm apart at the baseline, too close for a jump: one short
thread joins them there, to snip if it shows.

## What's left to verify on the real machine

1. First Wi-Fi send to the SE700 (and which "pocket" key name its screen
   uses, to tighten the on-screen steps). Finding and sending work:
   on 2026-11-30 `find` found our SE700 (firmware 1.72, field 100 x 100
   mm) and `send` delivered SMOL-LINE-WHITE.pes; the machine's status then
   listed one file in the Wi-Fi pocket, and its free memory (of 4 MB) had
   dropped by exactly the file's 10,331 bytes. Still to confirm: the
   on-screen key names.
2. A practice sew of `SMOL-TEE.pes` on scrap: check the satin hand and the
   small letters (the "a" and "e" counters are about 1 mm).
3. Whether the SE700 reads exFAT sticks (Brother doesn't say).
