"""Read a Brother PES file and check it against what the SE700 accepts.

Only reading lives here: the stitches are made by the engine (ZigZag).
Reading lets us check any PES before it goes to the machine, whichever
program made it, and draw a preview without extra installs.

Layout (the same one pyembroidery and ZigZag write):
  "#PES" + version, then a little-endian uint32 at byte 8: where the PEC
  section starts. In the PEC section: "LA:" + label at +0, the number of
  colors minus one at +48, the color indices after it, and the stitch
  block at +512 (20 bytes of header, then the stitches).
"""

import struct
import zlib
from dataclasses import dataclass, field

from . import threads

# What the SE700 takes (its Operation Manual, 888-P10, Specifications):
SE700_FIELD_MM = 100.0          # 10 cm x 10 cm
SE700_MAX_STITCHES = 100_000    # per pattern
SE700_MEMORY_BYTES = 1024 * 1024
SE700_SPEED_SPM = 400           # maximum embroidery speed

STITCH, JUMP, TRIM, COLOR_CHANGE, END = "stitch", "jump", "trim", "color", "end"


@dataclass
class Design:
    name: str
    colors: list                      # PEC palette indices, in sewing order
    stitches: list = field(default_factory=list)  # (x, y, kind) in 0.1 mm
    file_bytes: int = 0

    @property
    def bounds(self):
        pts = [(x, y) for x, y, k in self.stitches if k == STITCH]
        if not pts:
            return (0, 0, 0, 0)
        xs, ys = zip(*pts)
        return (min(xs), min(ys), max(xs), max(ys))

    @property
    def size_mm(self):
        x0, y0, x1, y1 = self.bounds
        return ((x1 - x0) / 10.0, (y1 - y0) / 10.0)

    @property
    def stitch_count(self):
        return sum(1 for s in self.stitches if s[2] == STITCH)

    @property
    def jump_count(self):
        return sum(1 for s in self.stitches if s[2] in (JUMP, TRIM))

    @property
    def color_blocks(self):
        """Stitch count per color block, in order."""
        blocks, n = [], 0
        for _, _, kind in self.stitches:
            if kind == STITCH:
                n += 1
            elif kind == COLOR_CHANGE:
                blocks.append(n)
                n = 0
        blocks.append(n)
        return blocks

    @property
    def max_stitch_mm(self):
        best, prev = 0.0, None
        for x, y, kind in self.stitches:
            if kind == STITCH and prev is not None:
                best = max(best, ((x - prev[0]) ** 2 + (y - prev[1]) ** 2) ** 0.5 / 10)
            prev = (x, y) if kind == STITCH else None
        return best

    def minutes(self):
        """Rough sewing time: stitches at ~70% of top speed, plus a minute
        per thread change for re-threading."""
        sew = self.stitch_count / (SE700_SPEED_SPM * 0.7)
        return sew + max(0, len(self.colors) - 1) * 1.0


def _signed(value, bits):
    if value & (1 << (bits - 1)):
        value -= 1 << bits
    return value


def read(path):
    with open(path, "rb") as f:
        data = f.read()
    return parse(data, name_hint=path)


def parse(data, name_hint=""):
    if data[:4] == b"#PES":
        (pec,) = struct.unpack_from("<I", data, 8)
    elif data[:4] == b"#PEC":
        pec = 8
    else:
        raise ValueError("not a PES file (it doesn't start with #PES)")
    if pec + 532 > len(data) or data[pec:pec + 3] != b"LA:":
        raise ValueError("PES file is damaged: its PEC section isn't where the header says")

    label = data[pec + 3:pec + 19].decode("latin-1").strip()
    n_colors = data[pec + 48] + 1
    colors = list(data[pec + 49:pec + 49 + n_colors])

    stitches = []
    i = pec + 512 + 20
    x = y = 0
    while i < len(data):
        b1 = data[i]
        if b1 == 0xFF:
            stitches.append((x, y, END))
            break
        if b1 == 0xFE and i + 1 < len(data) and data[i + 1] == 0xB0:
            stitches.append((x, y, COLOR_CHANGE))
            i += 3
            continue
        kind = STITCH
        if b1 & 0x80:
            if b1 & 0x20:
                kind = TRIM
            if b1 & 0x10:
                kind = JUMP if kind == STITCH else kind
            dx = _signed(((b1 & 0x0F) << 8) | data[i + 1], 12)
            i += 2
        else:
            dx = _signed(b1, 7)
            i += 1
        b2 = data[i]
        if b2 & 0x80:
            if b2 & 0x20:
                kind = TRIM
            if b2 & 0x10 and kind == STITCH:
                kind = JUMP
            dy = _signed(((b2 & 0x0F) << 8) | data[i + 1], 12)
            i += 2
        else:
            dy = _signed(b2, 7)
            i += 1
        x += dx
        y += dy
        stitches.append((x, y, kind))
    else:
        raise ValueError("PES file is damaged: its stitches don't end")

    return Design(name=label or str(name_hint), colors=colors, stitches=stitches,
                  file_bytes=len(data))


