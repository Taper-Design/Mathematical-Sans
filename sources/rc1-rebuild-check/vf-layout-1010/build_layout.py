from copy import deepcopy
from pathlib import Path
from fontTools import varLib
from fontTools.designspaceLib import AxisDescriptor, DesignSpaceDocument, SourceDescriptor
from fontTools.ttLib import TTFont

OUT = Path(__file__).resolve().parent
ROOT = OUT.parent/'release-1009-public/upload/fonts'
WEIGHTS = dict(ExtraLight=200, Light=300, Regular=400, Medium=500, Bold=700)

ds=DesignSpaceDocument()
axis=AxisDescriptor()
axis.name,axis.tag,axis.minimum,axis.default,axis.maximum='Weight','wght',200,400,700
ds.addAxis(axis)
for style,weight in WEIGHTS.items():
    font=TTFont(ROOT/f'MathematicalSans-{style}.ttf')
    source=SourceDescriptor()
    source.name,source.font,source.location=style,font,{'Weight':weight}
    ds.addSource(source)
layout,_,_=varLib.build(ds,exclude=['MVAR','HVAR','VVAR','gvar','cvar','CFF2','COLR'])
font=TTFont(OUT/'Base-Variable.ttf')
font.ensureDecompiled()
for tag in ('GDEF','GPOS','GSUB'):
    font[tag]=layout[tag]
font['meta']=deepcopy(ds.sources[2].font['meta'])

# The original ccmp rule uses this unencoded dotless ogonek alternate.
# Its component offsets and advance follow the encoded dotted form.
base='uni012F'
alt='uni012F.dotless'
glyph=deepcopy(font['glyf'][base])
assert glyph.isComposite() and glyph.components[0].glyphName=='i'
glyph.components[0].glyphName='dotlessi.proto'
order=list(font.getGlyphOrder())
assert alt not in order
font['glyf'][alt]=glyph
required=set(order+[alt])
layout_order=[name for name in layout.getGlyphOrder() if name in required]
assert set(layout_order)==required
font.setGlyphOrder(layout_order)
font['hmtx'][alt]=font['hmtx'][base]
font['gvar'].variations[alt]=deepcopy(font['gvar'].variations[base])
for attr in ('AdvWidthMap','LsbMap','RsbMap'):
    mapping=getattr(font['HVAR'].table,attr)
    if mapping is not None:
        mapping.mapping[alt]=mapping.mapping[base]

# Layout tables must refer only to glyphs available in the finished variable font.
font.save(OUT/'MathematicalVariableStudy.ttf')
