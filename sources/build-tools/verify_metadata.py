"""Compare all tables, names/axes/instances and head fields."""
import json,sys
from fontTools.ttLib import TTFont
a,b=map(TTFont,sys.argv[1:3])
tags=a.keys()[1:]
r={'tables':{t:t in b and a.getTableData(t)==b.getTableData(t) for t in tags},
   'missing_tables':list(set(a.keys())-set(b.keys())),
   'head_differences':{k:[v,getattr(b['head'],k,None)] for k,v in vars(a['head']).items() if v!=getattr(b['head'],k,None)},
   'weights':[[x.axisTag,x.minValue,x.defaultValue,x.maxValue] for x in b['fvar'].axes],
   'named_instances':[{'name':b['name'].getDebugName(x.subfamilyNameID),'coordinates':x.coordinates} for x in b['fvar'].instances],
   'glyph_count':len(b.getGlyphOrder()),'codepoint_count':len(b.getBestCmap()),'units_per_em':b['head'].unitsPerEm}
assert not r['missing_tables']
assert {t for t,v in r['tables'].items() if not v}=={'head','loca','glyf','gvar'}
assert set(r['head_differences'])<= {'checkSumAdjustment','created','modified'}
print(json.dumps(r,indent=2))
