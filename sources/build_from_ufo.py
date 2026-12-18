#!/usr/bin/env python3
"""Build candidate TTFs from the editable UFOZ sources with fontmake.

Install fontmake, then run from the repository root:
    python sources/build_from_ufo.py
The output directory is separate from the original tested fonts.
"""
import argparse
import shutil
import subprocess
from pathlib import Path

from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import OVERLAP_COMPOUND, flagOverlapSimple

STYLES = ("ExtraLight","Light","Regular","Medium","Bold")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--sources-dir", type=Path, default=Path("sources"))
    p.add_argument("--reference-dir", type=Path, default=Path("fonts"))
    p.add_argument("--output-dir", type=Path, default=Path("ufo-build"))
    args = p.parse_args()
    fontmake = shutil.which("fontmake")
    if not fontmake:
        raise SystemExit("Install fontmake before running this script.")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for style in STYLES:
        stem = f"MathematicalSans-{style}"
        source = args.sources_dir / (stem+".ufoz")
        out = args.output_dir / (stem+".ttf")
        ref = args.reference_dir / (stem+".ttf")
        subprocess.run([fontmake, "-u",str(source),"-o","ttf","--keep-overlaps","--keep-direction","--no-production-names","--output-path",str(out)],check=True)
        with TTFont(ref) as a, TTFont(out) as b:
            if "prep" in a:
                assert "prep" in b and a["prep"].program.getBytecode() == b["prep"].program.getBytecode(), (stem, "prep")
                assert b["maxp"].maxStackElements >= a["maxp"].maxStackElements
            if "meta" in a:
                assert "meta" in b and b["meta"].data == a["meta"].data, (stem, "meta")
            if "STAT" in a:
                assert "STAT" in b, (stem, "STAT missing")
                def axes(f):
                    t=f["STAT"].table
                    return ([(x.AxisTag,x.AxisOrdering) for x in t.DesignAxisRecord.Axis],
                            [(v.Format,v.AxisIndex,v.Flags,v.Value,getattr(v,"LinkedValue",None))
                             for v in t.AxisValueArray.AxisValue])
                assert axes(a)==axes(b), (stem,"STAT values")
            def overlap(g):
                return (bool(g.components[0].flags & OVERLAP_COMPOUND) if g.isComposite()
                        else bool(g.flags[0] & flagOverlapSimple) if g.numberOfContours > 0 else False)
            assert all(overlap(a["glyf"][g])==overlap(b["glyf"][g]) for g in a.getGlyphOrder()), (stem,"overlap flags")
            ac, bc = a.getBestCmap(), b.getBestCmap()
            if set(ac) != set(bc):
                raise ValueError(f"{stem}: Unicode coverage changed")
            if any(a["hmtx"].metrics[ac[c]][0] != b["hmtx"].metrics[bc[c]][0] for c in ac):
                raise ValueError(f"{stem}: encoded glyph advances changed")
            if a["OS/2"].usWeightClass != b["OS/2"].usWeightClass:
                raise ValueError(f"{stem}: weight class changed")
            for table, tags in (("GPOS", {"kern","mark"}), ("GSUB",{"ccmp"})):
                if table not in b or not tags <= {r.FeatureTag for r in b[table].table.FeatureList.FeatureRecord}:
                    raise ValueError(f"{stem}: expected {table} features missing")
            print(f"{stem}: candidate build, {len(bc)} encoded characters, widths and expected features OK")
    print("Run Fontspector and inspect specimens before replacing any reference TTF.")


if __name__ == "__main__":
    main()
