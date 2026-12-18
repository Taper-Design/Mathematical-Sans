#!/usr/bin/env python3
"""Export the Mathematical Sans generated TrueType fonts to editable UFO 3 sources.

Run after the existing HTML/Python build (including the metadata and symbol steps):
  python sources/export_ufo.py --fonts-dir fonts --output-dir sources

This is a repeatable interchange export of the project's actual generated
outlines, not a replacement for the existing HTML and Python design sources.
"""
import argparse
from collections import defaultdict
from pathlib import Path
from types import SimpleNamespace

from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import OVERLAP_COMPOUND, flagOverlapSimple
from fontTools.ufoLib import UFOWriter, UFOFileStructure
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.pens.recordingPen import RecordingPointPen
from fontTools.ufoLib import UFOReader

STYLES = {200: "ExtraLight", 300: "Light", 400: "Regular", 500: "Medium", 700: "Bold"}


def layout(font):
    """Reconstruct the existing simple kern, mark and ccmp features."""
    anchors, kern = defaultdict(list), {}
    lines = ["languagesystem DFLT dflt;", "languagesystem latn dflt;"]
    if 0x0391 in font.getBestCmap():
        lines.append("languagesystem grek dflt;")
    lines.append("")
    gpos = font["GPOS"].table
    for rec in gpos.FeatureList.FeatureRecord:
        for index in rec.Feature.LookupListIndex:
            lookup = gpos.LookupList.Lookup[index]
            if lookup.LookupFlag != 0:
                raise ValueError("Unexpected GPOS lookup flags")
            if rec.FeatureTag == "kern":
                assert lookup.LookupType == 2
                for sub in lookup.SubTable:
                    assert sub.Format == 1 and sub.ValueFormat1 == 4 and sub.ValueFormat2 == 0
                    for left, pairset in zip(sub.Coverage.glyphs, sub.PairSet):
                        for pair in pairset.PairValueRecord:
                            kern[left, pair.SecondGlyph] = pair.Value1.XAdvance
            elif rec.FeatureTag == "mark":
                assert lookup.LookupType == 4
                for sub in lookup.SubTable:
                    assert sub.Format == 1
                    for glyph, mark in zip(sub.MarkCoverage.glyphs, sub.MarkArray.MarkRecord):
                        a = mark.MarkAnchor
                        assert a.Format == 1
                        name = "top" if mark.Class == 0 else "bottom" if mark.Class == 1 else f"mark{mark.Class}"
                        anchors[glyph].append(dict(name="_"+name, x=a.XCoordinate, y=a.YCoordinate))
                        lines.append(f"markClass {glyph} <anchor {a.XCoordinate} {a.YCoordinate}> @MC_{mark.Class};")
                    lines += ["", "feature mark {"]
                    for glyph, base in zip(sub.BaseCoverage.glyphs, sub.BaseArray.BaseRecord):
                        parts = []
                        for i, a in enumerate(base.BaseAnchor):
                            if a is not None:
                                assert a.Format == 1
                                name = "top" if i == 0 else "bottom" if i == 1 else f"mark{i}"
                                anchors[glyph].append(dict(name=name, x=a.XCoordinate, y=a.YCoordinate))
                                parts.append(f"<anchor {a.XCoordinate} {a.YCoordinate}> mark @MC_{i}")
                        if parts:
                            lines.append("  pos base " + glyph + " " + " ".join(parts) + ";")
                    lines += ["} mark;", ""]
            else:
                raise ValueError(f"Unsupported GPOS feature {rec.FeatureTag}")
    lines += ["feature kern {"] + [f"  pos {a} {b} {v};" for (a,b),v in sorted(kern.items())] + ["} kern;", ""]
    gsub = font["GSUB"].table
    for rec in gsub.FeatureList.FeatureRecord:
        assert rec.FeatureTag == "ccmp"
        lines += ["feature ccmp {"]
        for index in rec.Feature.LookupListIndex:
            lookup = gsub.LookupList.Lookup[index]
            assert lookup.LookupType == 6 and lookup.LookupFlag == 0
            for sub in lookup.SubTable:
                assert sub.Format == 3 and sub.BacktrackGlyphCount == 0 and sub.InputGlyphCount == 1 and sub.LookAheadGlyphCount == 1 and sub.SubstCount == 1
                subst = sub.SubstLookupRecord[0]
                assert subst.SequenceIndex == 0
                rep = gsub.LookupList.Lookup[subst.LookupListIndex]
                assert rep.LookupType == 1
                mapping = {k:v for t in rep.SubTable for k,v in t.mapping.items()}
                lookahead = "[" + " ".join(sub.LookAheadCoverage[0].glyphs) + "]"
                for glyph in sub.InputCoverage[0].glyphs:
                    lines.append(f"  sub {glyph}' {lookahead} by {mapping[glyph]};")
        lines += ["} ccmp;", ""]
    return dict(anchors), kern, "\n".join(lines)


