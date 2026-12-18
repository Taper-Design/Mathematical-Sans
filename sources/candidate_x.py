#!/usr/bin/env python3
"""Candidate X: reduce the overshoot of v, w, and Greek nu.
Use a positive vertical affine map fixed at each glyph's highest point.
All x positions and advances, contour topology, and upper accent anchors stay.
Lower mark anchors follow the new bottom (same 35-unit clearance).
"""
import argparse
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.misc.roundTools import otRound
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
OVERSHOOT=15
def patch(src,dst):
    f=TTFont(src,recalcBBoxes=True,recalcTimestamp=False)
    c=f.getBestCmap();g=f['glyf'];m=f['hmtx'].metrics
    y0=g[c[ord('n')]].yMin
    targets={c[ord(ch)] for ch in 'vwν'}
    bottom={n:g[n].yMin for n in targets}
    affected=set(targets)
    for n in g.glyphs:
        a=g[n]
        if a.isComposite() and any(co.glyphName in targets for co in a.components):
            affected.add(n)
            bottom[n]=a.yMin
    assert affected=={c[ord(ch)] for ch in 'vwνŵẁẃẅ'},affected
    target=y0-OVERSHOOT
    for n in sorted(targets):
        a=g[n];lo,hi=a.yMin,a.yMax
        assert not a.isComposite() and a.numberOfContours==1 and all(flag&1 for flag in a.flags)
        assert lo<target<hi
        factor=(hi-target)/(hi-lo)
        a.coordinates=GlyphCoordinates([(x,otRound(hi+(y-hi)*factor)) for x,y in a.coordinates])
        a.recalcBounds(g)
        assert a.yMax==hi and a.yMin==target
        print(src.stem,n,'old/new yMin',lo,target,'height scale',round(factor,6))
    for n in affected-targets: g[n].recalcBounds(g)
    # Maintain the original clearance beneath new base outlines.
    for feat in f['GPOS'].table.FeatureList.FeatureRecord:
        if feat.FeatureTag!='mark':continue
        for idx in feat.Feature.LookupListIndex:
            lu=f['GPOS'].table.LookupList.Lookup[idx];assert lu.LookupType==4
            for s in lu.SubTable:
                for n,rec in zip(s.BaseCoverage.glyphs,s.BaseArray.BaseRecord):
                    if n not in affected:continue
                    assert s.ClassCount==2
                    a=rec.BaseAnchor[1]
                    assert a is not None and a.Format==1 and a.YCoordinate==bottom[n]-35
                    a.YCoordinate+=g[n].yMin-bottom[n]
                    assert a.YCoordinate==g[n].yMin-35
    f.save(dst,reorderTables=False);f.close()
def main():
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    for src in sorted(a.input.glob('*.ttf')):patch(src,a.output/src.name)
if __name__=='__main__':main()
