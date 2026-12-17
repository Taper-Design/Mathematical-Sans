from pathlib import Path
import ctypes as C
import copy, math
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
from fontTools.misc.fixedTools import floatToFixedToFloat
import argparse
from release_metadata import apply_outline_corrections
parser=argparse.ArgumentParser(description="Build the Medium face from the released Regular and Bold masters. Requires fontTools and FreeType 2 (Linux).")
parser.add_argument('--fonts-dir',type=Path,default=Path('fonts'))
parser.add_argument('--output',type=Path,default=Path('fonts/MathematicalSans-Medium.ttf'))
args=parser.parse_args()
r=TTFont(args.fonts_dir/'MathematicalSans-Regular.ttf',recalcTimestamp=False)
b=TTFont(args.fonts_dir/'MathematicalSans-Bold.ttf',recalcTimestamp=False)
f=copy.deepcopy(r)
class Vec(C.Structure): _fields_=[('x',C.c_long),('y',C.c_long)]
class Outline(C.Structure): _fields_=[('n_contours',C.c_short),('n_points',C.c_short),('points',C.POINTER(Vec)),('tags',C.POINTER(C.c_ubyte)),('contours',C.POINTER(C.c_short)),('flags',C.c_int)]
ft=C.CDLL('libfreetype.so.6')
ft.FT_Outline_EmboldenXY.argtypes=[C.POINTER(Outline),C.c_long,C.c_long]
ft.FT_Outline_EmboldenXY.restype=C.c_int
mix=lambda a,b: round((2*a+b)/3)
gly=f['glyf']; rg=r['glyf'];bg=b['glyf']
# Preserve regular's original contour topology; FreeType expands by 40 units.
# Interpolate the extents from the existing masters to keep heights and proportions.
for n in f.getGlyphOrder():
 g=gly[n]; a=rg[n]; z=bg[n]
 if g.isComposite() or g.numberOfContours==0:continue
 points=(Vec*len(g.coordinates))(*(Vec(x*64,y*64) for x,y in g.coordinates))
 tags=(C.c_ubyte*len(g.flags))(*(int(x&1) for x in g.flags))
 contours=(C.c_short*len(g.endPtsOfContours))(*g.endPtsOfContours)
 outline=Outline(len(contours),len(points),points,tags,contours,0)
 assert ft.FT_Outline_EmboldenXY(C.byref(outline),40*64,40*64)==0,n
 x=[p.x/64 for p in points];y=[p.y/64 for p in points]
 def fit(v,k):
  lo,hi=min(v),max(v)
  tl=mix(getattr(a,k+'Min'),getattr(z,k+'Min'));th=mix(getattr(a,k+'Max'),getattr(z,k+'Max'))
  return [round(tl+(t-lo)*(th-tl)/(hi-lo)) if hi>lo else tl for t in v]
 g.coordinates=GlyphCoordinates(list(zip(fit(x,'x'),fit(y,'y'))))
 g.recalcBounds(gly)
for n in f.getGlyphOrder():
 g=gly[n];a=rg[n];z=bg[n]
 if g.isComposite():
  if z.isComposite() and [c.glyphName for c in a.components]==[c.glyphName for c in z.components]:
   for c,ca,cz in zip(g.components,a.components,z.components):
    if hasattr(c,'x') and hasattr(cz,'x'):
     c.x=mix(ca.x,cz.x);c.y=mix(ca.y,cz.y)
    # preserving component transform is safest; existing identical transform expected
    if hasattr(ca,'transform') or hasattr(cz,'transform'):
     assert ca.getComponentInfo()[1][:4]==cz.getComponentInfo()[1][:4],n
  g.recalcBounds(gly)
 advance=mix(r['hmtx'][n][0],b['hmtx'][n][0])
 f['hmtx'][n]=(advance,getattr(g,'xMin',0) if g.numberOfContours else mix(r['hmtx'][n][1],b['hmtx'][n][1]))
# Kerning interpolate sparse pair positions from both masters (missing = 0);
# regular retains same lookup and glyph coverage, with conservative reduced adjustments for missing Bold pairs.
def pairs(font):
 st=font['GPOS'].table.LookupList.Lookup[0].SubTable[0]
 assert st.Format==1
 return {(a,p.SecondGlyph):getattr(p.Value1,'XAdvance',0) for a,ps in zip(st.Coverage.glyphs,st.PairSet) for p in ps.PairValueRecord}
bp=pairs(b)
st=f['GPOS'].table.LookupList.Lookup[0].SubTable[0]
for a,ps in zip(st.Coverage.glyphs,st.PairSet):
 for p in ps.PairValueRecord:
  p.Value1.XAdvance=mix(p.Value1.XAdvance,bp.get((a,p.SecondGlyph),0))
# Anchor interpolation where same base and mark lists, keep all other OpenType layout.
m=f['GPOS'].table.LookupList.Lookup[1].SubTable[0];mb=b['GPOS'].table.LookupList.Lookup[1].SubTable[0]
assert m.Format==mb.Format==1
def blendanchor(a,z):
 if a is not None and z is not None:
  a.XCoordinate=mix(a.XCoordinate,z.XCoordinate);a.YCoordinate=mix(a.YCoordinate,z.YCoordinate)
B=dict(zip(mb.MarkCoverage.glyphs,mb.MarkArray.MarkRecord))
for n,v in zip(m.MarkCoverage.glyphs,m.MarkArray.MarkRecord):
 z=B.get(n)
 if z and v.Class==z.Class:blendanchor(v.MarkAnchor,z.MarkAnchor)
B=dict(zip(mb.BaseCoverage.glyphs,mb.BaseArray.BaseRecord))
for n,v in zip(m.BaseCoverage.glyphs,m.BaseArray.BaseRecord):
 z=B.get(n)
 if z:
  for a,p in zip(v.BaseAnchor,z.BaseAnchor):blendanchor(a,p)
f['OS/2'].usWeightClass=500; f['OS/2'].fsSelection=(f['OS/2'].fsSelection&~32)|64; f['head'].macStyle=0
f['OS/2'].yStrikeoutSize=155;f['OS/2'].recalcAvgCharWidth(f)
f['head'].fontRevision=1.008
nm=f['name']; names={1:'Mathematical Sans Medium',2:'Regular',3:'TAPER.DESIGN:MathematicalSans-Medium:1.008',4:'Mathematical Sans Medium',5:'Version 1.008',6:'MathematicalSans-Medium',16:'Mathematical Sans',17:'Medium'}
for i,v in names.items():
 nm.removeNames(nameID=i);nm.setName(v,i,3,1,0x409);nm.setName(v,i,1,0,0)
apply_outline_corrections(f, "Medium")
out=args.output;out.parent.mkdir(parents=True,exist_ok=True);f.save(out)
with TTFont(out) as q:
 assert q.getBestCmap()==r.getBestCmap()
 assert q.getGlyphOrder()==r.getGlyphOrder()
 assert q['OS/2'].usWeightClass==500
 assert all(q['hmtx'][q.getBestCmap()[ord(c)]][0]==1200 for c in '0123456789')
 print('Verified',len(q.getBestCmap()),'codepoints',len(q.getGlyphOrder()),'glyphs',q['head'].yMin,q['head'].yMax)
 for n in q.getGlyphOrder():
  g=q['glyf'][n]
  if g.numberOfContours>0:
   assert g.endPtsOfContours[-1]==len(g.coordinates)-1
 print('Tables:',q.keys())
