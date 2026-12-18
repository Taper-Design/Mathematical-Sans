#!/usr/bin/env python3
"""Add Unicode superscript/subscript digits. Preserve encoded ²/³.
Requires FontTools and GEOS C (libgeos_c). Small outlines are derived from
the author's ordinary digits, fitted to the existing superscript scale, and
optically compensated using a calibrated signed polygon offset.
"""
from pathlib import Path
import argparse, ctypes as C, ctypes.util, math, json
from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.perimeterPen import PerimeterPen
from fontTools.misc.roundTools import otRound
SUB_SHIFT=1050
SUP_TAGS=[0x2070,0x00B9,0x00B2,0x00B3,*range(0x2074,0x207A)]
SUB_TAGS=list(range(0x2080,0x208A))
# U+00B9 is the encoded superscript one, not U+2071 (superscript i).
GEOS=C.CDLL(ctypes.util.find_library('geos_c'))
P=C.c_void_p; I=C.c_int; U=C.c_uint; D=C.c_double
def sig(name,args,res):
    fn=getattr(GEOS,name);fn.argtypes=args;fn.restype=res;return fn
init=sig('initGEOS',[P,P],None);init(None,None)
reader=sig('GEOSWKTReader_create',[],P)()
read=sig('GEOSWKTReader_read',[P,C.c_char_p],P)
destroy=sig('GEOSGeom_destroy',[P],None)
valid=sig('GEOSisValid',[P],C.c_char)
typ=sig('GEOSGeomTypeId',[P],I)
buffer=sig('GEOSBufferWithStyle',[P,D,I,I,I,D],P)
ext=sig('GEOSGetExteriorRing',[P],P)
inter=sig('GEOSGetInteriorRingN',[P,I],P)
holes=sig('GEOSGetNumInteriorRings',[P],I)
seq=sig('GEOSGeom_getCoordSeq',[P],P)
size=sig('GEOSCoordSeq_getSize',[P,C.POINTER(U)],I)
getx=sig('GEOSCoordSeq_getX',[P,U,C.POINTER(D)],I)
gety=sig('GEOSCoordSeq_getY',[P,U,C.POINTER(D)],I)

def area(r):return sum(x*yy-xx*y for (x,y),(xx,yy) in zip(r,r[1:]+r[:1]))/2
def perim(r):return sum(math.hypot(x-xx,y-yy) for (x,y),(xx,yy) in zip(r,r[1:]+r[:1]))
def stroke(rs):return 2*abs(sum(area(r) for r in rs))/sum(perim(r) for r in rs)
def normalize_orient(rs):
    out=[]
    for i,r in enumerate(rs):
        assert len(r)>=3 and area(r)!=0
        if (area(r)>0)==(i==0):r=list(reversed(r))
        out.append(r)
    return out
def polygon(rs):
    text='POLYGON ('+','.join('('+','.join(f'{x:.8f} {y:.8f}' for x,y in r+[r[0]])+')' for r in rs)+')'
    p=read(reader,text.encode());assert p and valid(p)==b'\x01', 'Invalid input polygon'
    return p
def ring(r):
    s=seq(r);n=U();assert size(s,C.byref(n))
    xy=[]
    for i in range(n.value-1):
        x=D();y=D();assert getx(s,i,C.byref(x)) and gety(s,i,C.byref(y))
        xy.append((x.value,y.value))
    return xy
def offset(rs,delta,join=2):
    p=polygon(rs)
    try:
        q=buffer(p,delta,8,1,join,3.0)
        if not q:return None
        try:
            if typ(q)!=3 or not ext(q) or valid(q)!=b'\x01' or holes(q)!=len(rs)-1:return None
            try:return normalize_orient([ring(ext(q))]+[ring(inter(q,i)) for i in range(holes(q))])
            except AssertionError:return None
        finally:destroy(q)
    finally:destroy(p)

