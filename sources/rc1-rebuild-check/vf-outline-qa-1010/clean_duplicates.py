from array import array
from copy import deepcopy
import json
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates

out=Path(__file__).resolve().parent
font=TTFont(out/'Base-Variable.ttf')
changed={}
# Keep these glyphs byte-for-byte in geometry: the first cleanup changed
# a small-size raster boundary on them or on a dependent composite.
keep_for_raster = {'uni0040','o','uni03BF','C','circle.00A9','R','circle.00AE'}
for name in font.getGlyphOrder():
    if name in keep_for_raster:
        continue
    glyph=font['glyf'][name]
    if glyph.numberOfContours<=0 or not all(f&1 for f in glyph.flags):
        continue
    original=list(glyph.coordinates)
    if all(x!=y for x,y in zip(original,original[1:])) and all(
        original[first]!=original[end]
        for first,end in zip([0]+[e+1 for e in glyph.endPtsOfContours[:-1]],glyph.endPtsOfContours)
    ):
        continue
    variations=font['gvar'].variations.get(name,[])
    coords,controls=font['glyf']._getCoordinatesAndControls(name,font['hmtx'].metrics)
    expanded=[]
    for variation in variations:
        precise=deepcopy(variation)
        precise.calcInferredDeltas(coords,controls.endPts)
        expanded.append(precise.coordinates)

    def signature(i):
        return original[i],tuple(c[i] for c in expanded)

    groups,ends=[],[]
    start=0
    for end in glyph.endPtsOfContours:
        ring=[[start]]
        for i in range(start+1,end+1):
            if signature(i)==signature(ring[-1][0]):
                ring[-1].append(i)
            else:
                ring.append([i])
        if len(ring)>1 and signature(ring[-1][0])==signature(start):
            ring[0].extend(ring.pop())
        groups.extend(ring if len(ring)>=3 else [[i] for i in range(start,end+1)])
        ends.append(len(groups)-1)
        start=end+1
    if len(groups)==len(original):
        continue
    kept=[g[0] for g in groups]
    new_coords=GlyphCoordinates([coords[i] for i in kept]+list(coords[-4:]))
    new_variations=[]
    for variation,exact in zip(variations,expanded):
        new=deepcopy(variation)
        new.coordinates=[
            next((variation.coordinates[i] for i in group if variation.coordinates[i] is not None),None)
            for group in groups
        ]+variation.coordinates[-4:]
        test=deepcopy(new)
        test.calcInferredDeltas(new_coords,ends)
        expected=[exact[i] for i in kept]+exact[-4:]
        assert test.coordinates==expected,name
        new_variations.append(new)
    glyph.coordinates=GlyphCoordinates([original[i] for i in kept])
    glyph.flags=array('B',[glyph.flags[i] for i in kept])
    glyph.endPtsOfContours=ends
    font['gvar'].variations[name]=new_variations
    changed[name]=len(original)-len(groups)

font.save(out/'MathematicalSans[wght].ttf')
(out/'Cleanup.json').write_text(json.dumps(changed,indent=2)+'\n')
print(len(changed), 'glyphs;',sum(changed.values()),'redundant points removed')