def problems(design, hoop_mm=SE700_FIELD_MM):
    """Blocking problems for the SE700 (the file won't load or won't fit)."""
    out = []
    w, h = design.size_mm
    usable = hoop_mm - 0.5
    if w > usable or h > usable:
        out.append(f"Design is {w:.1f} x {h:.1f} mm; the SE700 hoop sews at most "
                   f"{hoop_mm:.0f} x {hoop_mm:.0f} mm. Make it smaller.")
    if design.stitch_count > SE700_MAX_STITCHES:
        out.append(f"{design.stitch_count:,} stitches; the SE700 takes at most "
                   f"{SE700_MAX_STITCHES:,} per design.")
    if design.file_bytes > SE700_MEMORY_BYTES:
        out.append(f"File is {design.file_bytes:,} bytes; bigger than the machine's memory.")
    if design.stitch_count == 0:
        out.append("The design has no stitches.")
    return out


def warnings(design):
    """Things that sew but a beginner should know about."""
    out = []
    n = len(design.colors)
    if n > 6:
        out.append(f"{n} thread changes. Each one means re-threading by hand; "
                   "fewer colors is easier for a first project.")
    if design.max_stitch_mm > 7.0:
        out.append(f"Longest stitch is {design.max_stitch_mm:.1f} mm. Stitches over "
                   "7 mm can snag; fine for a logo you won't wash often.")
    w, h = design.size_mm
    if w and h and min(w, h) < 15:
        out.append(f"Design is only {w:.0f} x {h:.0f} mm: small text and thin lines "
                   "may close up. Check the preview at 100% zoom.")
    return out


def thread_list(design):
    """[(step, name, stitches)] in sewing order."""
    blocks = design.color_blocks
    rows = []
    for step, idx in enumerate(design.colors, 1):
        name, _ = threads.by_index(idx)
        count = blocks[step - 1] if step - 1 < len(blocks) else 0
        rows.append((step, name, count))
    return rows


# ---------------------------------------------------------------- preview

def _png(width, height, rgb_rows):
    def chunk(tag, payload):
        c = struct.pack(">I", len(payload)) + tag + payload
        return c + struct.pack(">I", zlib.crc32(tag + payload) & 0xFFFFFFFF)

    raw = b"".join(b"\x00" + bytes(row) for row in rgb_rows)
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 9))
            + chunk(b"IEND", b""))


LIGHT_FABRIC = (244, 241, 234)
DARK_FABRIC = (34, 34, 38)


def is_light(design):
    """True if every thread is pale (white, cream...): it's meant for a
    dark garment, and on a light preview it can't be seen."""
    rgbs = [threads.by_index(i)[1] for i in design.colors]
    return bool(rgbs) and all(0.299 * r + 0.587 * g + 0.114 * b > 180 for r, g, b in rgbs)


def render_png(design, path, px_per_mm=8, fabric=None):
    """Draw the stitches (thread colors, jumps left out) to a PNG, on dark
    fabric when the threads are pale.

    Standard library only, so `check` works on any Mac with Python 3.
    """
    if fabric is None:
        fabric = DARK_FABRIC if is_light(design) else LIGHT_FABRIC
    hoop = int(SE700_FIELD_MM * px_per_mm) + 40
    img = [bytearray(fabric * hoop) for _ in range(hoop)]
    x0, y0, x1, y1 = design.bounds
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    scale = px_per_mm / 10.0

    def to_px(x, y):
        return (int(round((x - cx) * scale + hoop / 2)),
                int(round((y - cy) * scale + hoop / 2)))

    def dot(px, py, color):
        for ox in (0, 1):
            for oy in (0, 1):
                qx, qy = px + ox, py + oy
                if 0 <= qx < hoop and 0 <= qy < hoop:
                    img[qy][qx * 3:qx * 3 + 3] = bytes(color)

    # the hoop's 100 x 100 mm sewing field, dashed
    half = SE700_FIELD_MM * px_per_mm / 2
    lo, hi = int(hoop / 2 - half), int(hoop / 2 + half)
    for t in range(lo, hi, 6):
        for a, b in ((t, lo), (t, hi), (lo, t), (hi, t)):
            for k in range(3):
                q = (a + k, b) if b in (lo, hi) and a == t else (a, b + k)
                if 0 <= q[0] < hoop and 0 <= q[1] < hoop:
                    img[q[1]][q[0] * 3:q[0] * 3 + 3] = bytes((150, 150, 150))

    color_i = 0
    color = threads.by_index(design.colors[0])[1] if design.colors else (0, 0, 0)
    prev = None
    for x, y, kind in design.stitches:
        if kind == COLOR_CHANGE:
            color_i += 1
            if color_i < len(design.colors):
                color = threads.by_index(design.colors[color_i])[1]
            prev = None
            continue
        if kind != STITCH:
            prev = None if kind in (JUMP, TRIM) else prev
            continue
        p = to_px(x, y)
        if prev is not None:
            steps = max(abs(p[0] - prev[0]), abs(p[1] - prev[1]), 1)
            for s in range(steps + 1):
                dot(prev[0] + (p[0] - prev[0]) * s // steps,
                    prev[1] + (p[1] - prev[1]) * s // steps, color)
        prev = p

    with open(path, "wb") as f:
        f.write(_png(hoop, hoop, img))
