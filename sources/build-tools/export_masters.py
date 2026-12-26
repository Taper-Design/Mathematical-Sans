#!/usr/bin/env python3
"""Recover editable quadratic UFO masters at every RC1 weight support peak."""
import argparse, json
from collections import defaultdict
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.designspaceLib import DesignSpaceDocument, AxisDescriptor, SourceDescriptor, InstanceDescriptor
from fontTools.pens.recordingPen import RecordingPointPen
from ufoLib2 import Font

STYLES = {200:'ExtraLight',250:'ExtraLight250',300:'Light',350:'Light350',400:'Regular',450:'Regular450',500:'Medium',550:'Medium550',600:'SemiBold',650:'SemiBold650',700:'Bold'}
NAMED = (200,300,400,500,600,700)
def points(glyph, glyf):
    p=RecordingPointPen()
    glyph.drawPoints(p,glyf)
    return p.value
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('font',type=Path)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    out=args.output;out.mkdir(parents=True,exist_ok=True)
    original=TTFont(args.font,recalcTimestamp=False)
    order=original.getGlyphOrder()
    unicodes=defaultdict(list)
    for cp,n in original.getBestCmap().items():unicodes[n].append(cp)
    doc=DesignSpaceDocument()
    axis=AxisDescriptor();axis.name='Weight';axis.tag='wght';axis.minimum=200;axis.default=400;axis.maximum=700
    doc.addAxis(axis)
    report=[]
    for w,style in STYLES.items():
        inst=instantiateVariableFont(original,{'wght':w},inplace=False,optimize=False)
        glyf=inst['glyf']; os2=inst['OS/2']; hhea=inst['hhea']
        font=Font(); info=font.info
        info.familyName='Mathematical Sans';info.styleName=style
        info.unitsPerEm=inst['head'].unitsPerEm;info.versionMajor=1;info.versionMinor=12
        info.ascender=os2.sTypoAscender;info.descender=os2.sTypoDescender
        info.xHeight=os2.sxHeight;info.capHeight=os2.sCapHeight
        info.openTypeOS2WeightClass=w;info.openTypeOS2WidthClass=os2.usWidthClass
        info.openTypeOS2TypoAscender=os2.sTypoAscender;info.openTypeOS2TypoDescender=os2.sTypoDescender;info.openTypeOS2TypoLineGap=os2.sTypoLineGap
        info.openTypeOS2WinAscent=os2.usWinAscent;info.openTypeOS2WinDescent=os2.usWinDescent
        info.openTypeOS2VendorID=os2.achVendID;info.openTypeOS2Type=[]
        info.openTypeHheaAscender=hhea.ascent;info.openTypeHheaDescender=hhea.descent;info.openTypeHheaLineGap=hhea.lineGap
        info.openTypeNameDesigner=original['name'].getDebugName(9)
        info.openTypeNameManufacturer=original['name'].getDebugName(8)
        info.openTypeNameLicense=original['name'].getDebugName(13)
        info.openTypeNameLicenseURL=original['name'].getDebugName(14)
        info.copyright=original['name'].getDebugName(0)
        info.styleMapFamilyName='Mathematical Sans' if w in (400,700) else 'Mathematical Sans '+style
        info.styleMapStyleName='bold' if w==700 else 'regular'
        info.openTypeOS2Selection=[7] if os2.fsSelection&128 else []
        info.postscriptUnderlinePosition=inst['post'].underlinePosition
        info.postscriptUnderlineThickness=inst['post'].underlineThickness
        font.glyphOrder=order
        for n in order:
            g=font.newGlyph(n);g.width=inst['hmtx'][n][0];g.unicodes=unicodes[n]
            glyf[n].drawPoints(g.getPointPen(),glyf)
        path=out/f'MathematicalSans-{w}.ufo'
        font.save(path,overwrite=True)
        # Reload UFOs, verify every individual point and component transform / advance / encoding.
        recovered=Font.open(path,lazy=False)
        assert recovered.glyphOrder==order
        for n in order:
            g=recovered[n];p=RecordingPointPen();g.drawPoints(p)
            assert p.value==points(glyf[n],glyf),(w,n,p.value[:3],points(glyf[n],glyf)[:3])
            assert g.width==inst['hmtx'][n][0] and g.unicodes==unicodes[n],(w,n)
        s=SourceDescriptor();s.name=f'w{w}';s.filename=path.name;s.familyName=info.familyName;s.styleName=style;s.location={'Weight':w}
        if w==400:s.copyInfo=s.copyLib=s.copyFeatures=True
        doc.addSource(s)
        report.append({'weight':w,'glyphs':len(order),'codepoints':len(original.getBestCmap()),'exact_point_component_width_unicode_matches':len(order)})
        print(w,'verified',len(order),flush=True)
    for w in NAMED:
        i=InstanceDescriptor();i.name=STYLES[w];i.familyName='Mathematical Sans';i.styleName=STYLES[w];i.location={'Weight':w};doc.addInstance(i)
    doc.write(out/'MathematicalSans.designspace')
    (out.parent/'qa').mkdir(exist_ok=True)
    (out.parent/'qa'/'master-export.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
