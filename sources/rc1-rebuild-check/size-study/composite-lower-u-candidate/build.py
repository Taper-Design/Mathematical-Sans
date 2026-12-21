from array import array
from copy import deepcopy
from pathlib import Path

from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphComponent, GlyphCoordinates
from fontTools.ttLib.tables.ttProgram import Program

out = Path(__file__).resolve().parent
source = out.parent / 'composite-U-doubleacute-caron-candidate' / 'MathematicalSans[wght].ttf'
font = TTFont(source, recalcTimestamp=False)
table = font['glyf']
def compose(char):
    name = font.getBestCmap()[ord(char)]
    accent_name = f'accent.{ord(char):04X}'
    base = table[name]
    assert base.numberOfContours > 1 and accent_name not in table
    start = base.endPtsOfContours[0] + 1

    accent = Glyph()
    accent.numberOfContours = base.numberOfContours - 1
    accent.coordinates = GlyphCoordinates(base.coordinates[start:])
    accent.flags = array('B', base.flags[start:])
    accent.endPtsOfContours = [point - start for point in base.endPtsOfContours[1:]]
    accent.program = Program()
    accent.program.fromBytecode([])
    accent.recalcBounds(table)

    composite = Glyph()
    composite.numberOfContours = -1
    composite.components = []
    for component_name in ('u', accent_name):
        component = GlyphComponent()
        component.glyphName = component_name
        component.x = component.y = 0
        component.flags = 0x04
        composite.components.append(component)

    variations = font['gvar'].variations
    coordinates, controls = table._getCoordinatesAndControls(name, font['hmtx'].metrics)
    accent_variations, composite_variations = [], []
    for variation in variations[name]:
        accent_variations.append(TupleVariation(variation.axes, variation.coordinates[start:-4] + [(0, 0)] * 4))
        expanded = deepcopy(variation)
        expanded.calcInferredDeltas(coordinates, controls.endPts)
        phantoms = expanded.coordinates[-4:]
        assert all(value == int(value) for point in phantoms for value in point)
        if any(point != (0, 0) for point in phantoms):
            composite_variations.append(TupleVariation(variation.axes, [(0, 0)] * 2 + phantoms))

    glyph_order = list(font.getGlyphOrder())
    table[accent_name] = accent
    table[name] = composite
    font.setGlyphOrder([*glyph_order, accent_name])
    font['hmtx'][accent_name] = (0, accent.xMin)
    font['HVAR'].table.AdvWidthMap.mapping[accent_name] = 0xFFFFFFFF
    variations[accent_name] = accent_variations
    variations[name] = composite_variations

import sys
for char in (sys.argv[1] if len(sys.argv) > 1 else 'ũůüŭűǔûúùū'):
    compose(char)
target = out / source.name
font.save(target)
print(source.stat().st_size, target.stat().st_size)
