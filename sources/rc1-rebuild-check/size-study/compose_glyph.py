from array import array
from copy import deepcopy

from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphComponent, GlyphCoordinates
from fontTools.ttLib.tables.ttProgram import Program

def compose(font, char, base_name, dx, dy):
    table = font["glyf"]
    name = font.getBestCmap()[ord(char)]
    accent_name = f'accent.{ord(char):04X}'
    base = table[name]
    base_count = table[base_name].numberOfContours
    if not 0 < base_count <= base.numberOfContours or accent_name in table:
        raise ValueError("unsupported contour structure")
    start = base.endPtsOfContours[base_count-1] + 1
    has_accent = base_count < base.numberOfContours

    accent = Glyph()
    accent.numberOfContours = base.numberOfContours - base_count
    accent.coordinates = GlyphCoordinates(base.coordinates[start:])
    accent.flags = array('B', base.flags[start:])
    accent.endPtsOfContours = [point - start for point in base.endPtsOfContours[base_count:]]
    accent.program = Program()
    accent.program.fromBytecode([])
    if has_accent:
        accent.recalcBounds(table)

    composite = Glyph()
    composite.numberOfContours = -1
    composite.components = []
    for component_name in ((base_name, accent_name) if has_accent else (base_name,)):
        component = GlyphComponent()
        component.glyphName = component_name
        component.x, component.y = (dx, dy) if component_name == base_name else (0, 0)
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
            composite_variations.append(TupleVariation(variation.axes, [(0, 0)] * len(composite.components) + phantoms))

    if has_accent:
        glyph_order = list(font.getGlyphOrder())
        table[accent_name] = accent
        font.setGlyphOrder([*glyph_order, accent_name])
        font['hmtx'][accent_name] = (0, accent.xMin)
        font['HVAR'].table.AdvWidthMap.mapping[accent_name] = 0xFFFFFFFF
        variations[accent_name] = accent_variations
    table[name] = composite
    variations[name] = composite_variations
    return base_count
