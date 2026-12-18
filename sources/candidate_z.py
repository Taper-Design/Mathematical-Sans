#!/usr/bin/env python3
"""Candidate Z: optical stroke reinforcement of ExtraLight's small numerals only."""
from pathlib import Path
import argparse
from fontTools.ttLib import TTFont
from fontTools.pens.ttGlyphPen import TTGlyphPen
from candidate_y import SUP_TAGS, SUB_TAGS, flatten, stroke, compensate, clean_int, polygon, destroy

def patch(src,light,dst):
    f=TTFont(src,recalcBBoxes=True,recalcTimestamp=False)
    l=TTFont(light)
    c=f.getBestCmap();lc=l.getBestCmap()
    g=f['glyf'];h=f['hmtx'];gs=f.getGlyphSet();lgs=l.getGlyphSet()
    for i,cp in enumerate(SUP_TAGS):
        n=c[cp];orig=g[n];mb=h[n];box=(orig.xMin,orig.yMin,orig.xMax,orig.yMax)
        rs=flatten(gs,n);w0=stroke(rs);target=.75*stroke(flatten(lgs,lc[cp]))
        lo,hi=0.,25.
        join=1 if i==8 else 2
        def shape(delta):return compensate(rs,delta,box,join)
        assert w0<target and shape(hi) is not None and stroke(shape(hi))>target,(i,w0,target)
        for _ in range(24):
            mid=(lo+hi)/2
            if stroke(shape(mid))<target:lo=mid
            else:hi=mid
        z=clean_int(shape((lo+hi)/2));p=polygon(z);destroy(p)
        assert len(z)==len(rs)
        pen=TTGlyphPen(g)
        for r in z:
            pen.moveTo(r[0])
            for t in r[1:]:pen.lineTo(t)
            pen.closePath()
        g[n]=pen.glyph();g[n].recalcBounds(g)
        assert (g[n].xMin,g[n].yMin,g[n].xMax,g[n].yMax)==box
        assert h[n]==mb
        print(f'{i}: {w0:.2f} -> {stroke(z):.2f} units, target {target:.2f}, offset {(lo+hi)/2:.2f}, same bbox/advance, {len(z)} contours')
    f.save(dst,reorderTables=False);f.close();l.close()

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--input',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    patch(a.input/'MathematicalSans-ExtraLight.ttf',a.input/'MathematicalSans-Light.ttf',a.output/'MathematicalSans-ExtraLight.ttf')
