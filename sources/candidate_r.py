#!/usr/bin/env python3
"""Candidate R: Mathematical Sans modern Greek.
Original Latin/number geometry and existing Delta and pi are preserved.
Constructed using the existing weight's measured stems and optical dimensions.
Includes the GF Greek Core repertoire and canonical keraia partner U+02B9.
"""
import argparse,copy,math,unicodedata as ud
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.misc.transform import Transform
from fontTools.misc.roundTools import otRound as rnd
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.ttLib.removeOverlaps import skPathFromGlyph
from candidate_q import rect,xform,union,clip,to_glyph
from export_ufo import layout
import pathops

CAPS='ΑΒΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡΣΤΥΦΧΨΩ'
LOW='αβγδεζηθικλμνξοπρσςτυφχψω'
CAP_EQ=dict(zip('ΑΒΕΖΗΙΚΜΝΟΡΤΥΧ','ABEZHIKMNOPTYX'))

def stroke(commands,t,join=pathops.LineJoin.MITER_JOIN):
    p=pathops.Path()
    for a in commands:
        cmd,*v=a
        if cmd=='M':p.moveTo(*v)
        elif cmd=='L':p.lineTo(*v)
        elif cmd=='C':p.cubicTo(*v)
        elif cmd=='Q':p.quadTo(*v)
        elif cmd=='Z':p.close()
    p.stroke(t,pathops.LineCap.BUTT_CAP,join,4)
    p.convertConicsToQuads(.15)
    return p

def ellipse(x0,y0,x1,y1):
    cx=(x0+x1)/2;cy=(y0+y1)/2;rx=(x1-x0)/2;ry=(y1-y0)/2;k=.5522847498307936
    p=pathops.Path();p.moveTo(cx+rx,cy)
    p.cubicTo(cx+rx,cy-k*ry,cx+k*rx,cy-ry,cx,cy-ry)
    p.cubicTo(cx-k*rx,cy-ry,cx-rx,cy-k*ry,cx-rx,cy)
    p.cubicTo(cx-rx,cy+k*ry,cx-k*rx,cy+ry,cx,cy+ry)
    p.cubicTo(cx+k*rx,cy+ry,cx+rx,cy+k*ry,cx+rx,cy);p.close()
    return p

def ring(x0,y0,x1,y1,t):
    o=ellipse(x0,y0,x1,y1);i=ellipse(x0+t,y0+t,x1-t,y1-t)
    return pathops.op(o,i,pathops.PathOp.DIFFERENCE,clockwise=True)
def merge(*paths):
    p=paths[0]
    for q in paths[1:]:p=union(p,q)
    return p
def arc_cmd(cx,cy,rx,ry,a0,a1):
    # Cubic arcs with exact endpoint tangents, <=90 degrees per segment.
    count=math.ceil(abs(a1-a0)/(math.pi/2));out=[]
    for j in range(count):
        a=a0+(a1-a0)*j/count;b=a0+(a1-a0)*(j+1)/count
        q=4/3*math.tan((b-a)/4)
        x,y=cx+rx*math.cos(a),cy+ry*math.sin(a)
        xx,yy=cx+rx*math.cos(b),cy+ry*math.sin(b)
        out.append(('C',x-q*rx*math.sin(a),y+q*ry*math.cos(a),xx+q*rx*math.sin(b),yy-q*ry*math.cos(b),xx,yy))
    return out

