"""Recover explicit RC1 metrics and the four TrueType phantom deltas."""
import json,sys
from pathlib import Path
from fontTools.ttLib import TTFont
f=TTFont(sys.argv[1]); out=Path(sys.argv[2]);out.mkdir(exist_ok=True)
d={'glyph_order':f.getGlyphOrder(),'head_flags':f['head'].flags,'metrics':f['hmtx'].metrics,
'phantoms':{n:[{'axes':t.axes,'deltas':[list(v) if v is not None else [0,0] for v in t.coordinates[-4:]]} for t in f['gvar'].variations[n] if any(v is not None and v!=(0,0) for v in t.coordinates[-4:])] for n in f.getGlyphOrder()}}
(out/'rc1-metrics.json').write_text(json.dumps(d,separators=(',',':')))
f.saveXML(out/'HVAR.ttx',tables=['HVAR'])
f.saveXML(out/'layout.ttx',tables=['GDEF','GPOS','GSUB'])
f.saveXML(out/'metadata.ttx',tables=['name','fvar','STAT','avar','MVAR','meta','gasp','OS/2','hhea','post'])
