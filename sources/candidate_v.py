#!/usr/bin/env python3
"""Candidate V: add optical clearance to narrow accented letters.
Only whole-composite horizontal translations, advance widths and base anchor x
coordinates change, in addition to regenerated aggregate metrics.
"""
import argparse
from pathlib import Path
from fontTools.ttLib import TTFont
MIN_BEARING=35
CHARS='ÌÍÎÏìíîïĨĩĪīĬĭĮįİĺļΐΪίϊ'
ALT='uni012F.dotless'
def repair(src,dst):
    f=TTFont(src,recalcBBoxes=True,recalcTimestamp=False)
    c=f.getBestCmap()
    g=f['glyf']; m=f['hmtx'].metrics
    names=[c[ord(ch)] for ch in CHARS]
    assert len(set(names))==len(CHARS)
    # Dotless i-ogonek contextual alternate must keep the same advance and
    # translation as the encoded i-ogonek base.
    target=set(names+[ALT])
    for n in g.glyphs:
        a=g[n]
        if a.isComposite():
            assert not any(x.glyphName in target for x in a.components), n
    deltas={}
    for n in names:
        a=g[n]; w,l=m[n]; assert l==a.xMin
        r=w-a.xMax
        dl=max(0,MIN_BEARING-l)
        dr=max(0,MIN_BEARING-r)
        deltas[n]=(dl,dr)
    deltas[ALT]=deltas[c[0x12F]]
    for n,(dl,dr) in deltas.items():
        a=g[n]; w,l=m[n]
        assert a.isComposite()
        assert all(hasattr(co,'x') for co in a.components)
        for co in a.components:
            co.x+=dl
        m[n]=(w+dl+dr,l+dl)
        a.recalcBounds(g)
        assert a.xMin==m[n][1]
        assert min(a.xMin,m[n][0]-a.xMax)>=MIN_BEARING
    assert m[c[0x12F]][0]==m[ALT][0]
    # Keep mark placement aligned to the translated base.
    gpos=f['GPOS'].table
    for feat in gpos.FeatureList.FeatureRecord:
        if feat.FeatureTag!='mark': continue
        for idx in feat.Feature.LookupListIndex:
            lu=gpos.LookupList.Lookup[idx]; assert lu.LookupType==4
            for s in lu.SubTable:
                assert s.Format==1
                for n,record in zip(s.BaseCoverage.glyphs,s.BaseArray.BaseRecord):
                    if n in deltas:
                        dx=deltas[n][0]
                        for anchor in record.BaseAnchor:
                            if anchor is not None:
                                assert anchor.Format==1
                                anchor.XCoordinate+=dx
    f['OS/2'].recalcAvgCharWidth(f)
    f.save(dst,reorderTables=False)
    f.close()
    print(src.name,'changed',sum(bool(dl or dr) for dl,dr in deltas.values()),'of',len(deltas),'width delta range',min(sum(x) for x in deltas.values()),max(sum(x) for x in deltas.values()))
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    for src in sorted(a.input.glob('*.ttf')):repair(src,a.output/src.name)
if __name__=='__main__':main()
