"""Get artwork ready for the stitch engine.

Two jobs, both things beginners get wrong:

1. Take out the background. Logos are drawn black on white; in thread,
   the white parts are the shirt itself. Sewing them wastes thread and
   makes a stiff patch. So near-white shapes (SVG) and pixels (PNG) go.
2. Set the real size, in millimetres, so the design fits the hoop and
   the garment.
"""

import os
import re
import shutil
import xml.etree.ElementTree as ET

from . import threads

SVG_NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG_NS)
ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")
ET.register_namespace("inkscape", "http://www.inkscape.org/namespaces/inkscape")
ET.register_namespace("sodipodi", "http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd")

SHAPES = {"path", "rect", "circle", "ellipse", "polygon", "polyline", "line", "text"}
NAMED = {"white": "#ffffff", "black": "#000000", "red": "#ff0000", "blue": "#0000ff",
         "green": "#008000", "yellow": "#ffff00", "gray": "#808080", "grey": "#808080"}


def _local(tag):
    return tag.rsplit("}", 1)[-1]


def _color(value):
    if not value:
        return None
    value = value.strip().lower()
    value = NAMED.get(value, value)
    if re.fullmatch(r"#[0-9a-f]{3}|#[0-9a-f]{6}", value):
        return threads.hex_to_rgb(value)
    m = re.fullmatch(r"rgb\((\d+),\s*(\d+),\s*(\d+)\)", value)
    return tuple(int(v) for v in m.groups()) if m else None


def _near_white(rgb, threshold=235):
    return rgb is not None and min(rgb) >= threshold


def _class_fills(root):
    """CSS fill per class from <style> blocks (Illustrator exports use them)."""
    fills = {}
    for el in root.iter():
        if _local(el.tag) == "style" and el.text:
            for sel, body in re.findall(r"([^{}]+)\{([^}]*)\}", el.text):
                m = re.search(r"fill\s*:\s*([^;]+)", body)
                if not m:
                    continue
                for cls in re.findall(r"\.([A-Za-z0-9_-]+)", sel):
                    fills[cls] = m.group(1).strip()
    return fills


def _fill_of(el, class_fills, inherited):
    style = el.get("style", "")
    m = re.search(r"fill\s*:\s*([^;]+)", style)
    if m:
        return m.group(1).strip()
    if el.get("fill"):
        return el.get("fill")
    for cls in (el.get("class") or "").split():
        if cls in class_fills:
            return class_fills[cls]
    return inherited


def _parse_length_mm(value):
    if not value:
        return None
    m = re.fullmatch(r"\s*([\d.]+)\s*(mm|cm|in|px|pt)?\s*", value)
    if not m:
        return None
    n, unit = float(m.group(1)), m.group(2) or "px"
    return n * {"mm": 1, "cm": 10, "in": 25.4, "px": 25.4 / 96, "pt": 25.4 / 72}[unit]


def svg_aspect(path):
    root = ET.parse(path).getroot()
    vb = root.get("viewBox")
    if vb:
        _, _, w, h = (float(v) for v in re.split(r"[ ,]+", vb.strip()))
        return w, h
    w, h = _parse_length_mm(root.get("width")), _parse_length_mm(root.get("height"))
    if w and h:
        return w, h
    raise ValueError("the SVG has no viewBox or size")


def prep_svg(src, dst, width_mm, keep_white=False, thread=None, satin=False):
    """Write a copy of `src` sized `width_mm` wide, without background shapes.

    Returns (removed_count, kept_count).
    """
    tree = ET.parse(src)
    root = tree.getroot()
    class_fills = _class_fills(root)
    vb_w, vb_h = svg_aspect(src)
    if not root.get("viewBox"):
        root.set("viewBox", f"0 0 {vb_w} {vb_h}")

    removed = kept = 0

    def walk(parent, inherited):
        nonlocal removed, kept
        for el in list(parent):
            fill = _fill_of(el, class_fills, inherited)
            name = _local(el.tag)
            if name in SHAPES:
                rgb = _color(fill) if fill not in (None, "none") else (0, 0, 0) if fill is None else None
                stroke = el.get("stroke") or re.search(r"stroke\s*:\s*([^;]+)", el.get("style", "") or "")
                if not keep_white and _near_white(rgb) and not stroke:
                    parent.remove(el)
                    removed += 1
                    continue
                kept += 1
                if thread:
                    el.set("style", re.sub(r"fill\s*:[^;]+;?", "", el.get("style", "")))
                    el.set("fill", thread)
                    if el.get("class"):
                        del el.attrib["class"]
            walk(el, fill)

    walk(root, None)
    if thread:  # styles would win over the new fill
        for el in list(root.iter()):
            for child in list(el):
                if _local(child.tag) == "style":
                    el.remove(child)
    if satin:
        # ZigZag reads stitch types from layer and group names.
        group = ET.Element(f"{{{SVG_NS}}}g", {"id": "design satin"})
        for child in list(root):
            if _local(child.tag) not in ("defs", "style", "metadata", "title", "desc"):
                root.remove(child)
                group.append(child)
        root.append(group)
    height_mm = width_mm * vb_h / vb_w
    root.set("width", f"{width_mm:.2f}mm")
    root.set("height", f"{height_mm:.2f}mm")
    tree.write(dst, xml_declaration=True, encoding="utf-8")
    return removed, kept


# ---------------------------------------------------------------- PNG / JPG

RASTER = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".tif", ".tiff"}

# ZigZag traces an image to this width, whatever its pixel size.
TRACE_WIDTH_MM = 80.0


def have_pillow():
    try:
        import PIL  # noqa: F401
        return True
    except ImportError:
        return False


def prep_raster(src, dst, width_mm, keep_white=False):
    """Crop to the artwork, then pad so the tracer makes it `width_mm` wide.

    The tracer always makes the whole image 80 mm wide, so the art's share
    of the image width sets its size. Returns the width it will come out.
    """
    width_mm = min(width_mm, TRACE_WIDTH_MM)
    if not have_pillow():
        shutil.copyfile(src, dst)
        return None
    from PIL import Image

    im = Image.open(src).convert("RGBA")
    bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
    flat = Image.alpha_composite(bg, im).convert("RGB")
    # what isn't near-white is artwork
    mask = flat.convert("L").point(lambda v: 255 if v < 235 else 0)
    box = mask.getbbox()
    if box:
        flat = flat.crop(box)
    w, h = flat.size
    margin = max(4, int(0.02 * w))
    total_w = max(int(round(w * TRACE_WIDTH_MM / width_mm)), w + 2 * margin)
    canvas = Image.new("RGB", (total_w, h + 2 * margin), (255, 255, 255))
    canvas.paste(flat, ((total_w - w) // 2, margin))
    canvas.save(dst)
    return TRACE_WIDTH_MM * w / total_w


def is_raster(path):
    return os.path.splitext(path)[1].lower() in RASTER

