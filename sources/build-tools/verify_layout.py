import sys,json
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
a,b=map(TTFont,sys.argv[1:3])
assert a.getGlyphOrder()==b.getGlyphOrder()
assert a.getBestCmap()==b.getBestCmap()
d={'table_byte_identical':{t:a.getTableData(t)==b.getTableData(t) for t in ('GDEF','GPOS','GSUB','HVAR')},
   'GSUB_features':[r.FeatureTag for r in b['GSUB'].table.FeatureList.FeatureRecord],
   'GPOS_features':[r.FeatureTag for r in b['GPOS'].table.FeatureList.FeatureRecord],
   'digit_advances':[]}
assert all(d['table_byte_identical'].values())
for w in range(200,701,25):
    widths=[]
    for f in [a,b]:
        inst=instantiateVariableFont(f,{'wght':w})
        widths.append([inst['hmtx'][inst.getBestCmap()[cp]][0] for cp in range(48,58)])
    assert widths[0]==widths[1]==[1200]*10
    d['digit_advances'].append({'weight':w,'all_digits_advance':1200})
print(json.dumps(d,indent=2))
