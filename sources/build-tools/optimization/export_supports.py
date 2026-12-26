"""Preserve original support topology and explicit IUP point masks (not deltas)."""
import json,sys
from fontTools.ttLib import TTFont
f=TTFont(sys.argv[1])
d={}
for n,ts in f['gvar'].variations.items():
 d[n]=[{'axes':t.axes,'touched':[i for i,v in enumerate(t.coordinates) if v is not None]} for t in ts]
open(sys.argv[2],'w').write(json.dumps(d,separators=(',',':')))
