"""Restore explicit RC1 metrics to an outline-only recovery build.
For unchanged RC1 glyph set only; not a general-purpose production build step.
"""
import json,sys
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.TupleVariation import TupleVariation
f=TTFont(sys.argv[1],recalcTimestamp=False); p=Path(sys.argv[2]);data=json.loads((p/'rc1-metrics.json').read_text())
assert f.getGlyphOrder()==data['glyph_order']
for n in f.getGlyphOrder():
    f['hmtx'][n]=tuple(data['metrics'][n])
    current=f['gvar'].variations[n]
    def key(axes): return tuple(sorted((k,tuple(v)) for k,v in axes.items()))
    indexed={}
    for t in current:
        t.coordinates[-4:]=[(0,0)]*4
        indexed[key(t.axes)]=t
    count=len(f['glyf']._getCoordinatesAndControls(n,f['hmtx'].metrics)[0])
    for r in data['phantoms'][n]:
        axes={k:tuple(v) for k,v in r['axes'].items()}
        t=indexed.get(key(axes))
        delta=[tuple(v) for v in r['deltas']]
        if t is None:
            t=TupleVariation(axes,[(0,0)]*(count-4)+delta)
            current.append(t);indexed[key(axes)]=t
        else:
            t.coordinates[-4:]=[tuple(x+y for x,y in zip(a,b)) for a,b in zip(t.coordinates[-4:],delta)]
f['head'].flags=data['head_flags']
f.importXML(p/'HVAR.ttx')
f.save(sys.argv[3])
