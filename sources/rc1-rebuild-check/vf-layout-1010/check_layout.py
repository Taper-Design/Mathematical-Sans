import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.misc.roundTools import otRound

OUT=Path(__file__).resolve().parent
ROOT=OUT.parent/'release-1009-public/upload/fonts'
WEIGHTS=dict(ExtraLight=200,Light=300,Regular=400,Medium=500,Bold=700)
path=OUT/'MathematicalVariableStudy.ttf'
font=TTFont(path)
base=TTFont(OUT/'Base-Variable.ttf')
assert font.getBestCmap()==base.getBestCmap() and len(font.getBestCmap())==506
assert set(font.getGlyphOrder())-set(base.getGlyphOrder())=={'uni012F.dotless'}
for name in base.getGlyphOrder():
    assert font['hmtx'][name]==base['hmtx'][name],name
    assert font['glyf'][name].getCoordinates(font['glyf'])==base['glyf'][name].getCoordinates(base['glyf']),name
    assert font['gvar'].variations.get(name,[])==base['gvar'].variations.get(name,[]),name
assert font['meta'].data=={'dlng':'Latn,Grek','slng':'Latn,Grek'}

def lookup(f,feature_tag):
    gpos=f['GPOS'].table
    r=next(r for r in gpos.FeatureList.FeatureRecord if r.FeatureTag==feature_tag)
    i,=r.Feature.LookupListIndex
    table,=gpos.LookupList.Lookup[i].SubTable
    return table

def pairs(f):
    table=lookup(f,'kern')
    assert table.Format==1
    return {(name,r.SecondGlyph):r.Value1.XAdvance
            for name,ps in zip(table.Coverage.glyphs,table.PairSet)
            for r in ps.PairValueRecord if r.Value1.XAdvance}

def marks(f):
    table=lookup(f,'mark')
    anchors=lambda a: (a.XCoordinate,a.YCoordinate) if a else None
    return ({name:(r.Class,anchors(r.MarkAnchor)) for name,r in
             zip(table.MarkCoverage.glyphs,table.MarkArray.MarkRecord)},
            {name:tuple(map(anchors,r.BaseAnchor)) for name,r in
             zip(table.BaseCoverage.glyphs,table.BaseArray.BaseRecord)})

def collision_scan(weight, instance, project_pairs):
    text={g:chr(c) for c,g in instance.getBestCmap().items()}
    active={pair:k for pair,k in project_pairs.items() if k<0 and set(pair)<=text.keys()}
    face=ImageFont.truetype(str(path),512,layout_engine=ImageFont.Layout.BASIC)
    face.set_variation_by_axes([weight])
    masks={}
    for name in {n for pair in active for n in pair}:
        m, (x,y)=face.getmask2(text[name],mode='L',anchor='ls')
        masks[name]=(np.asarray(m).reshape(m.size[1],m.size[0])>=128, x,y)
    hits=[]
    for (a,b),adjustment in active.items():
        m,x,y=masks[a]
        n,u,v=masks[b]
        u+=otRound((instance['hmtx'][a][0]+adjustment)/4)
        left,right=max(x,u),min(x+m.shape[1],u+n.shape[1])
        top,bottom=max(y,v),min(y+m.shape[0],v+n.shape[0])
        if left<right and top<bottom:
            pixels=np.count_nonzero(m[top-y:bottom-y,left-x:right-x]&n[top-v:bottom-v,left-u:right-u])
            if pixels>=4:
                hits.append({'pair':text[a]+text[b],'pixels':int(pixels)})
    return len(active),hits

originals={w:TTFont(ROOT/f'MathematicalSans-{style}.ttf') for style,w in WEIGHTS.items()}
summary={}
for weight in (200,300,400,500,580,600,700):
    instance=instantiateVariableFont(font,{'wght':weight},inplace=False)
    actual=pairs(instance)
    if weight in originals:
        assert actual==pairs(originals[weight]),weight
        assert marks(instance)==marks(originals[weight]),weight
    count,hits=collision_scan(weight,instance,actual)
    face=ImageFont.truetype(str(path),64,layout_engine=ImageFont.Layout.RAQM)
    face.set_variation_by_axes([weight])
    for pair in ('AV','WA','To'):
        delta=face.getlength(pair)-face.getlength(pair,features=['-kern'])
        assert abs(delta-actual.get(tuple(pair),0)/32)<.05,(weight,pair,delta)
    for accented in ('i̋','j́','į̃'):
        assert bytes(face.getmask(accented))!=bytes(face.getmask(accented,features=['-ccmp'])),(weight,accented)
    summary[weight]={'active_pairs_checked':count,'overlaps':hits}
    print(weight,len(actual),count,hits,flush=True)
(OUT/'Layout-QA.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
