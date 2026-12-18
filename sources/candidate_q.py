#!/usr/bin/env python3
"""Add the 40 auxiliary Latin codepoints reported missing by Fontspector.
The base design and existing glyphs are unmodified; experimental new glyphs
are built from the family's own components, stems, and original geometry.
Requires FontTools and skia-pathops.
"""
import argparse, math, unicodedata
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.ttLib.removeOverlaps import skPathFromGlyph
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.transformPen import TransformPen
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.ttLib.tables._g_l_y_f import OVERLAP_COMPOUND, GlyphCoordinates
from array import array
from fontTools.ttLib import newTable
from fontTools.misc.roundTools import otRound
from fontTools.misc.transform import Transform
import pathops
from export_ufo import layout

CPS=[0x114,0x115,0x12C,0x12D,0x132,0x133,0x13F,0x140,0x14A,0x14B,0x14C,0x14D,0x14E,0x14F,0x166,0x167,0x16C,0x16D,0x17F,0x1B7,0x1CD,0x1CE,0x1D3,0x1D4,0x1E4,0x1E5,0x1E6,0x1E7,0x1E8,0x1E9,0x1EE,0x1EF,0x1FE,0x1FF,0x21E,0x21F,0x292,0x2BB,0x1EBC,0x1EBD]

def rect(x0,y0,x1,y1):
    p=pathops.Path();p.moveTo(x0,y0);p.lineTo(x0,y1);p.lineTo(x1,y1);p.lineTo(x1,y0);p.close();return p

def xform(path, tx=0,ty=0, sx=1,sy=1):
    p=pathops.Path();path.draw(TransformPen(p.getPen(),(sx,0,0,sy,tx,ty)));return p

def union(a,b):return pathops.op(a,b,pathops.PathOp.UNION,clockwise=True)
def clip(a,r):return pathops.op(a,r,pathops.PathOp.INTERSECTION,clockwise=True)

def to_glyph(p):
    p=pathops.simplify(p,clockwise=True)
    p.convertConicsToQuads(0.2)
    t=TTGlyphPen(None);p.draw(Cu2QuPen(t,max_err=0.35,reverse_direction=False))
    a=t.glyph()
    # Remove redundant consecutive on-curve integer points caused by
    # quantization of Boolean intersections; shapes remain unchanged.
    coords=[];flags=[];ends=[];start=0
    for end in a.endPtsOfContours:
        pp=[];ff=[]
        for k in range(start,end+1):
            pt=tuple(a.coordinates[k]);fl=a.flags[k]
            if pp and pt==pp[-1] and fl&1 and ff[-1]&1:continue
            pp.append(pt);ff.append(fl)
        if len(pp)>1 and pp[0]==pp[-1] and ff[0]&1 and ff[-1]&1:pp.pop();ff.pop()
        coords.extend(pp);flags.extend(ff);ends.append(len(coords)-1);start=end+1
    a.coordinates=GlyphCoordinates(coords);a.flags=array("B",flags);a.endPtsOfContours=ends
    a.recalcBounds(None);return a

