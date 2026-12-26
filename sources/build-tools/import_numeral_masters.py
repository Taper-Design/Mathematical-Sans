"""Import only the approved alternate component sources into recovered UFOs."""
import sys
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.recordingPen import RecordingPointPen
from ufoLib2 import Font
approved=TTFont(sys.argv[1]);root=Path(sys.argv[2]);names=[approved.getBestCmap()[i]+'.pnum' for i in range(48,58)]
for w in range(200,701,50):
  p=root/f'MathematicalSans-{w}.ufo'
  u=Font.open(p,lazy=False)
  inst=instantiateVariableFont(approved,{'wght':w})
  order=list(u.glyphOrder)
  for n in names:
   assert n not in u
   g=u.newGlyph(n);g.width=inst['hmtx'][n][0];inst['glyf'][n].drawPoints(g.getPointPen(),inst['glyf'])
  u.glyphOrder=order+names
  u.save(p,overwrite=True)
  # Reopen and compare exact source geometry, component offsets, and advance.
  v=Font.open(p,lazy=False)
  for n in names:
   a,b=RecordingPointPen(),RecordingPointPen()
   v[n].drawPoints(a);inst['glyf'][n].drawPoints(b,inst['glyf'])
   assert a.value==b.value and v[n].width==inst['hmtx'][n][0],(w,n)
  print(w,len(v.glyphOrder),'verified')
