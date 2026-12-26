"""Assemble alternate glyphs from actual editable UFO master component data."""
import argparse,copy,json
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.varLib.models import VariationModel,normalizeLocation
from fontTools.varLib.builder import buildVarData
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.misc.roundTools import otRound
p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('output');p.add_argument('report');p.add_argument('plan');p.add_argument('features');args=p.parse_args()
f=TTFont(args.source,recalcTimestamp=False)
plan=json.loads(Path(args.plan).read_text())
order=list(f.getGlyphOrder());oldnames=[f.getBestCmap()[i] for i in range(48,58)]
names=[n+'.pnum' for n in oldnames]
assert not set(names)&set(order)
weights=plan['master_weights']
model=VariationModel([{}, {'wght':-.5},{'wght':-1},{'wght':.33331298828125},{'wght':.66668701171875},{'wght':1}],axisOrder=['wght'])
h=f['HVAR'].table;store=h.VarStore
regions=[0,1,2,4,5]
for support,idx in zip(model.supports[1:],regions):
 r=store.VarRegionList.Region[idx].VarRegionAxis[0];assert tuple(support['wght'])==(r.StartCoord,r.PeakCoord,r.EndCoord)
rows=[];report={}
for n,alt in zip(oldnames,names):
 src=plan['alternates'][alt]
 assert all(src[str(w)]['base']==n for w in weights)
 shifts=[src[str(w)]['x_offset'] for w in weights]
 widths=[src[str(w)]['advance'] for w in weights]
 assert shifts[0]==int(shifts[0]) and all(v==int(v) for v in widths)
 shifts[0]=int(shifts[0]);widths=list(map(int,widths))
 # Component reuses original variable outline. Its translation varies across weight.
 pen=TTGlyphPen(f.getGlyphSet());pen.addComponent(n,(1,0,0,1,shifts[0],0))
 f['glyf'][alt]=pen.glyph();f['hmtx'][alt]=(widths[0],f['glyf'][n].xMin+shifts[0])
 dx=model.getDeltas(shifts,round=otRound);dw=model.getDeltas(widths,round=otRound)
 # Intermediate alternate nodes are derived checks, not independent design masters.
 for w in (250,350,450,550,650):
  loc=normalizeLocation({'wght':w},{'wght':(200,400,700)})
  x=model.interpolateFromDeltas(loc,dx);a=model.interpolateFromDeltas(loc,dw)
  assert abs(x-src[str(w)]['x_offset'])<=1 and abs(a-src[str(w)]['advance'])<=1,(alt,w,'intermediate numeral master differs; update interpolation model')
 f['gvar'].variations[alt]=[TupleVariation(s,[(x,0),(0,0),(a,0),(0,0),(0,0)]) for s,x,a in zip(model.supports[1:],dx[1:],dw[1:]) if x or a]
 rows.append(dw[1:])
 report[alt]={str(w):{'advance':a,'x_offset':x} for w,a,x in zip(weights,widths,shifts)}
f.setGlyphOrder(order+names);f['maxp'].numGlyphs=len(order)+10
# HVAR rows for the new advances; original indices and rows are untouched.
idx=len(store.VarData);store.VarData.append(buildVarData(regions,rows,optimize=False));store.VarDataCount=len(store.VarData)
for i,n in enumerate(names):h.AdvWidthMap.mapping[n]=(idx<<16)|i
# Compile new lookups separately, then append to existing ccmp table.
tmp=TTFont();tmp.setGlyphOrder(f.getGlyphOrder())
fea=Path(args.features).read_text()
addOpenTypeFeaturesFromString(tmp,fea,tables=['GSUB'])
orig=f['GSUB'].table;add=tmp['GSUB'].table
offset=len(orig.LookupList.Lookup);orig.LookupList.Lookup.extend(add.LookupList.Lookup);orig.LookupList.LookupCount=len(orig.LookupList.Lookup)
new_indices=[]
for rec in add.FeatureList.FeatureRecord:
 rec.Feature.LookupListIndex=[i+offset for i in rec.Feature.LookupListIndex]
 new_indices.append(len(orig.FeatureList.FeatureRecord));orig.FeatureList.FeatureRecord.append(rec)
orig.FeatureList.FeatureCount=len(orig.FeatureList.FeatureRecord)
assert [r.FeatureTag for r in orig.FeatureList.FeatureRecord]==sorted(r.FeatureTag for r in orig.FeatureList.FeatureRecord)
for sr in orig.ScriptList.ScriptRecord:
 for lang in [sr.Script.DefaultLangSys]+[x.LangSys for x in sr.Script.LangSysRecord]:
  if lang is not None:lang.FeatureIndex.extend(new_indices);lang.FeatureCount=len(lang.FeatureIndex)
# Distinct preview identity, avoiding collision with production RC1.
for rec in f['name'].names:
 if rec.nameID in (1,4,6,16,21,25,3,5) or 266<=rec.nameID<=271:
  s=rec.toUnicode()
  if rec.nameID==5:s='Version 1.012; Integrated Preview 1'
  elif rec.nameID==3:s='1.012;TAPER;MathematicalSansIntegratedPreview-Regular'
  else:s=s.replace('Mathematical Sans','Mathematical Sans Integrated Preview').replace('MathematicalSans','MathematicalSansIntegratedPreview')
  rec.string=s.encode(rec.getEncoding())
Path(args.output).parent.mkdir(parents=True,exist_ok=True)
f.save(args.output)
Path(args.report).write_text(json.dumps(report,indent=2)+'\n')
Path(args.report).with_name('numeral-features.fea').write_text(fea)
