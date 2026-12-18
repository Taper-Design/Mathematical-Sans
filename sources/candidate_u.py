#!/usr/bin/env python3
"""Candidate U: remove seven colliding pair adjustments after capital Gamma.

Input is Candidate T. No outlines, widths, metrics, cmap or mark data change.
"""
import argparse
from pathlib import Path
from fontTools.ttLib import TTFont

RIGHT = frozenset(('T','V','W','Y','uni0166','uni03A4','uni03A5'))
LEFT = 'uni0393'
TARGET = {(LEFT,b) for b in RIGHT}

def pair_map(f):
    table=f['GPOS'].table
    res={}
    for feature in table.FeatureList.FeatureRecord:
        if feature.FeatureTag!='kern':continue
        for idx in feature.Feature.LookupListIndex:
            lookup=table.LookupList.Lookup[idx]
            assert lookup.LookupType==2 and lookup.LookupFlag==0
            for sub in lookup.SubTable:
                assert sub.Format==1 and sub.ValueFormat1==4 and sub.ValueFormat2==0
                for left, ps in zip(sub.Coverage.glyphs,sub.PairSet):
                    for pair in ps.PairValueRecord:
                        key=(left,pair.SecondGlyph)
                        assert key not in res
                        res[key]=pair.Value1.XAdvance
    return res

def patch(inp,out):
    f=TTFont(inp,lazy=True,recalcBBoxes=False,recalcTimestamp=False)
    before=pair_map(f)
    assert all(before[a]==-240 for a in TARGET)
    table=f['GPOS'].table
    removed=[]
    for feature in table.FeatureList.FeatureRecord:
        if feature.FeatureTag!='kern':continue
        for idx in feature.Feature.LookupListIndex:
            for sub in table.LookupList.Lookup[idx].SubTable:
                if LEFT not in sub.Coverage.glyphs:continue
                ps=sub.PairSet[sub.Coverage.glyphs.index(LEFT)]
                removed += [(LEFT,p.SecondGlyph) for p in ps.PairValueRecord if p.SecondGlyph in RIGHT]
                ps.PairValueRecord=[p for p in ps.PairValueRecord if p.SecondGlyph not in RIGHT]
                ps.PairValueCount=len(ps.PairValueRecord)
                assert ps.PairValueCount>0
    assert set(removed)==TARGET and len(removed)==7
    assert pair_map(f)=={k:v for k,v in before.items() if k not in TARGET}
    f.save(out,reorderTables=False)
    f.close()

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    for fn in sorted(a.input.glob('*.ttf')):patch(fn,a.output/fn.name)
if __name__=='__main__':main()
