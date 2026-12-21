from pathlib import Path
from copy import deepcopy
import sys

from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphComponent

out = Path(__file__).resolve().parent
source = out.parent / 'composite-O-grave-acute-macron' / 'MathematicalSans[wght].ttf'
masters = [TTFont(p) for p in sorted((out.parents[1] / 'release-1009-public/upload/fonts').glob('*.ttf'))]
assert len(masters) == 5
with TTFont(source, recalcTimestamp=False) as font:
    table = font['glyf']
    mapping = font.getBestCmap()
    for char in sys.argv[1] if len(sys.argv)>1 else '₈₆₉':
        name = mapping[ord(char)]
        info = []
        for master in masters:
            components = master['glyf'][master.getBestCmap()[ord(char)]].components
            assert len(components) == 1
            info.append(components[0].getComponentInfo())
        assert len(set(info)) == 1
        base, (xx, xy, yx, yy, dx, dy) = info[0]
        assert (xx, xy, yx, yy) == (1, 0, 0, 1) and base in table
        coords, controls = table._getCoordinatesAndControls(name, font['hmtx'].metrics)
        inherited = []
        for var in font['gvar'].variations[name]:
            expanded = deepcopy(var)
            expanded.calcInferredDeltas(coords, controls.endPts)
            phantoms = expanded.coordinates[-4:]
            assert all(x == int(x) for pair in phantoms for x in pair)
            if any(pair != (0, 0) for pair in phantoms):
                inherited.append(TupleVariation(var.axes, [(0, 0)] + phantoms))
        component = GlyphComponent()
        component.glyphName, component.x, component.y, component.flags = base, dx, dy, 0x04
        glyph = Glyph()
        glyph.numberOfContours = -1
        glyph.components = [component]
        table[name] = glyph
        font['gvar'].variations[name] = inherited
        print(char,base,dx,dy)
    target = out / source.name
    font.save(target)
print(source.stat().st_size,target.stat().st_size)
