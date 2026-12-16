#!/usr/bin/env python3
"""Normalize the five Mathematical Sans faces to release 1.001."""
import argparse
from pathlib import Path
from fontTools.ttLib import TTFont

VERSION = "1.001"
STYLES = {"ExtraLight": 200, "Light": 300, "Regular": 400, "Medium": 500, "Bold": 700}

def normalize(path, style, weight):
    with TTFont(path, recalcTimestamp=False, recalcBBoxes=False) as font:
        assert font["OS/2"].usWeightClass == weight, path
        assert font["name"].getDebugName(6) == "MathematicalSans-" + style, path
        font["head"].fontRevision = float(VERSION)
        names = font["name"]
        values = {3: f"TAPER.DESIGN:MathematicalSans-{style}:{VERSION}", 5: f"Version {VERSION}"}
        for nid, value in values.items():
            records = {(n.platformID, n.platEncID, n.langID) for n in names.names if n.nameID == nid}
            records.update({(3, 1, 0x409), (1, 0, 0)})
            for platform, encoding, lang in sorted(records):
                names.setName(value, nid, platform, encoding, lang)
        font.save(path)
    with TTFont(path) as font:
        assert round(font["head"].fontRevision, 3) == float(VERSION)
        assert all(n.toUnicode() == values[n.nameID] for n in font["name"].names if n.nameID in values)
    print(f"{path.name}: {weight}, v{VERSION}")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--fonts-dir", type=Path, default=Path("fonts"))
    args = parser.parse_args()
    for style, weight in STYLES.items():
        normalize(args.fonts_dir / f"MathematicalSans-{style}.ttf", style, weight)

if __name__ == "__main__":
    main()
