"""Restore the RC1 metadata for the unchanged recovery glyph set and axis."""
import sys,json
from pathlib import Path
from fontTools.ttLib import TTFont
def axes(f):return [(a.axisTag,a.minValue,a.defaultValue,a.maxValue) for a in f['fvar'].axes]
f=TTFont(sys.argv[1],recalcTimestamp=False)
p=Path(sys.argv[2])
assert f.getGlyphOrder()==json.loads((p/'rc1-metrics.json').read_text())['glyph_order']
before=axes(f)
f.importXML(p/'metadata.ttx')
assert axes(f)==before
f.save(sys.argv[3])
