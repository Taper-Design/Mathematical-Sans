import json
from pathlib import Path
from PIL import ImageFont
from fontTools.ttLib import TTFont

out=Path(__file__).resolve().parent
paths=[out/'Base-Variable.ttf',out/'MathematicalSans[wght].ttf']
old,new=map(TTFont,paths)
assert old.getBestCmap()==new.getBestCmap()
assert old['hmtx'].metrics==new['hmtx'].metrics
assert old.getGlyphOrder()==new.getGlyphOrder()
for tag in ('HVAR','MVAR','GPOS','GDEF','GSUB','fvar','STAT','name'):
    assert old.reader[tag]==new.reader[tag],tag
results=[]
for weight in (200,300,400,500,580,600,700):
    for size in (12,16,60):
        a,b=[ImageFont.truetype(str(path),size,layout_engine=ImageFont.Layout.BASIC) for path in paths]
        a.set_variation_by_axes([weight])
        b.set_variation_by_axes([weight])
        diffs=[]
        for cp in old.getBestCmap():
            c=chr(cp)
            left,lo=a.getmask2(c,mode='L')
            right,ro=b.getmask2(c,mode='L')
            if (left.size,lo,bytes(left))!=(right.size,ro,bytes(right)):
                diffs.append(f'U+{cp:04X}')
        results.append({'weight':weight,'pixels':size,'different_glyphs':diffs})
(out/'Raster-QA.json').write_text(json.dumps(results,indent=2)+'\n')
print(len(results), 'settings;',sum(len(r['different_glyphs']) for r in results),'raster differences')
assert all(not r['different_glyphs'] for r in results)
