from pathlib import Path
p=Path(__file__).with_name('build.py')
ns={'__file__':str(p.resolve())}
exec(p.read_text().split('\nmasters = ')[0],ns)
from fontTools.ttLib import TTFont
import numpy as np
masters=[TTFont(ns['ROOT']/f'MathematicalSans-{style}.ttf') for style in ns['WEIGHTS']]
for char in '@{}ðħŒǥϗ∂':
    name=masters[0].getBestCmap()[ord(char)]
    for mode in ('raw','filled','landmark'):
        if mode=='landmark' and char not in '{}': continue
        try:
            outline=ns['brace_outlines'](masters,name) if mode=='landmark' else ns['aligned_outlines'](masters,name,fill=mode=='filled')
        except (ValueError,AssertionError) as e:
            print(char,mode,type(e).__name__,str(e),flush=True)
            continue
        hits=[str(w) for w,r in zip(ns['WEIGHTS'].values(),outline) if ns['crossing'](r)]
        for (lo,hi), (a,b) in zip(zip((200,300,400,500),(300,400,500,700)), zip(outline,outline[1:])):
            for t in (.25,.5,.75):
                if ns['crossing']([np.floor(x+(y-x)*t+.5).astype('int64') for x,y in zip(a,b)]):
                    hits.append(str(lo+(hi-lo)*t))
        print(char,mode,hits,flush=True)
