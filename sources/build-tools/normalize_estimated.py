"""Reverse both estimated-sign contours in every UFO, preserving coordinates."""
import sys,json
from pathlib import Path
from ufoLib2 import Font
from fontTools.pens.recordingPen import RecordingPointPen
from fontTools.pens.pointPen import ReverseContourPointPen
src=Path(sys.argv[1]);report=[]
for w in range(200,701,50):
 path=src/f'MathematicalSans-{w}.ufo';f=Font.open(path,lazy=False);g=f['uni212E']
 assert g.unicodes==[0x212e] and len(g.contours)==2 and not g.components
 old=RecordingPointPen();g.drawPoints(old)
 raw=sorted((p.x,p.y) for c in g.contours for p in c.points)
 width=g.width
 g.clearContours();old.replay(ReverseContourPointPen(g.getPointPen()))
 assert raw==sorted((p.x,p.y) for c in g.contours for p in c.points) and g.width==width
 new=RecordingPointPen();g.drawPoints(new);r=RecordingPointPen();new.replay(ReverseContourPointPen(r))
 assert r.value==old.value,(w,'roundtrip')
 f.save(path,overwrite=True)
 report.append({'weight':w,'point_count':len(raw),'coordinates_preserved':True,'width_preserved':True,'both_contours_reversed':True})
 print(w,'verified',flush=True)
(src.parent/'qa'/'estimated-source-normalization.json').write_text(json.dumps(report,indent=2))