def midpoint(p,q):return ((p[0]+q[0])/2,(p[1]+q[1])/2)
def dist(p,a,b):
    dx=b[0]-a[0];dy=b[1]-a[1]
    return abs(dx*(p[1]-a[1])-dy*(p[0]-a[0]))/math.hypot(dx,dy) if dx or dy else math.hypot(p[0]-a[0],p[1]-a[1])
class Flat(BasePen):
    def __init__(self,gs):super().__init__(gs);self.rings=[];self.r=None
    def _moveTo(self,p):self.r=[p]
    def _lineTo(self,p):
        if self.r[-1]!=p:self.r.append(p)
    def _qCurveToOne(self,b,c):
        def rec(a,b,c,depth=0):
            if depth>=14 or dist(b,a,c)<.3:self._lineTo(c);return
            ab=midpoint(a,b);bc=midpoint(b,c);m=midpoint(ab,bc);rec(a,ab,m,depth+1);rec(m,bc,c,depth+1)
        rec(self.r[-1],b,c)
    def _curveToOne(self,b,c,d):
        def rec(a,b,c,d,depth=0):
            if depth>=14 or max(dist(b,a,d),dist(c,a,d))<.3:self._lineTo(d);return
            ab=midpoint(a,b);bc=midpoint(b,c);cd=midpoint(c,d);q=midpoint(ab,bc);r=midpoint(bc,cd);m=midpoint(q,r);rec(a,ab,q,m,depth+1);rec(m,r,cd,d,depth+1)
        rec(self.r[-1],b,c,d)
    def _closePath(self):
        if self.r[0]==self.r[-1]:self.r.pop()
        self.rings.append(self.r);self.r=None
    def _endPath(self):raise ValueError('open digit contour')
def flatten(gs,n):
    p=Flat(gs);gs[n].draw(p)
    rs=sorted(p.rings,key=lambda r:-abs(area(r)))
    return normalize_orient(rs)
def bounds(rs):
    p=[p for r in rs for p in r];return min(x for x,y in p),min(y for x,y in p),max(x for x,y in p),max(y for x,y in p)
def fit(rs,b):
    x,y,X,Y=b;u,v,U,V=bounds(rs)
    assert U>u and V>v
    return [[(x+(p-u)*(X-x)/(U-u),y+(q-v)*(Y-y)/(V-v)) for p,q in r] for r in rs]
def clean_int(rs):
    out=[]
    for r in rs:
        z=[]
        for x,y in r:
            p=otRound(x),otRound(y)
            if not z or z[-1]!=p:z.append(p)
        if z[0]==z[-1]:z.pop()
        # remove exactly collinear intermediate points only
        again=True
        while again and len(z)>3:
            new=[];again=False
            for i,b in enumerate(z):
                a=z[i-1];c=z[(i+1)%len(z)]
                if (b[0]-a[0])*(c[1]-b[1])==(b[1]-a[1])*(c[0]-b[0]) and (b[0]-a[0])*(c[0]-b[0])+(b[1]-a[1])*(c[1]-b[1])>=0:again=True
                else:new.append(b)
            if len(new)<3:break
            z=new
        assert len(z)>=3
        out.append(z)
    return normalize_orient(out)
def compensate(rs,delta,target,join=2):
    q=offset(rs,delta,join)
    return None if q is None else fit(q,target)
