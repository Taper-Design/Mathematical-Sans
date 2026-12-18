#!/usr/bin/env python3
"""Candidate P: add correct overlap flags, dotless ogonek substitution, static STAT.
Run against Candidate O TTFs. Does not change existing outlines or advances."""
import argparse, copy, re
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import OVERLAP_COMPOUND, flagOverlapSimple
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.otlLib.builder import buildStatTable
from export_ufo import layout

OVERLAPS = {
    'MathematicalSans-Bold.ttf': ['uni0118', 'uni00AE', 'uni0104', 'uni012E', 'uni0126', 'uni00F8', 'uni012F', 'uni00D8'],
    'MathematicalSans-ExtraLight.ttf': ['uni00F8', 'uni0118', 'uni0126', 'uni00D8'],
    'MathematicalSans-Light.ttf': ['uni012E', 'uni0104', 'uni012F', 'uni0126', 'uni00D8', 'uni00F8', 'uni0118'],
    'MathematicalSans-Medium.ttf': ['uni012E', 'uni0104', 'uni00F8', 'uni0118', 'uni00D8', 'uni0040', 'uni0126', 'uni007D', 'uni007B', 'uni012F'],
    'MathematicalSans-Regular.ttf': ['uni0118', 'uni012F', 'uni0104', 'uni00D8', 'uni00F8', 'uni0126', 'uni012E'],
}
STYLES={200:'ExtraLight',300:'Light',400:'Regular',500:'Medium',700:'Bold'}
NEW='uni012F.dotless'

def stat(f):
    w=f['OS/2'].usWeightClass
    buildStatTable(f, [
        dict(tag='wght',name='Weight',ordering=0,values=[dict(value=w,name=STYLES[w],flags=2 if w==400 else 0)]),
        dict(tag='ital',name='Italic',ordering=1,values=[dict(value=0,name='Roman',flags=2,linkedValue=1)]),
    ],elidedFallbackName='Regular')

def set_overlap(g):
    if g.isComposite(): g.components[0].flags |= OVERLAP_COMPOUND
    elif g.numberOfContours>0: g.flags[0] |= flagOverlapSimple

def patch(src,out):
    with TTFont(src) as f:
        g=f['glyf']
        assert NEW not in g
        anchors,_,fea=layout(f)
        oldg=g['uni012F']
        newg=copy.deepcopy(oldg)
        assert newg.components[0].glyphName=='i'
        newg.components[0].glyphName='dotlessi.proto'
        # All existing ogonek offsets are preserved.
        newg.recalcBounds(g)
        order=list(f.getGlyphOrder())
        g[NEW]=newg
        f.setGlyphOrder(order+[NEW])
        f['hmtx'][NEW]=(f['hmtx']['uni012F'][0],newg.xMin)
        for n in OVERLAPS[src.name]: set_overlap(g[n])
        if "uni012F" in OVERLAPS[src.name]: set_overlap(g[NEW])
        top=next(a for a in anchors['dotlessi.proto'] if a['name']=='top')
        bottom=next(a for a in anchors['uni012F'] if a['name']=='bottom')
        insert=f"  pos base {NEW} <anchor {top['x']} {top['y']}> mark @MC_0 <anchor {bottom['x']} {bottom['y']}> mark @MC_1;\n"
        fea=fea.replace('} mark;',insert+'} mark;')
        i_rule=next(line for line in fea.splitlines() if line.startswith("  sub i' "))
        fea=fea.replace('} ccmp;',i_rule.replace("sub i'",f"sub uni012F'").replace('by dotlessi.proto;',f'by {NEW};')+'\n} ccmp;')
        addOpenTypeFeaturesFromString(f,fea,tables={'GSUB','GPOS','GDEF'})
        f['GDEF'].table.GlyphClassDef.classDefs[NEW]=1
        stat(f)
        f.save(out)
        print(src.name, 'flagged',len(OVERLAPS[src.name]),'dotless ogonek, STAT')

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--input',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    for src in sorted(a.input.glob('*.ttf')):patch(src,a.output/src.name)
if __name__=='__main__':main()
