#!/usr/bin/env python3
"""ExtraLight 2, 5, 7: reinforce fine strokes and horizontal terminals."""
from pathlib import Path
import argparse
from fontTools.ttLib import TTFont
from fontTools.pens.ttGlyphPen import TTGlyphPen
from candidate_y import SUP_TAGS,SUB_TAGS,flatten,stroke,compensate,clean_int,polygon,destroy

def patch(src,light,dst):
    f=TTFont(src,recalcBBoxes=True,recalcTimestamp=False);l=TTFont(light)
    c=f.getBestCmap();lc=l.getBestCmap();g=f['glyf'];h=f['hmtx'];gs=f.getGlyphSet();lgs=l.getGlyphSet()
    for i in (2,5,7):
        n=c[SUP_TAGS[i]];orig=g[n];box=(orig.xMin,orig.yMin,orig.xMax,orig.yMax)
        rs=flatten(gs,n);w0=stroke(rs);target=.88*stroke(flatten(lgs,lc[SUP_TAGS[i]]))
        lo,hi=0.,12.
        for _ in range(23):
            m=(lo+hi)/2
            q=compensate(rs,m,box)
            if stroke(q)<target:lo=m
            else:hi=m
        z=clean_int(compensate(rs,(lo+hi)/2,box))
        # Detect the longest horizontal edge on the inner side of the horizontal bar.
        r=z[0];edge=[]
        for j,(a,b) in enumerate(zip(r,r[1:]+r[:1])):
            if a[1]!=b[1]:continue
            thick=a[1]-box[1] if i==2 else box[3]-a[1]
            if 20<=thick<=45:edge.append((abs(b[0]-a[0]),j,thick))
        assert edge
        length,j,thick=max(edge);assert length>200
        target_h=37;delta=(target_h-thick)*(1 if i==2 else -1)
        for idx in (j,(j+1)%len(r)):
            x,y=r[idx];r[idx]=(x,y+delta)
        p=polygon(z);destroy(p)
        assert len(z)==len(rs)
        pen=TTGlyphPen(g)
        for r in z:
            pen.moveTo(r[0])
            for t in r[1:]:pen.lineTo(t)
            pen.closePath()
        g[n]=pen.glyph();g[n].recalcBounds(g)
        assert (g[n].xMin,g[n].yMin,g[n].xMax,g[n].yMax)==box
        print(f'{i}: estimated stroke {w0:.2f} -> {stroke(z):.2f}; horizontal inner edge thickness {thick} -> {target_h}; same bbox and contour count.')
    f.save(dst,reorderTables=False);f.close();l.close()

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    patch(a.input/'MathematicalSans-ExtraLight.ttf',a.input/'MathematicalSans-Light.ttf',a.output/'MathematicalSans-ExtraLight.ttf')