def main():
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    for path in sorted(a.input.glob('*.ttf')):patch(path,a.output/path.name)
def patch(src,dst):
    f=TTFont(src,recalcBBoxes=True,recalcTimestamp=False)
    c=f.getBestCmap().copy();g=f['glyf'];h=f['hmtx'];gs=f.getGlyphSet();order=list(f.getGlyphOrder())
    refs=[c[ord(ch)] for ch in '²³'];large=[c[ord(ch)] for ch in '23']
    sx=sum(g[n].xMax-g[n].xMin for n in refs)/sum(g[n].xMax-g[n].xMin for n in large)
    sy=sum(g[n].yMax-g[n].yMin for n in refs)/sum(g[n].yMax-g[n].yMin for n in large)
    refcenter=sum((g[n].yMax+g[n].yMin)/2 for n in refs)/2
    basecenter=sum((g[n].yMax+g[n].yMin)/2 for n in large)/2
    sb=otRound(sum(h[n][1]+h[n][0]-g[n].xMax for n in refs)/4)
    assert sb>=35
    target_w=sum(stroke(flatten(gs,n)) for n in refs)/2
    preliminary={}
    for i in range(10):
        gn=c[ord(str(i))];a=g[gn]
        rs=flatten(gs,gn)
        width=otRound((a.xMax-a.xMin)*sx)
        low=otRound(refcenter+(a.yMin-basecenter)*sy)
        high=otRound(refcenter+(a.yMax-basecenter)*sy)
        box=sb,low,sb+width,high
        preliminary[i]=(fit(rs,box),box)
    # Calibrate a common optical offset against the existing ² and ³.
    def metric(delta):
        rr=[compensate(*[preliminary[i][0],delta,preliminary[i][1]]) for i in (2,3)]
        if any(t is None for t in rr):return None
        return sum(stroke(t) for t in rr)/2
    low=-20.;high=200.
    while metric(low) is None:low*=.5
    while metric(high) is None:high*=.8
    assert metric(low)<=target_w<=metric(high),(src.stem,target_w,metric(low),metric(high))
    for j in range(19):
        mid=(low+high)/2;val=metric(mid)
        if val is None:high=mid
        elif val<target_w:low=mid
        else:high=mid
    delta=(low+high)/2
    print(src.stem,'scale',round(sx,4),round(sy,4),'optical offset',round(delta,2),'target stroke estimate',round(target_w,1),'side bearing',sb,flush=True)
    def add(cp,glyph,w):
        n='uni%04X'%cp
        assert cp not in c and n not in order
        g[n]=glyph;order.append(n);f.setGlyphOrder(list(order));glyph.recalcBounds(g)
        h[n]=(w,glyph.xMin);c[cp]=n;return n
    for i,cp in enumerate(SUP_TAGS):
        if cp in c:
            assert i in (2,3);continue
        rs,box=preliminary[i]
        applied=delta
        # Keep the original silhouette and open counters for the heavier weights.
        if src.stem.endswith("-Bold"):applied=min(applied, {0:34,1:25,4:8,5:12,6:16,7:25,8:12,9:16}[i])
        if src.stem.endswith("-Medium"):applied=min(applied, {0:28,1:25,4:16,5:18,6:18,7:25,8:18,9:18}[i])
        for attempt in range(28):
            q=compensate(rs,applied,box,join=(1 if i==8 else 2))
            if q is not None:
                z=clean_int(q)
                try:
                    p=polygon(z);destroy(p);break
                except AssertionError:pass
            applied*=.88
        else:raise ValueError((src.stem,i,'rounding/offset failed'))
        if abs(applied-delta)>.1:print('  reduced offset to protect contours',i,round(applied,2),flush=True)
        pen=TTGlyphPen(g)
        for r in z:
            pen.moveTo(r[0])
            for t in r[1:]:pen.lineTo(t)
            pen.closePath()
        n=add(cp,pen.glyph(),box[2]-box[0]+2*sb)
        assert len(z)==g[c[ord(str(i))]].numberOfContours
    # Subscripts are exact vertical translations of all ten superscripts,
    # including the two preserved pre-existing glyphs.
    for i,cp in enumerate(SUB_TAGS):
        parent=c[SUP_TAGS[i]];pen=TTGlyphPen(g)
        pen.addComponent(parent,(1,0,0,1,0,-SUB_SHIFT))
        add(cp,pen.glyph(),h[parent][0])
    for tab in f['cmap'].tables:
        if tab.isUnicode():tab.cmap.update(c)
    f['OS/2'].recalcUnicodeRanges(f,pruneOnly=False)
    f['OS/2'].recalcAvgCharWidth(f)
    f.save(dst,reorderTables=False);f.close()
if __name__=='__main__':main()
