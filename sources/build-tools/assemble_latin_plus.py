"""Compile the new editable Latin Plus UFO glyphs onto the reproducibly built base.
The six peak masters define the appended variation model; five additional UFOs
are checked as derived nodes. No binary glyph delta sidecar is used."""
import json,sys
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.varLib.models import VariationModel
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.ttGlyphPen import TTGlyphPointPen
from fontTools.misc.roundTools import otRound
from ufoLib2 import Font
base,source,dst,report=sys.argv[1:5];src=Path(source)
m=json.loads((src/'latin-plus.json').read_text());weights=m['peak_weights'];added=m['added'];aliases={int(cp):n for cp,n in m['aliases'].items()}
f=TTFont(base,recalcTimestamp=False);order=list(f.getGlyphOrder());cmap=dict(f.getBestCmap());_=f['gvar'];_=f['HVAR']
assert len(order)==m['base_count'] and not set(added)&set(order)
ufos={w:Font.open(src/f'MathematicalSans-{w}.ufoz',lazy=False) for w in range(200,701,50)}
assert all(u.glyphOrder==order+added for u in ufos.values())
model=VariationModel([{}, {'wght':-.5},{'wght':-1},{'wght':.33331298828125},{'wght':.66668701171875},{'wght':1}],axisOrder=['wght'])
assert weights==[400,300,200,500,600,700]
newcmap={}
for n in added:
 gs=[];widths=[];unis=[]
 for w in weights:
  u=ufos[w][n];p=TTGlyphPointPen(None);u.drawPoints(p);g=p.glyph();g.recalcBounds(None)
  if n in m['overlap_glyphs']:g.flags[0]|=0x40
  gs.append(g);widths.append(u.width);unis.append(list(u.unicodes))
 assert all(v==widths[0] for v in widths) and all(v==unis[0] for v in unis),n
 aw=otRound(widths[0]);g=gs[0]
 assert all(list(g.flags)==list(o.flags) and g.endPtsOfContours==o.endPtsOfContours for o in gs),n
 points=[GlyphCoordinates(list(o.coordinates)+[(0,0),(aw,0),(0,0),(0,0)]) for o in gs]
 deltas=model.getDeltas(points,round=lambda a:a)
 f['glyf'][n]=g;f['hmtx'][n]=(aw,g.xMin)
 f['gvar'].variations[n]=[TupleVariation(s,[(otRound(x),otRound(y)) for x,y in d]) for s,d in zip(model.supports[1:],deltas[1:]) if any(x or y for x,y in d)]
 f['HVAR'].table.AdvWidthMap.mapping[n]=f['HVAR'].table.AdvWidthMap.mapping['.notdef']
 for cp in unis[0]:
  assert cp not in cmap and cp not in newcmap;newcmap[cp]=n
f.setGlyphOrder(order+added);f['maxp'].numGlyphs=len(order)+len(added)
for cp,n in aliases.items():
 assert cp not in cmap and all(cp in u[n].unicodes for u in ufos.values());newcmap[cp]=n
for t in f['cmap'].tables:
 if t.isUnicode() and t.format in (4,12):t.cmap.update(newcmap)
f.save(dst)
r=TTFont(dst);checks=[]
for w,u in ufos.items():
 v=instantiateVariableFont(r,{'wght':w},optimize=False);err=0
 for n in added:
  ug=u[n];p=TTGlyphPointPen(None);ug.drawPoints(p);g=p.glyph(round=lambda x:x)
  vg=v['glyf'][n];assert g.endPtsOfContours==vg.endPtsOfContours and len(g.coordinates)==len(vg.coordinates),n
  err=max(err,max(abs(a-b) for pt,ref in zip(vg.coordinates,g.coordinates) for a,b in zip(pt,ref)))
  assert ug.width==v['hmtx'][n][0] and set(ug.unicodes)=={cp for cp,gn in newcmap.items() if gn==n},(w,n)
 assert err<=1.1,(w,err)
 checks.append({'weight':w,'max_point_error':err,'glyphs_checked':len(added)})
Path(report).write_text(json.dumps({'added_glyphs':len(added),'added_characters':len(newcmap),'masters':checks,'variation_deltas_from_UFO':True},indent=2))
