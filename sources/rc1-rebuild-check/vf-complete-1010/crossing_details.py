from pathlib import Path
p=Path(__file__).with_name('build.py')
ns={'__file__':str(p.resolve())}
exec(p.read_text().split('\nmasters = ')[0],ns)
from fontTools.ttLib import TTFont
import numpy as np
ms=[TTFont(ns['ROOT']/f'MathematicalSans-{style}.ttf') for style in ns['WEIGHTS']]
def hits(rings):
 a=np.concatenate(rings);b=np.concatenate([np.roll(r,-1,axis=0) for r in rings])
 def side(u,v,p):
  v,p=v-u,p-u
  return v[...,0]*p[...,1]-v[...,1]*p[...,0]
 for i in range(len(a)):
  j=np.arange(i+1,len(a))
  j=j[(np.maximum(a[j],b[j])>=np.minimum(a[i],b[i])).all(axis=1)&(np.minimum(a[j],b[j])<=np.maximum(a[i],b[i])).all(axis=1)]
  for k in j[(side(a[i],b[i],a[j])*side(a[i],b[i],b[j])<0)&(side(a[j],b[j],a[i])*side(a[j],b[j],b[i])<0)]:
   print(i,int(k),a[i],b[i],a[k],b[k])
for c,lo,hi,t in [('ð',0,1,.5),('ħ',3,4,.5),('Œ',2,3,.75),('ǥ',3,4,.5),('ϗ',3,4,.75),('ϗ',4,4,0),('∂',3,4,.75)]:
 print(c,lo,hi,t,flush=True)
 outlines=ns['aligned_outlines'](ms,ms[0].getBestCmap()[ord(c)],fill=True)
 hits([np.floor(a+(b-a)*t+.5).astype('int64') for a,b in zip(outlines[lo],outlines[hi])])
