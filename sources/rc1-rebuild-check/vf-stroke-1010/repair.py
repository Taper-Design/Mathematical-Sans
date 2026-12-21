from copy import deepcopy
from pathlib import Path
import numpy as np
from fontTools import subset, varLib
from fontTools.designspaceLib import AxisDescriptor, DesignSpaceDocument, SourceDescriptor
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from geometry import ROOT, WEIGHTS, OutlinePen, write_outlines
from remove_spurs import first_crossing, remove_spurs, FRACTIONS

OUT=Path(__file__).resolve().parent
NAME='uni0127'
# Match stem feet, the ends of the stroke, and the shoulder junction.
LANDMARKS=(
 (78,27,28,66,67,68,69,70,71,72,73,74,75,76,77),
 (78,27,28,66,67,68,69,70,71,72,73,74,75,76,77),
 (80,29,30,68,69,70,71,72,73,74,75,76,77,78,79),
 (0,29,30,67,68,69,70,71,72,73,74,75,76,77,78),
 (3,16,17,48,49,50,51,52,53,54,55,56,0,1,2),
)

def fit_outlines(masters):
    outlines=[[] for _ in masters]
    rings=[np.asarray(list(f['glyf'][NAME].coordinates)) for f in masters]
    for index in range(len(LANDMARKS[0])):
        runs=[]
        for points,marks in zip(rings,LANDMARKS):
            start,stop=marks[index],marks[(index+1)%len(marks)]
            run=points[start:stop+1] if start<stop else np.vstack((points[start:],points[:stop+1]))
            run=run[np.r_[True,np.any(np.diff(run,axis=0)!=0,axis=1)]]
            t=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(run,axis=0),axis=1))]
            runs.append((run,t/t[-1]))
        locations=np.unique(np.concatenate([t[:-1] for _,t in runs]))
        for outline,(points,t) in zip(outlines,runs):
            outline.extend(np.floor(np.column_stack([np.interp(locations,t,points[:,axis])
                                                     for axis in (0,1)])+.5).astype(np.int64))
    return [[np.asarray(ring)] for ring in outlines]

masters=[TTFont(ROOT/f'MathematicalSans-{style}.ttf') for style in WEIGHTS]
outlines, removed=remove_spurs(fit_outlines(masters),tolerance=8)
print('Removed matched vertices:',removed,flush=True)
write_outlines(masters,NAME,outlines)
ds=DesignSpaceDocument()
axis=AxisDescriptor()
axis.name,axis.tag,axis.minimum,axis.default,axis.maximum='Weight','wght',200,400,700
ds.addAxis(axis)
for (style,weight),font in zip(WEIGHTS.items(),masters):
    for table in ('GSUB','GPOS','GDEF','kern','meta','DSIG'):
        if table in font:
            del font[table]
    options=subset.Options()
    options.hinting=False
    options.glyph_names=True
    sub=subset.Subsetter(options=options)
    sub.populate(text='ħ')
    sub.subset(font)
    source=SourceDescriptor()
    source.name,source.font,source.location=style,font,{'Weight':weight}
    ds.addSource(source)
donor,_,_=varLib.build(ds,optimize=False)
old_path=OUT/'Base-Variable.ttf'
font=TTFont(old_path)
font['glyf'][NAME]=deepcopy(donor['glyf'][NAME])
font['gvar'].variations[NAME]=deepcopy(donor['gvar'].variations[NAME])
font['hmtx'][NAME]=donor['hmtx'][NAME]
path=OUT/'MathematicalVariableStudy.ttf'
font.save(path)
font=TTFont(path)
weights=sorted({580,600,625}|{200}|{lo+(hi-lo)*t for lo,hi in zip(WEIGHTS.values(),list(WEIGHTS.values())[1:]) for t in FRACTIONS})
for weight in weights:
    glyph_set=font.getGlyphSet(location={'wght':weight})
    pen=OutlinePen(glyph_set)
    glyph_set[NAME].draw(pen)
    rings=[np.floor(np.asarray(r)*256+.5).astype(np.int64) for r in pen.rings]
    assert first_crossing(rings) is None,weight
print(len(weights),'tested weights')
