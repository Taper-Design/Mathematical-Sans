#!/usr/bin/env python3
"""Candidate W: adjust only Bold copyright and registered symbol spacing."""
import argparse
from pathlib import Path
from shutil import copyfile
from fontTools.ttLib import TTFont

MIN_BEARING=35
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--input',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();args.output.mkdir(parents=True,exist_ok=True)
    for path in sorted(args.input.glob('*.ttf')):
        dest=args.output/path.name
        if path.stem!='MathematicalSans-Bold':
            copyfile(path,dest)
            continue
        f=TTFont(path,recalcBBoxes=True,recalcTimestamp=False)
        c=f.getBestCmap();g=f['glyf'];m=f['hmtx'].metrics
        target={c[ord(ch)] for ch in '©®'}
        for n in g.glyphs:
            a=g[n]
            if a.isComposite():
                assert not any(co.glyphName in target for co in a.components)
        for n in target:
            a=g[n];w,l=m[n];assert l==a.xMin and a.isComposite()
            dl=max(0,MIN_BEARING-l); dr=max(0,MIN_BEARING-(w-a.xMax))
            for co in a.components:
                assert hasattr(co,'x')
                co.x+=dl
            m[n]=(w+dl+dr,l+dl)
            a.recalcBounds(g)
            assert a.xMin==m[n][1] and min(a.xMin,m[n][0]-a.xMax)>=MIN_BEARING
            print(n,'advance',w,'->',m[n][0],'translation',dl,'side bearings',a.xMin,m[n][0]-a.xMax)
        f['OS/2'].recalcAvgCharWidth(f)
        f.save(dest,reorderTables=False);f.close()
if __name__=='__main__':main()