def font_info(f):
    o, h, p, name = f["OS/2"], f["hhea"], f["post"], f["name"].getDebugName
    style = STYLES[o.usWeightClass]
    version_major, version_minor = divmod(round(f["head"].fontRevision * 1000), 1000)
    # Basic RIBBI names are separate from the typographic family/subfamily.
    return SimpleNamespace(
        familyName="Mathematical Sans", styleName=style,
        styleMapFamilyName="Mathematical Sans" if style in ("Regular", "Bold") else "Mathematical Sans "+style,
        styleMapStyleName="bold" if style == "Bold" else "regular",
        versionMajor=version_major, versionMinor=version_minor, unitsPerEm=f["head"].unitsPerEm,
        ascender=o.sTypoAscender, descender=o.sTypoDescender, xHeight=o.sxHeight,
        capHeight=o.sCapHeight, italicAngle=p.italicAngle,
        copyright=name(0), openTypeNameManufacturer=name(8), openTypeNameDesigner=name(9),
        openTypeNameManufacturerURL=name(11), openTypeNameDesignerURL=name(12),
        openTypeNameLicense=name(13), openTypeNameLicenseURL=name(14),
        openTypeNamePreferredFamilyName="Mathematical Sans", openTypeNamePreferredSubfamilyName=style,
        openTypeNameUniqueID=name(3), openTypeNameVersion=name(5),
        postscriptFontName=name(6), postscriptFullName=name(4),
        postscriptUnderlinePosition=p.underlinePosition, postscriptUnderlineThickness=p.underlineThickness,
        openTypeHheaAscender=h.ascent, openTypeHheaDescender=h.descent, openTypeHheaLineGap=h.lineGap,
        openTypeHheaCaretSlopeRise=h.caretSlopeRise, openTypeHheaCaretSlopeRun=h.caretSlopeRun,
        openTypeHheaCaretOffset=h.caretOffset, openTypeOS2WeightClass=o.usWeightClass,
        openTypeOS2WidthClass=o.usWidthClass, openTypeOS2VendorID=o.achVendID,
        openTypeOS2Type=[i for i in range(16) if o.fsType & (1 << i)],
        openTypeOS2Selection=[i for i in (1, 2, 3, 4, 7, 8, 9) if o.fsSelection & (1<<i)],
        openTypeOS2TypoAscender=o.sTypoAscender, openTypeOS2TypoDescender=o.sTypoDescender,
        openTypeOS2TypoLineGap=o.sTypoLineGap, openTypeOS2WinAscent=o.usWinAscent,
        openTypeOS2WinDescent=o.usWinDescent, openTypeOS2StrikeoutSize=o.yStrikeoutSize,
        openTypeOS2StrikeoutPosition=o.yStrikeoutPosition,
        openTypeGaspRangeRecords=[dict(rangeMaxPPEM=k, rangeGaspBehavior=[i for i in range(4) if v & (1<<i)]) for k,v in sorted(f["gasp"].gaspRange.items())],
    )


def norm_points(pen):
    # Identifier / optional point-name attributes are not outline geometry.
    return [(method, args, {k:v for k,v in kwargs.items() if k in ("segmentType","smooth") and v is not None and v is not False}) for method,args,kwargs in pen.value]


