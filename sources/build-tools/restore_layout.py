"""Restore original RC1 OpenType layout to the unchanged glyph order."""
import sys,json
from pathlib import Path
from fontTools.ttLib import TTFont
font=TTFont(sys.argv[1],recalcTimestamp=False)
p=Path(sys.argv[2])
assert font.getGlyphOrder()==json.loads((p/'rc1-metrics.json').read_text())['glyph_order']
font.importXML(p/'layout.ttx')
font.save(sys.argv[3])
