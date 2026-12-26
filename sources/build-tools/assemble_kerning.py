"""Apply a conservative, alternate-only pair adjustment to Numeral Preview 02."""
import sys,json
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
src,out,report,feature_path=sys.argv[1:5]
f=TTFont(src,recalcTimestamp=False)
glyphs=f.getGlyphOrder()
fea=Path(feature_path).read_text()
import re
# Feature source itself is authoritative; report uses base digit names.
pairs={a[6]+b[6]:int(v) for a,b,v in re.findall(r'pos (uni003[0-9]\.pnum) (uni003[0-9]\.pnum) (-?\d+);',fea)}
tmp=TTFont();tmp.setGlyphOrder(glyphs);addOpenTypeFeaturesFromString(tmp,fea,tables=['GPOS'])
gpos=f['GPOS'].table;n=len(gpos.LookupList.Lookup)
lookups=tmp['GPOS'].table.LookupList.Lookup
gpos.LookupList.Lookup.extend(lookups);gpos.LookupList.LookupCount=len(gpos.LookupList.Lookup)
kern=next(r.Feature for r in gpos.FeatureList.FeatureRecord if r.FeatureTag=='kern')
kern.LookupListIndex.extend(range(n,n+len(lookups)));kern.LookupCount=len(kern.LookupListIndex)
f.save(out)
Path(report).write_text(json.dumps({'pairs':pairs,'unit':'design units','feature':'kern','scope':'pnum glyphs only','weight_specific':False},indent=2))
Path(report).with_name('pnum-pairs.fea').write_text(fea)
