"""Recover sparse integer gvar coefficients from editable masters, using the
original support topology/IUP mask as a structural hint. Fall back whenever
source fit is not exact; never overwrite source changes with original deltas."""
import copy,json,sys
from pathlib import Path
import numpy as np
from ufoLib2 import Font
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.varLib.models import normalizeLocation,supportScalar
from fontTools.varLib.iup import iup_delta
from fontTools.misc.roundTools import otRound
src,out,masterroot,supportfile,report=sys.argv[1:6]
f=TTFont(src,recalcTimestamp=False)
supports=json.loads(Path(supportfile).read_text())
weights=list(range(200,701,50))
fonts=[Font.open(Path(masterroot)/f'MathematicalSans-{w}.ufoz',lazy=False) for w in weights]
locs=[normalizeLocation({'wght':w},{'wght':(200,400,700)}) for w in weights]
order=f.getGlyphOrder();assert all(u.glyphOrder[:len(order)]==order for u in fonts)
def key(axes):return tuple(sorted((k,tuple(v)) for k,v in axes.items()))
def arr(g):
 return np.asarray([list(c.transformation)[4:6] for c in g.components] if g.components else [(p.x,p.y) for c in g.contours for p in c.points],dtype=float).reshape(-1,2)
before=len(f.getTableData('gvar'))
q={'before_gvar':before,'recovered':[],'fallback':[],'unchanged':[]}
for n in order:
 ts=f['gvar'].variations[n];orig,control=f['glyf']._getCoordinatesAndControls(n,f['hmtx'].metrics)
 count=len(orig)-4
 if not count or not ts:q['unchanged'].append(n);continue
 master=np.array([arr(u[n]) for u in fonts]);default=np.array(orig[:-4],dtype=float)
 assert np.array_equal(master[weights.index(400)],default),(n,'default mismatch')
 # Group identical supports, preserving the union of explicit IUP points.
 ks={}
 for row in supports[n]:
  k=key(row['axes']);ks.setdefault(k,set()).update(i for i in row['touched'] if i<count)
 if not ks:q['fallback'].append(n);continue
 keys=list(ks);spec=[dict(k) for k in keys]
 mat=np.array([[supportScalar(l,s) for s in spec] for l in locs])
 if np.linalg.matrix_rank(mat)<len(keys):q['fallback'].append(n);continue
 target=master-default
 coefficients=np.linalg.lstsq(mat,target.reshape(len(weights),-1),rcond=None)[0].reshape(len(keys),count,2)
 # Existing explicit metric restoration is carried through exactly.
 phantom={}
 for t in ts:
  k=key(t.axes);v=phantom.setdefault(k,np.zeros((4,2),dtype=int))
  v+=np.array([x if x is not None else (0,0) for x in t.coordinates[-4:]],dtype=int)
 candidates=[];decoded=[]
 for k,s,d in zip(keys,spec,coefficients):
  mask=ks[k]
  p=phantom.pop(k,np.zeros((4,2),dtype=int))
  v=TupleVariation(s,[tuple(map(otRound,row)) if i in mask else None for i,row in enumerate(d)]+[tuple(map(int,row)) for row in p])
  exp=copy.deepcopy(v);exp.calcInferredDeltas(orig,control.endPts)
  decoded.append(np.array(exp.coordinates[:-4]))
  if any(row is not None and row!=(0,0) for row in v.coordinates):candidates.append(v)
 # Preserve any phantom-only supports omitted by the source outline model.
 for k,p in phantom.items():
  if np.any(p):candidates.append(TupleVariation(dict(k),[(0,0)]*count+[tuple(map(int,row)) for row in p]))
 # Tight fit: only accept a reconstruction that reproduces the UFO source
 # coordinates at all 11 weights (fractional rounding is tolerated at <0.02 units).
 pred=np.einsum('ws,spc->wpc',mat,np.array(decoded))
 err=float(np.max(np.abs(pred-target)))
 if err>0.02:q['fallback'].append({'glyph':n,'fit_error':err});continue
 f['gvar'].variations[n]=candidates;q['recovered'].append({'glyph':n,'fit_error':err})
f.save(out)
r=TTFont(out);q['after_gvar']=len(r.getTableData('gvar'))
Path(report).write_text(json.dumps(q,indent=2))
print('recovered',len(q['recovered']),'fallback',len(q['fallback']),'unchanged',len(q['unchanged']),'gvar',before,q['after_gvar'])
