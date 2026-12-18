#!/usr/bin/env python3
"""Candidate T contour refinements from the S reference binaries."""
from pathlib import Path
import argparse, copy
from array import array
from fontTools.ttLib import TTFont
from fontTools.ttLib.removeOverlaps import skPathFromGlyph
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
import pathops
from candidate_q import to_glyph,rect

def polygon(pts):
    p=pathops.Path();p.moveTo(*pts[0])
    for pt in pts[1:]:p.lineTo(*pt)
    p.close()
    return p

def drop_contour(g,idx):
    a=copy.deepcopy(g); start=0; co=[]; flags=[]; ends=[]
    for k,end in enumerate(g.endPtsOfContours):
        if k!=idx:
            co.extend(g.coordinates[start:end+1]);flags.extend(g.flags[start:end+1]);ends.append(len(co)-1)
        start=end+1
    a.coordinates=GlyphCoordinates(co);a.flags=array('B',flags);a.endPtsOfContours=ends;a.numberOfContours=len(ends)
    return a

def difference(glyph,table,cut):
    p=pathops.Path();glyph.draw(p.getPen(),table)
    return to_glyph(pathops.op(p,cut,pathops.PathOp.DIFFERENCE,clockwise=True))

def cubic_samples(p0,p1,p2,p3,n):
    return [tuple(round((1-t)**3*p0[k]+3*(1-t)**2*t*p1[k]+3*(1-t)*t*t*p2[k]+t**3*p3[k]) for k in (0,1)) for t in (j/n for j in range(1,n))]

def contours_like(g,contours):
    a=copy.deepcopy(g);coords=[];flags=[];ends=[]
    for pts in contours:
        coords.extend(pts);flags.extend([1]*len(pts));ends.append(len(coords)-1)
    a.coordinates=GlyphCoordinates(coords);a.flags=array('B',flags);a.endPtsOfContours=ends;a.numberOfContours=len(ends)
    return a

def reopen_at(g):
    assert g.endPtsOfContours==[185,325,664] and all(x&1 for x in g.flags)
    a=list(map(tuple,g.coordinates))
    # Smooth lower curl, then continue the original inner rim. Shorten the
    # ring at its original sampled vertices; its flat terminal remains
    # approximately the original stroke thickness.
    outer=a[12:177]+cubic_samples(a[176],(1395,250),(1070,248),a[548],28)+a[548:665]+a[326:532]
    return contours_like(g,[outer,a[186:326]])

def reopen_eth(g,w):
    a=list(map(tuple,g.coordinates));assert all(x&1 for x in g.flags)
    if w=='Light':
        assert g.endPtsOfContours==[202,229,358]
        outer=a[:190]+cubic_samples(a[189],(392,1055),(407,1062),a[203],4)+a[203:229]+[(500,1130),(459,1186)]+a[191:203]
        return contours_like(g,[outer,a[230:]])
    # Regular/Medium: reopen would leave a very short and visually
    # unbalanced bar. Retain the original outline and close the small
    # trapped pocket, matching the existing Bold construction.
    return drop_contour(g,1)

def patch(inp,out):
    f=TTFont(inp);g=f['glyf'];c=f.getBestCmap();w=inp.stem.split('-')[-1]
    def change(ch,new):
        name=c[ord(ch)];old=g[name];new.recalcBounds(g)
        print(w,ch,old.numberOfContours,'->',new.numberOfContours,(new.xMin,new.yMin,new.xMax,new.yMax))
        assert new.xMin==old.xMin and f['hmtx'][name][1]==new.xMin
        g[name]=new
    if w=='Bold':
        a=g[c[ord('@')]]
        change('@',reopen_at(a))
        a=g[c[ord('ß')]]
        change('ß',difference(a,g,rect(285,650,385,940)))
        change('ǥ',drop_contour(g[c[ord('ǥ')]],2))
    if w in ('Light','Regular','Medium'):
        a=g[c[ord('ð')]]
        change('ð',reopen_eth(a,w))
    for name in f.getGlyphOrder():
        if g[name].isComposite():g[name].recalcBounds(g)
    f.save(out)

def main():
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    for fn in sorted(a.input.glob('*.ttf')):patch(fn,a.output/fn.name)
if __name__=='__main__':main()