def export_one(path, dest):
    with TTFont(path) as f:
        glyphset = f.getGlyphSet()
        glyph_order = f.getGlyphOrder()
        cmap = defaultdict(list)
        for cp, glyph in f.getBestCmap().items():
            cmap[glyph].append(cp)
        anchors, kern, fea = layout(f)
        if "STAT" in f:
            w = f["OS/2"].usWeightClass
            flag = "flag ElidableAxisValueName;" if w == 400 else ""
            fea += f'''
table STAT {{
  ElidedFallbackName {{ name "Regular"; }};
  DesignAxis wght 0 {{ name "Weight"; }};
  DesignAxis ital 1 {{ name "Italic"; }};
  AxisValue {{ location wght {w}; name "{STYLES[w]}"; {flag} }};
  AxisValue {{ location ital 0 1; name "Roman"; flag ElidableAxisValueName; }};
}} STAT;
''' 
        # Validate the feature syntax and references using the OpenType feature compiler.
        check = TTFont()
        check.setGlyphOrder(glyph_order)
        addOpenTypeFeaturesFromString(check, fea)
        if check["GPOS"].table.FeatureList.FeatureCount != 2 or check["GSUB"].table.FeatureList.FeatureCount != 1:
            raise ValueError("OpenType feature export incomplete")
        dest.parent.mkdir(parents=True, exist_ok=True)
        with UFOWriter(dest, formatVersion=3, structure=UFOFileStructure.ZIP) as writer:
            writer.writeInfo(font_info(f))
            writer.writeGroups({})
            writer.writeKerning(kern)
            writer.writeFeatures(fea)
            categories = {1:"base",2:"ligature",3:"mark",4:"component"}
            lib = {
                "public.glyphOrder": glyph_order,
                "public.openTypeCategories": {g:categories[c] for g,c in f["GDEF"].table.GlyphClassDef.classDefs.items()},
            }
            if "prep" in f:
                lib["public.truetype.instructions"] = {
                    "formatVersion": "1",
                    "controlValueProgram": "\n".join(f["prep"].program.getAssembly()),
                    "maxStackElements": f["maxp"].maxStackElements,
                    "maxZones": f["maxp"].maxZones,
                }
            if "meta" in f:
                lib["public.openTypeMeta"] = {k:v.split(",") for k,v in f["meta"].data.items()}
            writer.writeLib(lib)
            gs = writer.getGlyphSet()
            for stale in set(gs.keys()) - set(glyph_order):
                gs.deleteGlyph(stale)
            for g in glyph_order:
                ttg = f["glyf"][g]
                flag = (bool(ttg.components[0].flags & OVERLAP_COMPOUND) if ttg.isComposite()
                        else bool(ttg.flags[0] & flagOverlapSimple) if ttg.numberOfContours > 0 else False)
                obj = SimpleNamespace(width=f["hmtx"].metrics[g][0], unicodes=sorted(cmap[g]), anchors=anchors.get(g, []),
                                      lib={"public.truetype.overlap": True} if flag else {})
                gs.writeGlyph(g, obj, glyphset[g].drawPoints)
            gs.writeContents()
            writer.writeLayerContents()
        with UFOReader(dest, validate=True) as reader:
            gs = reader.getGlyphSet()
            assert set(gs.keys()) == set(glyph_order)
            assert reader.readLib() == lib
            assert reader.readKerning() == kern
            assert reader.readFeatures() == fea
            actual_cmap = {}
            for g in glyph_order:
                original_pen, export_pen = RecordingPointPen(), RecordingPointPen()
                glyphset[g].drawPoints(original_pen)
                obj = SimpleNamespace()
                gs.readGlyph(g, obj, export_pen)
                assert norm_points(original_pen) == norm_points(export_pen), (path, g, "outline")
                assert getattr(obj,"width",0) == f["hmtx"].metrics[g][0], (path,g,"width")
                for cp in getattr(obj,"unicodes",[]):
                    actual_cmap[cp] = g
            assert actual_cmap == dict(f.getBestCmap())
            print(f"{dest.name}: {len(glyph_order)} glyphs; {len(actual_cmap)} encoded characters; {len(kern)} kerning pairs; exact outline/width/cmap round-trip OK; features compile")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--fonts-dir", type=Path, default=Path("fonts"))
    parser.add_argument("--output-dir", type=Path, default=Path("sources"))
    args = parser.parse_args()
    for style in STYLES.values():
        name = "MathematicalSans-" + style
        export_one(args.fonts_dir / (name + ".ttf"), args.output_dir / (name + ".ufoz"))


if __name__ == "__main__":
    main()
