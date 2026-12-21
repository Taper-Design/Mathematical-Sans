from copy import deepcopy
from pathlib import Path
from fontTools.ttLib import TTFont

def preserve_base(path, base_path):
    with TTFont(path) as font, TTFont(base_path) as base:
        axes = lambda f: [(a.axisTag,a.minValue,a.defaultValue,a.maxValue) for a in f['fvar'].axes]
        assert axes(font) == axes(base)
        assert set(base.getBestCmap().items()) <= set(font.getBestCmap().items())
        for name in base.getGlyphOrder():
            # Both builds use static, expanded contours with identical glyph names.
            glyph = base['glyf'][name]
            if glyph.isComposite():
                assert all(c.glyphName in base.getGlyphOrder() for c in glyph.components)
            font['glyf'][name] = deepcopy(glyph)
            font['hmtx'][name] = base['hmtx'][name]
            font['gvar'].variations[name] = deepcopy(base['gvar'].variations.get(name, []))
        font.save(path)

if __name__ == '__main__':
    out=Path(__file__).resolve().parent
    preserve_base(out/'MathematicalVariableStudy.ttf',out/'Base-Variable.ttf')
