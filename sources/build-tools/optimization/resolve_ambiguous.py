"""Retain original variation records for rank-deficient support systems.
Use these editable supplemental records only while their UFO source geometry
and advances match the captured masters; reject rather than silently discard edits.
"""
import json,sys,hashlib
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.pens.recordingPen import RecordingPointPen
from ufoLib2 import Font
def fingerprints(root,names):
 u=[Font.open(Path(root)/f'MathematicalSans-{w}.ufoz',lazy=False) for w in range(200,701,50)]
 manifest=Path(root)/'latin-plus.json'
 aliases=json.loads(manifest.read_text())['aliases'] if manifest.exists() else {}
 ret={}
 for n in names:
  data=[]
  for f in u:
   g=f[n];p=RecordingPointPen();g.drawPoints(p)
   data.append([p.value,g.width,[cp for cp in g.unicodes if aliases.get(str(cp))!=n]])
  ret[n]=hashlib.sha256(json.dumps(data,separators=(',',':')).encode()).hexdigest()
 return ret
mode=sys.argv[1]
if mode=='export':
 reference,root,report,out=sys.argv[2:6]
 f=TTFont(reference)
 r=json.loads(Path(report).read_text())
 names=[n for n in r['fallback'] if isinstance(n,str)]
 assert len(names)==len(r['fallback'])
 hashes=fingerprints(root,names)
 data={n:{'source_sha256':hashes[n],'tuples':[{'axes':t.axes,'coordinates':t.coordinates} for t in f['gvar'].variations[n]]} for n in names}
 Path(out).write_text(json.dumps(data,separators=(',',':')))
elif mode=='apply':
 source,target,root,sidecar,report=sys.argv[2:7]
 data=json.loads(Path(sidecar).read_text());f=TTFont(source,recalcTimestamp=False)
 hashes=fingerprints(root,list(data))
 for n,d in data.items():
  assert d['source_sha256']==hashes[n],(n,'source changed; supplemental variation data must be regenerated')
  coords,controls=f['glyf']._getCoordinatesAndControls(n,f['hmtx'].metrics)
  values=[]
  for t in d['tuples']:
   assert len(t['coordinates'])==len(coords),(n,'point topology changed')
   values.append(TupleVariation({k:tuple(v) for k,v in t['axes'].items()},[tuple(v) if v is not None else None for v in t['coordinates']]))
  f['gvar'].variations[n]=values
 f.save(target)
 r=TTFont(target)
 Path(report).write_text(json.dumps({'resolved_glyphs':len(data),'gvar_bytes':len(r.getTableData('gvar')),'font_bytes':Path(target).stat().st_size},indent=2))
else:raise ValueError(mode)