def patch(src,dest):
    f=TTFont(src);g=f['glyf'];order=list(f.getGlyphOrder());c=dict(f.getBestCmap())
    assert not set(CPS)&set(c)
    anchors,kern,fea=layout(f)
    # Only new letters get new kerning/mark positioning rules.
    newnames=[]; newanchors={}; inheritance={}; markpad=85 if f['OS/2'].usWeightClass!=700 else 94
    stem=g['I'].xMax-g['I'].xMin;sb=g['I'].xMin;cap=g['I'].yMax;baseline=g['I'].yMin;xh=g['n'].yMax
    dotless='dotlessi.proto'
    def path(n):return skPathFromGlyph(n,f.getGlyphSet())
    def add(cp,a,width,base=None,top=None,bottom=None,center=None,lsb=None):
        n='uni%04X'%cp
        assert n not in order
        g[n]=a
        order.append(n);f.setGlyphOrder(list(order));f['hmtx'][n]=(otRound(width),a.xMin if lsb is None else lsb)
        c[cp]=n;newnames.append(n)
        if base:inheritance[n]=base
        cx=otRound((a.xMin+a.xMax)/2 if center is None else center)
        top=(cx,a.yMax+markpad) if top is None else top
        bottom=(cx,a.yMin-35) if bottom is None else bottom
        newanchors[n]={'top':top,'bottom':bottom}
        return n
    def comp(parts):
        pen=TTGlyphPen(g)
        def flat(n,tr):
            if g[n].isComposite():
                for child in g[n].components:
                    nn,trans=child.getComponentInfo()
                    flat(nn,tr.transform(Transform(*trans)))
            else:pen.addComponent(n,tuple(tr))
        for n,x,y in parts:flat(n,Transform(1,0,0,1,otRound(x),otRound(y)))
        a=pen.glyph();a.recalcBounds(g);return a
    def get_anchor(n,label):
        if n in newanchors:return newanchors[n][label]
        aa=next(a for a in anchors[n] if a['name']==label)
        return aa['x'],aa['y']
    def width(n):return f['hmtx'][n][0]
    # Discrete design alternates; create the core letters first.
    # IJ uses the original I + J and i + j without scaling.
    for cp,bc,dc in [(0x132,'I','J'),(0x133,'i','j')]:
        b,d=c[ord(bc)],c[ord(dc)];a=comp([(b,0,0),(d,width(b),0)])
        add(cp,a,width(b)+width(d))
    # Catalan historical L-with-middle-dot. Upper dot aligned over the L arm;
    # lowercase dot placed after the stem at half x-height.
    for cp,ch in [(0x13F,'L'),(0x140,'l')]:
        b=c[ord(ch)];m=c[0xB7]; dot=g[m]
        dy=otRound((cap+baseline)/2-(dot.yMin+dot.yMax)/2) if ch=='L' else otRound((xh+baseline)/2-(dot.yMin+dot.yMax)/2)
        if ch=='L':dx=g[b].xMax-dot.xMax;w=width(b)
        else:dx=width(b);w=width(b)+width(m)
        a=comp([(b,0,0),(m,dx,dy)])
        add(cp,a,w)
    # Eng: retain original N/n and attach exactly the family's own j hook.
    j=g['uni0237']; jp=path('uni0237')
    for cp,ch in [(0x14A,'N'),(0x14B,'n')]:
        b=c[ord(ch)];dx=g[b].xMax-j.xMax
        hook=clip(jp,rect(-4096,-4096,4096,baseline+max(30,stem)))
        p=union(path(b),xform(hook,tx=dx))
        add(cp,to_glyph(p),width(b),base=b,top=get_anchor(b,'top'))
    # T and t strokes: reuse the actual original stem/crossbar weight.
    for cp,ch in [(0x166,'T'),(0x167,'t')]:
        b=c[ord(ch)];a=g[b]
        if ch=='T':cx=width(b)/2;half=(a.xMax-a.xMin)*0.32; y=cap*.50
        else:
            stemtop=[x for x,y in a.coordinates if y==a.yMax]
            cx=(min(stemtop)+max(stemtop))/2;half=(a.xMax-a.xMin)*0.35;y=xh*.50
        p=union(path(b),rect(otRound(cx-half),otRound(y-stem/2),otRound(cx+half),otRound(y+stem/2)))
        add(cp,to_glyph(p),width(b),base=b,top=get_anchor(b,'top'),bottom=get_anchor(b,'bottom'))
    # Long s: preserve f's hook but remove the crossbar and extend its vertical stem.
    b='f';a=g[b];foot=[x for x,y in a.coordinates if y==a.yMin]
    steml,stemr=min(foot),max(foot)
    cut=otRound(xh+max(100,stem*0.70))
    # Clip the f above the top horizontal bar. Stem overlaps cut by 12 units.
    hook=clip(path(b),rect(-4096,cut,4096,4096))
    body=rect(steml,a.yMin,stemr,cut+12)
    p=union(hook,body);p=xform(p,tx=sb-steml)
    aa=to_glyph(p);add(0x17F,aa,aa.xMax+sb)
    # Ezh: flat top and diagonal echo Z; lower bowl is a smooth cubic
    # constructed to match the design's stem width, with flat terminals.
    for cp,upper in [(0x1B7,True),(0x292,False)]:
        b='Z' if upper else 'z';w=width(b)
        ytop=(cap if upper else xh)-stem/2
        ybottom=(baseline-12 if upper else -428+baseline)-0+stem/2
        # waist axis above the descender in lower-case, at mid height in caps.
        waist=otRound((cap+baseline)*.52 if upper else xh*.43)
        left=sb+stem*.20;right=w-sb-stem*.55;mid=left+(right-left)*.44
        # Explicit outer/inner bowl instead of offset curves: monotone
        # cubic quadrants, matching tangents and an unambiguous flat tip.
        t=stem/2; h=waist-ybottom; ym=(waist+ybottom)/2
        xend=left+stem*.15; ye=ybottom+h*.18
        outer=right+t; inner=right-t
        po=pathops.Path()
        po.moveTo(mid,waist+t)
        po.cubicTo(mid+(outer-mid)*.63,waist+t,outer,ym+(h/2+t)*.70,outer,ym)
        po.cubicTo(outer,ym-(h/2+t)*.70,mid+(outer-mid)*.63,ybottom-t,mid,ybottom-t)
        po.cubicTo(mid-(mid-xend)*.52,ybottom-t,xend+stem*.06,ye-stem*.68,xend-stem*.32,ye-stem*.39)
        po.lineTo(xend+stem*.32,ye+stem*.39)
        po.cubicTo(xend+stem*.70,ye+stem*.10,mid-(mid-xend)*.52,ybottom+t,mid,ybottom+t)
        po.cubicTo(mid+(inner-mid)*.63,ybottom+t,inner,ym-(h/2-t)*.70,inner,ym)
        po.cubicTo(inner,ym+(h/2-t)*.70,mid+(inner-mid)*.63,waist-t,mid,waist-t)
        po.lineTo(mid-stem*.55,waist-t);po.lineTo(mid-stem*.55,waist+t);po.close()
        # Straight upper segment has a precise flat terminal and mitred bend.
        pt=pathops.Path();pt.moveTo(left,ytop);pt.lineTo(right,ytop);pt.lineTo(mid-stem*.20,waist)
        pt.stroke(stem,pathops.LineCap.BUTT_CAP,pathops.LineJoin.MITER_JOIN,4)
        p=union(po,pt);aa=to_glyph(p);p=xform(p,tx=sb-aa.xMin)
        aa=to_glyph(p);add(cp,aa,aa.xMax+sb)
    # G stroke: second horizontal bar at the outer right curve; no scaling.
    for cp,ch in [(0x1E4,'G'),(0x1E5,'g')]:
        b=c[ord(ch)];a=g[b]
        y=otRound(cap*.29) if ch=='G' else otRound(-110+baseline)
        # Bar crosses the right bowl/stem and extends ~one stem plus the
        # design's sidebearing. Use exact family weight.
        x1=a.xMax+max(stem*.52,70);x0=a.xMax-max(300,stem*1.70)
        p=union(path(b),rect(otRound(x0),otRound(y-stem/2),otRound(x1),otRound(y+stem/2)))
        aa=to_glyph(p);add(cp,aa,max(width(b),aa.xMax+sb),base=b,top=get_anchor(b,'top'),bottom=get_anchor(b,'bottom'))
    # Modifier turned comma: same turned shape as left quotation mark,
    # aligned to the upper boundary of the right quotation mark.
    b=c[0x2018]; dy=g[c[0x2019]].yMax-g[b].yMax
    a=comp([(b,0,dy)]);add(0x2BB,a,width(b))
    # Canonically decomposable accented letters. All use the existing mark
    # outlines and GPOS anchors (dotless i for breve), no new accent design.
    for cp in CPS:
        if cp in c:continue
        decomp=unicodedata.decomposition(chr(cp)).split()
        assert len(decomp)==2 and not decomp[0].startswith('<'),hex(cp)
        bc,mc=(int(x,16) for x in decomp)
        base=c[bc];b=dotless if bc==ord('i') else base
        m=c[mc];x,y=get_anchor(b,'top')
        if bc in (0xD8,0xF8):
            # Slash overhangs at the right, not at the accent center.
            # Match the unbarred O/o accent row and preserve vertical metrics.
            x,y=get_anchor(c[ord('O' if bc==0xD8 else 'o')],'top')
        ma=next(a for a in anchors[m] if a['name']=='_top')
        a=comp([(b,0,0),(m,x-ma['x'],y-ma['y'])])
        # Nested Ø/ø compounds overlap in the base only; their flag is
        # already on Ø/ø, the accent is not overlapping.
        if bc in (0xD8,0xF8):a.components[0].flags |= OVERLAP_COMPOUND
        add(cp,a,width(base),base=base,top=(x,a.yMax+markpad),bottom=get_anchor(b,'bottom'))
    assert len(newnames)==40
    for t in f['cmap'].tables:
        if t.isUnicode() and t.format in (4,12):
            for cp in CPS:t.cmap[cp]=c[cp]
    # Extend GPOS mark attachment; inherit existing pair kerning for the
    # new variants only. Do not change the existing feature rules.
    lines=[f"  pos base {n} <anchor {a['top'][0]} {a['top'][1]}> mark @MC_0 <anchor {a['bottom'][0]} {a['bottom'][1]}> mark @MC_1;" for n,a in newanchors.items()]
    fea=fea.replace('} mark;','\n'.join(lines)+'\n} mark;')
    # Expand inherited kerning from directly related existing letters.
    alternatives={}
    for n,b in inheritance.items():alternatives.setdefault(b,[]).append(n)
    extra={}
    for (l,r),v in kern.items():
        for a in [l]+alternatives.get(l,[]):
            for b in [r]+alternatives.get(r,[]):
                if (a,b)!=(l,r): extra[a,b]=v
    fea=fea.replace('} kern;','\n'.join(f"  pos {a} {b} {v};" for (a,b),v in sorted(extra.items()))+'\n} kern;')
    addOpenTypeFeaturesFromString(f,fea,tables={'GSUB','GPOS','GDEF'})
    assert all(n in f['GDEF'].table.GlyphClassDef.classDefs for n in newnames)
    # Recalculate character coverage fields; retain family ascender etc.
    f['OS/2'].recalcUnicodeRanges(f,pruneOnly=False)
    f.save(dest)
    print(src.name, len(newnames),'new encoded glyphs',len(extra),'additional inherited kern pairs')

def main():
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    for src in sorted(a.input.glob('*.ttf')):patch(src,a.output/src.name)
if __name__=='__main__':main()