def patch(src,dest):
    f=TTFont(src);g=f['glyf'];order=list(f.getGlyphOrder());c=dict(f.getBestCmap());oldc=dict(c)
    anchors,kern,fea=layout(f);newanchors={};inheritance={};added=[]
    t=g['I'].xMax-g['I'].xMin;sb=g['I'].xMin;bl=g['I'].yMin;h=g['I'].yMax-bl;x=g['n'].yMax-bl
    o=g['o'].xMax-g['o'].xMin;O=g['O'].xMax-g['O'].xMin
    n=g['n'].xMax-g['n'].xMin;N=g['N'].xMax-g['N'].xMin
    desc=abs(g['p'].yMin-bl);r=t/2;pad=85 if f['OS/2'].usWeightClass!=700 else 94
    def path(n):return skPathFromGlyph(n,f.getGlyphSet())
    def width(n):return f['hmtx'][n][0]
    def add(ch,a,w,base=None,top=None,bottom=None):
        cp=ord(ch) if isinstance(ch,str) else ch
        assert cp not in c,hex(cp)
        name=f'uni{cp:04X}'
        g[name]=a;order.append(name);f.setGlyphOrder(list(order));c[cp]=name;added.append(cp)
        f['hmtx'][name]=(rnd(w),a.xMin)
        if base:inheritance[name]=base
        cx=rnd((a.xMin+a.xMax)/2)
        newanchors[name]={'top':top or (cx,a.yMax+pad),'bottom':bottom or (cx,a.yMin-35)}
        return name
    def anc(name,kind):
        if name in newanchors:return newanchors[name][kind]
        z=next(a for a in anchors[name] if a['name']==kind);return z['x'],z['y']
    def duplicate(ch,base,inherit=True):
        bn=c[ord(base)] if isinstance(base,str) else c[base]
        a=copy.deepcopy(g[bn]);a.recalcBounds(g)
        top=bottom=None
        if bn in anchors or bn in newanchors:
            try:top=anc(bn,'top');bottom=anc(bn,'bottom')
            except StopIteration:pass
        return add(ch,a,width(bn),bn if inherit else None,top,bottom)
    def shape(ch,p,center=None,base=None):
        # Centerline construction uses y=0 at the weight's baseline.
        a=to_glyph(p);dx=sb-a.xMin
        a=to_glyph(xform(p,tx=dx,ty=bl));w=a.xMax+sb
        at=(rnd(center+dx),a.yMax+pad) if center is not None else None
        return add(ch,a,w,base=base,top=at)
    def flatcomp(parts):
        pen=TTGlyphPen(g)
        def flat(name,tr):
            if g[name].isComposite():
                for a in g[name].components:
                    n,tr2=a.getComponentInfo();flat(n,tr.transform(Transform(*tr2)))
            else:pen.addComponent(name,tuple(tr))
        for name,dx,dy in parts:flat(name,Transform(1,0,0,1,rnd(dx),rnd(dy)))
        a=pen.glyph();a.recalcBounds(g);return a
    def S(*cmd):return stroke(cmd,t)
    # --- capitals. Identical geometric Latin forms are exact independent copies.
    for ch,b in CAP_EQ.items():duplicate(ch,b)
    # Γ and Λ are exact transformations of the family's L and V.
    shape('Γ',xform(path('L'),ty=h+bl,sy=-1),base='L')
    shape('Λ',xform(path('V'),ty=h+bl,sy=-1),base='A')
    duplicate('Π','∏',False);duplicate('Σ','∑',False)
    # Θ: centered horizontal bar is deliberately separated from circular bowl.
    duplicate('Θ','O',False)
    gn=c[ord('Θ')];base=g['O'];yc=(base.yMin+base.yMax)/2
    p=merge(path('O'),rect(base.xMin+(base.xMax-base.xMin)*.30,yc-r,base.xMin+(base.xMax-base.xMin)*.70,yc+r))
    a=to_glyph(p);g[gn]=a;f['hmtx'][gn]=(width('O'),a.xMin)
    # Ξ: three parallel bars, optical center bar shorter.
    w=N*.94;shape('Ξ',merge(rect(0,h-t,w,h),rect(w*.14,h/2-r,w*.86,h/2+r),rect(0,0,w,t)))
    # Φ: an elliptical bowl centered on a vertical stem.
    w=O*.89;cy=h/2;bh=h*.77
    shape('Φ',merge(ring(0,cy-bh/2,w,cy+bh/2,t),rect(w/2-r,0,w/2+r,h)),center=w/2)
    # Ψ: symmetrical U-bowl suspended above baseline with one central stem.
    w=O*.82;mid=w/2;yb=h*.32
    b=S(('M',r,h),('L',r,h*.66),('C',r,h*.43,w*.25,yb,mid,yb),('C',w*.75,yb,w-r,h*.43,w-r,h*.66),('L',w-r,h))
    shape('Ψ',merge(b,rect(mid-r,0,mid+r,h)),center=mid)
    # Ω: broad continuous elliptical arc with two horizontal feet.
    w=O*.93;cx=w/2;cy=h*.52;rx=w*.43-r;ry=h*.48-r
    a0=math.radians(225);a1=math.radians(-45)
    # Travel clockwise from lower-left round top to lower-right.
    # For clockwise traversal start at 225° and decrease to -45°.
    p0=(cx+rx*math.cos(a0),cy+ry*math.sin(a0));p1=(cx+rx*math.cos(a1),cy+ry*math.sin(a1))
    cmds=[('M',0,r),('L',p0[0],r),('L',*p0)]+arc_cmd(cx,cy,rx,ry,a0,a1)+[('L',p1[0],r),('L',w,r)]
    shape('Ω',S(*cmds))
    # --- lowercase. Widths derive from circular o, n, and the measured stem.
    # α: a circular bowl and a slanted, eased right leg.
    w=o*.94;bw=w*.83;mid=x*.50
    bowl=ring(0,-10,bw,x+10,t)
    rr=bw-r;leg=S(('M',w-r,x),('C',w-r,x*.78,rr,mid+x*.15,rr,mid),('C',rr,x*.18,w-r,r,w+stem_tail(t),r))
    shape('α',merge(bowl,leg))
    # β: upper and lower bowls share a smooth waist and a vertical descender.
    w=n*1.01;cy=x*.58;top=h*.97
    left=r;right=w-r;xc=w*.52
    upper=S(('M',left,-desc),('L',left,top*.76),('C',left,top*.92,w*.24,top+r*.05,w*.48,top),('C',w*.77,top,right,top*.87,right,top*.77),('C',right,cy+x*.15,w*.69,cy,xc,cy),('L',w*.39,cy))
    lower=S(('M',w*.39,cy),('C',w*.70,cy,right,cy-x*.12,right,x*.30),('C',right,x*.10,w*.77,r,w*.48,r),('C',w*.25,r,left,x*.14,left,x*.32))
    shape('β',merge(upper,lower))
    # γ: downward loop-free stem, two curved shoulders with tangential joining.
    w=n*.99;mid=w*.52
    main=S(('M',r,x),('C',w*.14,x*.74,mid,x*.34,mid,r),('C',mid,-desc*.35,mid,-desc*.70,mid,-desc))
    arm=S(('M',w-r,x),('C',w*.88,x*.70,mid+x*.02,x*.26,mid,r))
    shape('γ',merge(main,arm))
    # δ: an o-like loop with top return stroke distinct from partial differential.
    w=o*.94;bh=x*.86
    bowl=ring(0,-10,w,bh+8,t)
    tail=S(('M',w*.82,h*.92),('C',w*.52,h*1.02,w*.27,h*.96,w*.27,h*.80),('C',w*.27,h*.65,w*.64,bh*.99,w*.72,bh*.78))
    shape('δ',merge(bowl,tail))
    # ε: open double arc with a horizontal middle arm.
    w=n*.91;left=r;right=w-r;ym=x*.51;top=x-r
    p=S(('M',right,top-x*.12),('C',w*.76,top,w*.43,top,w*.31,top),('C',w*.08,top,left,ym+x*.16,left,ym+x*.11),('C',left,ym+x*.04,w*.20,ym,w*.38,ym),('L',w*.70,ym))
    q=S(('M',w*.70,ym),('L',w*.38,ym),('C',w*.18,ym,left,ym-x*.09,left,ym-x*.19),('C',left,x*.12,w*.22,r,w*.47,r),('C',w*.67,r,w*.83,r+x*.07,right,r+x*.14))
    shape('ε',merge(p,q))
    # ζ: flat crown, descending sweep and hook.
    w=n*.88;end=w*.55
    p=S(('M',r,h-r),('L',w-r,h-r),('C',w*.70,h*.77,r,x*.65,r,x*.37),('C',r,x*.10,w*.30,r,w*.63,r),('C',w*.84,r,w*.94,-desc*.19,w*.81,-desc*.48),('C',w*.76,-desc*.65,w*.68,-desc*.78,end,-desc*.92))
    shape('ζ',p)
    # η: exact n bowl extended with a right descender.
    p=merge(path('n'),rect(g['n'].xMax-t,bl-desc,g['n'].xMax,bl+t))
    shape('η',xform(p,ty=-bl),base='n')
    # θ: elliptical tall lowercase bowl with full middle divider.
    w=o*.80;ht=h*.99
    shape('θ',merge(ring(0,-10,w,ht+10,t),rect(r,ht*.49-r,w-r,ht*.49+r)),center=w/2)
    # ι: short stem with eased tail. Accent center placed over upright.
    w=max(t*2.5,n*.37)
    p=S(('M',r,x),('L',r,x*.26),('C',r,x*.08,w*.43,r,w*.61,r),('L',w-r,r))
    shape('ι',p,center=r)
    # κ: half-height k, with the arms and stem retaining the family stroke.
    w=n*.95;join=x*.47
    p=rect(0,0,t,x);q=S(('M',w-r,x-r),('L',r,join),('L',w-r,r))
    shape('κ',merge(p,clip(q,rect(0,-8192,8192,8192))),center=w/2)
    # λ: sloped upright with gently rounded head and a branching left leg.
    w=o*.97;yj=x*.67;mid=w*.38+(w-r-w*.38)*(h*.81-yj)/(h*.81-r)
    p=S(('M',w*.12,h-r),('C',w*.27,h-r,w*.33,h*.94,w*.38,h*.81),('L',w-r,r))
    q=S(('M',r,r),('L',mid,yj))
    shape('λ',merge(p,q))
    # μ: u bowl and left descender, preserving the original u.
    p=merge(path('u'),rect(g['u'].xMin,bl-desc,g['u'].xMin+t,g['u'].yMax))
    shape('μ',xform(p,ty=-bl),base='u')
    duplicate('ν','v');duplicate('ο','o');duplicate('ρ','p')
    # ξ: two open returning arcs and a small descending tail.
    w=n*.91;ym=x*.56
    p=S(('M',r,h-r),('L',w-r,h-r),('C',w*.66,h*.88,w*.18,h*.76,w*.18,h*.63),('C',w*.18,h*.52,w*.36,ym,w*.59,ym),('L',w*.73,ym))
    q=S(('M',w*.73,ym),('C',w*.43,ym,r,ym-x*.13,r,x*.27),('C',r,x*.08,w*.31,r,w*.63,r),('C',w*.88,r,w*.91,-desc*.21,w*.81,-desc*.48),('C',w*.76,-desc*.64,w*.66,-desc*.78,w*.55,-desc*.92))
    shape('ξ',merge(p,q))
    # ς final sigma: open circular bowl flowing to a descending hook.
    w=o*.85
    p=S(('M',w-r,x*.82),('C',w*.80,x*.93,w*.62,x-r,w*.47,x-r),('C',w*.16,x-r,r,x*.77,r,x*.48),('C',r,x*.20,w*.22,r,w*.58,r),('C',w*.82,r,w*.90,-desc*.20,w*.77,-desc*.52),('C',w*.71,-desc*.70,w*.60,-desc*.86,w*.47,-desc*.93))
    shape('ς',p)
    # σ: o bowl with a flat horizontal terminal extending at upper right.
    w=o;ringp=ring(0,-10,w,x+10,t)
    shape('σ',merge(ringp,rect(w*.50,x+10-t,w+max(t*.65,90),x+10)),center=w/2)
    # τ: horizontal cap and hanging eased stem.
    w=n*.94;mid=w*.51
    p=S(('M',mid,x-r),('L',mid,x*.28),('C',mid,x*.10,mid+w*.15,r,mid+w*.37,r))
    shape('τ',merge(p,rect(0,x-t,w,x)),center=mid)
    # υ: open bowl, no extra right-stem terminal.
    w=n*.99;mid=w/2
    p=S(('M',r,x),('L',r,x*.43),('C',r,x*.16,w*.23,r,mid,r),('C',w*.77,r,w-r,x*.16,w-r,x*.43),('L',w-r,x))
    shape('υ',p,center=mid)
    # φ: a geometric ring with a vertical ascender and descender.
    w=o*.97
    shape('φ',merge(ring(0,-10,w,x+10,t),rect(w/2-r,-desc,w/2+r,h*.88)),center=w/2)
    # χ: crossing diagonal strokes, descender below line.
    w=n*1.02
    shape('χ',merge(S(('M',r,x-r),('L',w-r,-desc+r)),S(('M',w-r,x-r),('L',r,-desc+r))))
    # ψ: U-shaped cup plus central descending stem.
    w=o*1.06;mid=w/2
    p=S(('M',r,x),('L',r,x*.43),('C',r,x*.16,w*.25,r,mid,r),('C',w*.75,r,w-r,x*.16,w-r,x*.43),('L',w-r,x))
    shape('ψ',merge(p,rect(mid-r,-desc,mid+r,h*.89)),center=mid)
    # ω: twin smooth bowls sharing a flat-ended mid-height stem.
    w=o*1.19;mid=w/2
    p=S(('M',r,x-r),('C',r,x*.78,r,x*.47,r,x*.35),('C',r,x*.09,w*.12,r,w*.26,r),('C',w*.41,r,mid,x*.16,mid,x*.36),('L',mid,x*.70))
    q=S(('M',mid,x*.70),('L',mid,x*.36),('C',mid,x*.16,w*.59,r,w*.74,r),('C',w*.88,r,w-r,x*.09,w-r,x*.35),('C',w-r,x*.47,w-r,x*.78,w-r,x-r))
    shape('ω',merge(p,q),center=mid)
    # Greek Kai symbols: historical forms, separately constructed.
    w=N;yj=h*.53
    p=merge(rect(0,0,t,h),S(('M',w-r,h-r),('L',r,yj),('L',w-r,r),('C',w-r,-desc*.35,w*.72,-desc*.72,w*.43,-desc*.78),('C',w*.30,-desc*.80,w*.20,-desc*.77,w*.13,-desc*.72)))
    shape('Ϗ',clip(p,rect(0,-8192,8192,8192)))
    w=n*1.04
    p=S(('M',r,x-r),('C',w*.22,x-r,w*.33,x*.75,w*.33,x*.58),('C',w*.33,x*.39,w*.22,x*.15,r,r),('L',w-r,x-r),('C',w*.82,x*.66,w*.77,x*.37,w*.83,x*.21),('C',w*.88,x*.09,w-r,r,w-r,-desc*.25),('C',w-r,-desc*.65,w*.81,-desc*.8,w*.61,-desc*.85))
    shape('ϗ',p)
    # Signs and spacing accents. Canonical partners included.
    duplicate(0x037E,';',False);duplicate(0x0387,'·',False)
    duplicate(0x0374,0x2032,False);duplicate(0x02B9,0x0374,False)
    base=c[0x0374];p=path(base);a=g[base];shape('͵',xform(p,ty=-bl-a.yMin-desc*.32))
    acute=c[0x0301];dia=c[0x0308];ac=g[acute];di=g[dia]
    def spacing(cp,parts):
        a=flatcomp(parts);dx=sb-a.xMin
        a=flatcomp([(b,x+dx,y) for b,x,y in parts])
        return add(cp,a,a.xMax+sb)
    spacing(0x0384,[(acute,0,bl+h-ac.yMax)])
    gap=max(32,t*.22)
    spacing(0x0385,[(dia,0,bl+h-ac.yMax-gap-di.yMax),(acute,0,bl+h-ac.yMax)])
    # Precomposed tonos and dialytika. Uppercase tonos belongs to the upper-left
    # rather than above the letter. Keep all pre-existing vertical metrics.
    for cp in (0x386,0x388,0x389,0x38A,0x38C,0x38E,0x38F,0x390,0x3AA,0x3AB,0x3AC,0x3AD,0x3AE,0x3AF,0x3B0,0x3CA,0x3CB,0x3CC,0x3CD,0x3CE):
        d=[ord(z) for z in ud.normalize('NFD',chr(cp))]
        base=c[d[0]];a=g[base];topx,topy=anc(base,'top');marks=d[1:]
        if chr(d[0]).isupper() and marks==[0x301]:
            yy=bl+h-ac.yMax
            region=clip(path(base),rect(-8192,yy+ac.yMin-10,8192,8192))
            bx=region.bounds[0] if len(region)>0 else a.xMin
            xx=rnd(bx-max(60,t*.4)-ac.xMax)
            dx=max(0,rnd(sb-(xx+ac.xMin)))
            gg=flatcomp([(base,dx,0),(acute,xx+dx,yy)])
            add(cp,gg,width(base)+dx,base=base)
        else:
            # Above-mark placement uses the same anchors as decomposed text.
            pp=[(base,0,0)];yy=topy
            for mark in marks:
                m=c[mark];gg=g[m]
                pp.append((m,topx,yy));yy+=gg.yMax+gap
            gg=flatcomp(pp);add(cp,gg,width(base),base=base,top=(topx,gg.yMax+pad),bottom=anc(base,'bottom'))
    assert all(ord(z) in c for z in CAPS+LOW)
    # Greek Core+canonical keraia partner. Ohm/micro compatibility forms left
    # for a later mathematical-symbol pass.
    assert len(added)==76, (len(added),[hex(k) for k in added])
    for tab in f['cmap'].tables:
        if tab.isUnicode() and tab.format in (4,12):
            for cp in added:tab.cmap[cp]=c[cp]
    assert set(oldc).issubset(c)
    # Add Greek script declarations and mark anchors; leave existing rules untouched.
    fea=fea.replace('languagesystem latn dflt;','languagesystem latn dflt;\nlanguagesystem grek dflt;')
    lines=[f"  pos base {n} <anchor {a['top'][0]} {a['top'][1]}> mark @MC_0 <anchor {a['bottom'][0]} {a['bottom'][1]}> mark @MC_1;" for n,a in newanchors.items() if ud.category(chr(int(n[3:],16))).startswith('L')]
    fea=fea.replace('} mark;','\n'.join(lines)+'\n} mark;')
    # Kerning inherited only where the core shape is the same or derivative.
    alts={}
    for name,b in inheritance.items():alts.setdefault(b,[]).append(name)
    extra={}
    for (l,r0),v in kern.items():
        for aa in [l]+alts.get(l,[]):
            for bb in [r0]+alts.get(r0,[]):
                if (aa,bb)!=(l,r0):extra[aa,bb]=v
    fea=fea.replace('} kern;','\n'.join(f"  pos {a} {b} {v};" for (a,b),v in sorted(extra.items()))+'\n} kern;')
    addOpenTypeFeaturesFromString(f,fea,tables={'GSUB','GPOS','GDEF'})
    f['meta'].data={'dlng':'Latn,Grek','slng':'Latn,Grek'}
    f['OS/2'].recalcUnicodeRanges(f,pruneOnly=False)
    f.save(dest)
    print(src.name,'added',len(added),'new codepoints;',len(c),'total Unicode;',len(extra),'new kern pairs')

def stem_tail(t):return max(25,t*.15)
def main():
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    for src in sorted(a.input.glob('*.ttf')):patch(src,a.output/src.name)
if __name__=='__main__':main()
