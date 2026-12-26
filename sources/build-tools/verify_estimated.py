"""Validate all non-target glyphs and shaping-related tables unchanged; at 21
weights compare corrected contour coordinates with exact reversal of original."""
import sys,json,hashlib
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.ttGlyphPen import TTGlyphPointPen
from fontTools.pens.pointPen import ReverseContourPointPen
from fontTools.pens.areaPen import AreaPen
from PIL import ImageFont,Image,ImageDraw,ImageChops
before,after,report=sys.argv[1:4]
a=TTFont(before);b=TTFont(after);target='uni212E'
order=a.getGlyphOrder();assert order==b.getGlyphOrder();assert a.getBestCmap()==b.getBestCmap()
for n in order:
 assert a['hmtx'][n]==b['hmtx'][n]
 if n!=target:
  assert a['glyf'][n].compile(a['glyf'])==b['glyf'][n].compile(b['glyf']),n
  assert a['gvar'].variations[n]==b['gvar'].variations[n],n
tables={t:a.getTableData(t)==b.getTableData(t) for t in ('GDEF','GPOS','GSUB','HVAR','hmtx','cmap','MVAR','STAT','avar','fvar','OS/2','hhea','post','prep','gasp')}
assert all(tables.values()),tables
results=[];rasters=0;maxrasterdelta=0
def raster(path,w,size):
 font=ImageFont.truetype(path,size);font.set_variation_by_axes([w])
 im=Image.new('L',(size*3,size*3));ImageDraw.Draw(im).text((size,size),'℮',font=font,fill=255)
 return im
for w in range(200,701,25):
 x=instantiateVariableFont(a,{'wght':w},optimize=False);y=instantiateVariableFont(b,{'wght':w},optimize=False)
 g=x['glyf'][target];h=y['glyf'][target]
 p=TTGlyphPointPen(None);g.drawPoints(ReverseContourPointPen(p),x['glyf']);r=p.glyph(round=lambda c:c)
 assert r.endPtsOfContours==h.endPtsOfContours and len(r.coordinates)==len(h.coordinates)
 err=max(abs(a-b) for pt,ref in zip(r.coordinates,h.coordinates) for a,b in zip(pt,ref))
 assert err==0,(w,err)
 assert all(i&1==j&1 for i,j in zip(r.flags,h.flags))
 assert x['hmtx'][target]==y['hmtx'][target]
 # Signed area changes sign, not magnitude. Fill geometry is unchanged.
 pa=AreaPen(None);pb=AreaPen(None);g.draw(pa,x['glyf']);h.draw(pb,y['glyf'])
 assert abs(pa.value+pb.value)<1e-6,(w,pa.value,pb.value)
 assert pa.value*pb.value<0
 results.append({'weight':w,'point_error_reversed':err,'area_before':pa.value,'area_after':pb.value})
 for size in (12,16,24,48,96):
  d=ImageChops.difference(raster(before,w,size),raster(after,w,size))
  maxrasterdelta=max(maxrasterdelta,d.getextrema()[1]);rasters+=1
Path(report).write_text(json.dumps({'unchanged_glyphs':len(order)-1,'tables_byte_identical':tables,'weights':results,'raster_comparisons':rasters,'maximum_raster_pixel_difference':maxrasterdelta},indent=2))
print('21 weights, exact reversed points; unchanged glyphs',len(order)-1,'maximum raster delta',maxrasterdelta)
