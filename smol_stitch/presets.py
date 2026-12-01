"""What to make: one entry per kind of merch.

Each preset picks the design size, the engine's fabric setting, and the
supplies and placement a beginner needs. Sizes stay inside the SE700's
10 x 10 cm field with room to spare, because hooping is never perfectly
square.
"""

PRESETS = {
    "tshirt": {
        "label": "T-shirt, left chest",
        "width_mm": 76,           # 3 in: the usual left-chest logo
        "max_height_mm": 76,
        "fabric": "knit",
        "stabilizer": "No-show mesh cut-away (fusible, about 1.5 oz). Cut a piece 25 x 25 cm.",
        "topper": None,
        "needle": "75/11 ballpoint (gold band). Brother: ballpoint for knits.",
        "placement": ("Center of the logo about 18 cm (7 in) below where the shoulder seam meets "
                      "the collar, and 9 to 10 cm (3.5 to 4 in) toward the wearer's left of the "
                      "center front. For a small or fitted shirt, 15 cm (6 in) down."),
        "notes": "Never stretch the shirt while hooping: lay it flat, hoop the stabilizer and shirt together.",
    },
    "hoodie": {
        "label": "Hoodie or sweatshirt, left chest",
        "width_mm": 85,
        "max_height_mm": 85,
        "fabric": "knit",
        "stabilizer": "Medium cut-away (2.5 oz). Cut a piece 25 x 25 cm.",
        "topper": "Water-soluble topper on top if the outside is fuzzy (fleece).",
        "needle": "75/11 ballpoint.",
        "placement": ("Center of the logo about 20 cm (8 in) below where the shoulder seam meets "
                      "the hood, 9 to 10 cm (3.5 to 4 in) toward the wearer's left of the center "
                      "front. Unzip a zip hoodie and hoop the left panel only."),
        "notes": "Hoodies are thick: check the hooped fabric is under 2 mm and roll the rest of the garment out of the way of the arm.",
    },
    "tote": {
        "label": "Canvas tote bag, center front",
        "width_mm": 95,
        "max_height_mm": 95,
        "fabric": "standard",
        "stabilizer": "Medium tear-away. Cut a piece 25 x 25 cm.",
        "topper": None,
        "needle": "75/11 embroidery or sharp needle.",
        "placement": ("Centered left to right; top of the logo about 8 cm (3 in) below the top "
                      "hem. Turn the bag inside out first so only one layer goes in the hoop."),
        "notes": "Very thick canvas (over 2 mm) can break the needle. Thin cotton totes are easiest.",
    },
    "patch": {
        "label": "Patch (for caps, bags, jackets)",
        "width_mm": 70,
        "max_height_mm": 70,
        "fabric": "standard",
        "stabilizer": "Heavy tear-away under cotton twill or felt.",
        "topper": None,
        "needle": "75/11 embroidery needle.",
        "placement": ("Hoop a 25 x 25 cm piece of twill or felt with the stabilizer. After "
                      "sewing, cut around the design leaving 3 mm, seal the edge with fray "
                      "stop glue, and attach with iron-on adhesive or a few hand stitches."),
        "notes": "The SE700 has no cap frame, so caps get a patch. This is the easy, good-looking route.",
    },
    "cap": {
        "label": "Cap (made as a patch)",
        "width_mm": 60,
        "max_height_mm": 45,
        "fabric": "standard",
        "stabilizer": "Heavy tear-away under cotton twill or felt.",
        "topper": None,
        "needle": "75/11 embroidery needle.",
        "placement": ("The SE700 can't sew on a finished cap. Sew this as a patch (see the patch "
                      "steps), then attach it to the cap front with iron-on adhesive and a few "
                      "hand stitches at the edge."),
        "notes": "Keep cap patches under 60 x 45 mm so they sit flat on the curved front.",
    },
    "sleeve": {
        "label": "Sleeve or cuff (advanced)",
        "width_mm": 55,
        "max_height_mm": 55,
        "fabric": "knit",
        "stabilizer": "No-show mesh cut-away.",
        "topper": None,
        "needle": "75/11 ballpoint.",
        "placement": ("Centered on the outside of the sleeve, the bottom of the logo 2.5 cm (1 in) "
                      "above the hem. Turn the sleeve inside out over the hoop's outer ring."),
        "notes": "Sleeves are hard to hoop in a 4x4 frame. Do a shirt front first.",
    },
}


def get(name):
    try:
        return PRESETS[name]
    except KeyError:
        raise SystemExit(f"Unknown item {name!r}. Pick one of: {', '.join(PRESETS)}")
