#!/usr/bin/env python3
"""Candidate S: Greek delta, epsilon, lambda, rho and final sigma refinement.
Reads R binaries; only five direct glyphs and the derived tonos epsilon change.
"""
import argparse,math
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.ttLib.removeOverlaps import skPathFromGlyph
from fontTools.misc.roundTools import otRound as rnd
from fontTools.pens.recordingPen import RecordingPen
import pathops
from candidate_q import rect,xform,union,clip,to_glyph
from candidate_r import stroke,ellipse,arc_cmd,merge

TARGETS={'uni03B4','uni03B5','uni03BB','uni03C1','uni03C2'}
def patch(inp,out):
    f=TTFont(inp);g=f['glyf'];c=f.getBestCmap()
    t=g['I'].xMax-g['I'].xMin;bl=g['I'].yMin
    h=g['I'].yMax-bl;x=g['n'].yMax-bl
    o=g['o'].xMax-g['o'].xMin;n=g['n'].xMax-g['n'].xMin
    desc=bl-g['p'].yMin;r=t/2
    def S(*cmd):return stroke(cmd,t)
    def install(ch,p,align=True):
        name=c[ord(ch)];old=g[name];a=to_glyph(p)
        dx=old.xMin-a.xMin
        if align:a=to_glyph(xform(p,tx=dx,ty=bl))
        assert a.xMin==old.xMin
        print(inp.stem,ch,'contours',a.numberOfContours,'bounds',(a.xMin,a.yMin,a.xMax,a.yMax),'old',(old.xMin,old.yMin,old.xMax,old.yMax))
        g[name]=a
        # Preserve the full original horizontal metrics.
        assert f['hmtx'][name][1]==a.xMin
    # delta: full original bowl. The inner ellipse is subtracted last,
    # so the tail cannot penetrate the counter under any weight.
    w=o*.94;bh=x*.86;cy=(bh+8-10)/2;cx=w/2
    rx=(w-t)/2;ry=(bh+18-t)/2
    a=math.radians(59)
    p3=(cx+rx*math.cos(a),cy+ry*math.sin(a))
    tangent=(rx*math.sin(a),-ry*math.cos(a))
    mag=math.hypot(*tangent);u=(tangent[0]/mag,tangent[1]/mag)
    k=min(w*.23,h*.17)
    outer=ellipse(0,-10,w,bh+8);inner=ellipse(t,-10+t,w-t,bh+8-t)
    tail=S(('M',w*.82,h*.92),
           ('C',w*.52,h*1.02,w*.27,h*.96,w*.27,h*.80),
           ('C',w*.27,h*.65,p3[0]-u[0]*k,p3[1]-u[1]*k,*p3),
           *arc_cmd(cx,cy,rx,ry,a,a-math.radians(20)))
    result=pathops.op(union(outer,tail),inner,pathops.PathOp.DIFFERENCE,clockwise=True)
    install('δ',result)
    # epsilon: explicit concentric elliptical outer and inner arcs, rather
    # than a stroked path whose offset can fold over in heavy weights.
    # Both lobes extend into the SAME horizontal arm at exact tangents.
    old=g[c[ord('ε')]];w=old.xMax-old.xMin
    ym=x*.51;angle=math.radians(34)
    cx=w/(1+math.cos(angle));rx=cx
    bar=w*.72
    def arcpath(y0,y1,start,end,upper):
        cy=(y0+y1)/2;ry=(y1-y0)/2
        irx=rx-t;iry=ry-t
        assert irx>0 and iry>0
        def pt(a,inner=False):
            return (cx+(irx if inner else rx)*math.cos(a),cy+(iry if inner else ry)*math.sin(a))
        q=pathops.Path();q.moveTo(*pt(start))
        for cmd,*v in arc_cmd(cx,cy,rx,ry,start,end):q.cubicTo(*v)
        if upper:
            q.lineTo(bar,ym-r);q.lineTo(bar,ym+r);q.lineTo(*pt(end,True))
            for cmd,*v in arc_cmd(cx,cy,irx,iry,end,start):q.cubicTo(*v)
        else:
            q.lineTo(*pt(end,True))
            for cmd,*v in arc_cmd(cx,cy,irx,iry,end,start):q.cubicTo(*v)
            q.lineTo(bar,ym-r);q.lineTo(bar,ym+r)
        q.close();return q
    upper=arcpath(ym-r,x,angle,3*math.pi/2,True)
    lower=arcpath(0,ym+r,math.pi/2,2*math.pi-angle,False)
    install('ε',union(upper,lower))
    # lambda: tangent and zero curvature at the curve-to-line join in
    # the cubic source. The first two control points and endpoint on
    # the continuation line yield zero normal second derivative.
    w=o*.97;yj=x*.67
    a0=(w*.12,h-r);a3=(w*.38,h*.81);b=(w-r,r)
    dx=b[0]-a3[0];dy=b[1]-a3[1]
    a1=(a3[0]+(a0[1]-a3[1])*dx/dy,a0[1])
    a2=(a1[0]+.63*(a3[0]-a1[0]),a1[1]+.63*(a3[1]-a1[1]))
    assert a0[0]<a1[0]<a2[0]<a3[0]
    mid=a3[0]+(yj-a3[1])*dx/dy
    p=S(('M',*a0),('C',*a1,*a2,*a3),('L',*b))
    q=S(('M',r,r),('L',mid,yj))
    install('λ',union(p,q))
    # rho: use a geometric bowl matching the actual Latin o dimensions,
    # extended smoothly from its left tangent point into the descender.
    old=g[c[ord('ρ')]];w=old.xMax-old.xMin;yb=old.yMin-bl
    top=old.yMax-bl;bot=g['o'].yMin-bl;cy=(top+bot)/2
    out0=ellipse(0,bot,w,top);in0=ellipse(t,bot+t,w-t,top-t)
    rr=pathops.op(union(out0,rect(0,yb,t,cy)),in0,pathops.PathOp.DIFFERENCE,clockwise=True)
    install('ρ',rr)
    # final sigma: retain the original graceful hook and match the tail
    # splice tangent exactly (the two adjacent handles are collinear).
    w=o*.85
    p3=(w*.77,-desc*.52);c2=(w*.90,-desc*.20)
    c3=(p3[0]+.52*(p3[0]-c2[0]),p3[1]+.52*(p3[1]-c2[1]))
    p=S(('M',w-r,x*.82),
        ('C',w*.80,x*.93,w*.62,x-r,w*.47,x-r),
        ('C',w*.16,x-r,r,x*.77,r,x*.48),
        ('C',r,x*.20,w*.22,r,w*.58,r),
        ('C',w*.82,r,*c2,*p3),
        ('C',*c3,w*.60,-desc*.86,w*.47,-desc*.93))
    install('ς',p)
    # Recalculate derived epsilon tonos component bounds. Leave its
    # original layout anchors and accent placement unchanged.
    for name in f.getGlyphOrder():
        if g[name].isComposite() and any(co.glyphName in TARGETS for co in g[name].components):
            g[name].recalcBounds(g)
    f.save(out)
def main():
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    for fn in sorted(a.input.glob('*.ttf')):patch(fn,a.output/fn.name)
if __name__=='__main__':main()
