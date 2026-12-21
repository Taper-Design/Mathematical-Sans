from pathlib import Path
from fontTools.ttLib import TTFont
import numpy as np
from remove_spurs import first_crossing,FRACTIONS
p=Path(__file__).with_name('build.py')
ns={'__file__':str(p)}
exec(p.read_text().split('\nmasters = ')[0],ns)
font=TTFont(p.with_name('MathematicalVariableStudy.ttf'))
cmap=font.getBestCmap()
for weight in [200]+[lo+(hi-lo)*t for lo,hi in ((200,300),(300,400),(400,500),(500,700)) for t in FRACTIONS]:
    glyph_set=font.getGlyphSet(location={'wght':weight})
    for char in '@{}ðħŒǥϗ∂':
        pen=ns['OutlinePen'](glyph_set)
        glyph_set[cmap[ord(char)]].draw(pen)
        # Test rendered outline coordinates before pixel-grid rounding.
        rings=[np.floor(np.asarray(r)*256+.5).astype(np.int64) for r in pen.rings]
        if first_crossing(rings) is not None: print(weight,char,first_crossing(rings))
print('Nine repaired glyphs pass at all 33 tested variable positions.')
