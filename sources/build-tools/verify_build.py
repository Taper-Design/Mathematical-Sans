import json, sys
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
import numpy as np
a,b=map(TTFont,sys.argv[1:3])
assert a.getGlyphOrder()==b.getGlyphOrder()
assert a.getBestCmap()==b.getBestCmap()
r={'glyphs':len(a.getGlyphOrder()),'codepoints':len(a.getBestCmap()),'glyph_order_equal':True,'cmap_equal':True,'reference_tables':sorted(a.keys()),'rebuilt_tables':sorted(b.keys()),'weights':[]}
for w in range(200,701,25):
    x,y=[instantiateVariableFont(f,{'wght':w}) for f in (a,b)]
    maxp=0; maxaw=0; maxlsb=0; topology=[]; nonzero=0; worst=''
    for n in a.getGlyphOrder():
        cx,ex,fx=x['glyf'][n].getCoordinates(x['glyf'])
        cy,ey,fy=y['glyf'][n].getCoordinates(y['glyf'])
        if len(cx)!=len(cy) or list(ex)!=list(ey) or [v&1 for v in fx]!=[v&1 for v in fy]:
            topology.append(n); continue
        p=float(np.max(np.abs(np.array(cx)-np.array(cy)))) if len(cx) else 0
        if p: nonzero+=1
        if p>maxp: maxp=p;worst=n
        ax,lx=x['hmtx'][n];ay,ly=y['hmtx'][n]
        maxaw=max(maxaw,abs(ax-ay));maxlsb=max(maxlsb,abs(lx-ly))
    data=dict(weight=w,point_delta_max=maxp,worst_glyph=worst,changed_glyphs=nonzero,advance_delta_max=maxaw,lsb_delta_max=maxlsb,topology_mismatch=topology)
    r['weights'].append(data)
    print(data,file=sys.stderr,flush=True)
json.dump(r,sys.stdout,indent=2)
