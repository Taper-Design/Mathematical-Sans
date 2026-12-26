"""Import the approved design preview's added glyphs into the editable UFO masters."""
import sys,json
from pathlib import Path
from collections import defaultdict
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.recordingPen import RecordingPointPen
from ufoLib2 import Font
base=TTFont(sys.argv[1]);preview=TTFont(sys.argv[2]);src=Path(sys.argv[3])
bo=base.getGlyphOrder();po=preview.getGlyphOrder();assert po[:len(bo)]==bo;added=po[len(bo):];assert len(added)==42
bcm=base.getBestCmap();pcm=preview.getBestCmap()
assert all(pcm[cp]==n for cp,n in bcm.items())
alias={cp:n for cp,n in pcm.items() if cp not in bcm and n in bo}
codes=defaultdict(list)
for cp,n in pcm.items():codes[n].append(cp)
manifest={'base_count':len(bo),'added':added,'aliases':{str(cp):n for cp,n in alias.items()},'peak_weights':[400,300,200,500,600,700],'overlap_glyphs':[n for n in added if preview['glyf'][n].flags[0]&0x40]}
(src/'latin-plus.json').write_text(json.dumps(manifest,indent=2))
report=[]
for w in range(200,701,50):
 ufopath=src/f'MathematicalSans-{w}.ufo';u=Font.open(ufopath,lazy=False);assert u.glyphOrder==bo
 i=instantiateVariableFont(preview,{'wght':w},optimize=False);glyf=i['glyf']
 for n in added:
  g=u.newGlyph(n);g.width=i['hmtx'][n][0];g.unicodes=codes[n];glyf[n].drawPoints(g.getPointPen(),glyf)
 for cp,n in alias.items():
  assert cp not in u[n].unicodes;u[n].unicodes=list(u[n].unicodes)+[cp]
 u.glyphOrder=po;u.save(ufopath,overwrite=True)
 r=Font.open(ufopath,lazy=False);assert r.glyphOrder==po
 for n in added:
  a=RecordingPointPen();b=RecordingPointPen();glyf[n].drawPoints(a,glyf);r[n].drawPoints(b)
  assert a.value==b.value and r[n].width==i['hmtx'][n][0] and r[n].unicodes==codes[n],(w,n)
 report.append({'weight':w,'glyphs':len(r.glyphOrder),'new_glyphs_verified':len(added),'encoded':sum(len(g.unicodes) for g in r)})
 print(w,len(r.glyphOrder),flush=True)
(src.parent/'qa'/'latin-plus-source-export.json').write_text(json.dumps(report,indent=2))
