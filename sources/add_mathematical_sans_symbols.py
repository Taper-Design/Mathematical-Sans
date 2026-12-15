from pathlib import Path
from math import sin, cos, pi
from copy import deepcopy
from fontTools.ttLib import TTFont
from fontTools.pens.ttGlyphPen import TTGlyphPen

for path in Path('mathematicalsans').glob('*.ttf'):
    f = TTFont(path)
    w = {'ExtraLight':45,'Light':70,'Regular':115,'Bold':235}[path.stem.split('-')[-1]]
    oldmap = f.getBestCmap().copy()
    order = list(f.getGlyphOrder())
    g = f['glyf']
    def add(cp, pen, width):
        n = f'uni{cp:04X}'
        assert cp not in oldmap
        glyph = pen.glyph()
        g[n] = glyph
        glyph.recalcBounds(g)
        f['hmtx'][n] = (width, getattr(glyph, 'xMin', 0) if glyph.numberOfContours else 0)
        order.append(n)
        for t in f['cmap'].tables:
            if t.isUnicode() and t.format in (4, 12):
                t.cmap[cp] = n
        return n
    for cp in (0x2028, 0x2029):
        add(cp, TTGlyphPen(None), 0)
    p = TTGlyphPen(None)
    r = min(85, max(40, round(w * .43)))
    for i in range(12):
        a = i*pi/6
        x, y = 600+420*cos(a), 525+420*sin(a)
        def pt(t, R):
            return (round(x+R*cos(t)), round(y+R*sin(t)))
        p.moveTo(pt(0,r))
        for j in range(8):
            a,b = -j*pi/4,-(j+1)*pi/4
            p.qCurveTo(pt((a+b)/2,r/cos(pi/8)),pt(b,r))
        p.closePath()
    dotted = add(0x25CC, p, 1200)
    p = TTGlyphPen(None)
    hi,lo = 1040+w//2,1040-w//2
    p.moveTo((100,1480)); p.lineTo((1100,1480)); p.lineTo((1100,1480-w)); p.lineTo((760,1480-w))
    p.qCurveTo((875,1480-w),(925,hi)); p.lineTo((1100,hi)); p.lineTo((1100,lo)); p.lineTo((925,lo))
    p.qCurveTo((900,650),(460,650)); p.lineTo((1050,0)); p.lineTo((round(1050-1.35*w),0)); p.lineTo((150,650)); p.lineTo((150,650+w)); p.lineTo((400,650+w))
    p.qCurveTo((800-w//2,650+w),(925-w,lo)); p.lineTo((100,lo)); p.lineTo((100,hi)); p.lineTo((925-w,hi)); p.qCurveTo((850-w,1480-w),(650-w,1480-w)); p.lineTo((100,1480-w)); p.closePath()
    add(0x20B9,p,1200)
    f.setGlyphOrder(order)
    # Extend existing mark-to-base positioning to the dotted-circle base.
    for lookup in f['GPOS'].table.LookupList.Lookup:
        if lookup.LookupType != 4:
            continue
        for sub in lookup.SubTable:
            if 'o' not in sub.BaseCoverage.glyphs:
                continue
            rec = deepcopy(sub.BaseArray.BaseRecord[sub.BaseCoverage.glyphs.index('o')])
            for a in rec.BaseAnchor:
                if a is not None:
                    a.XCoordinate = 600
                    a.YCoordinate = 525+420+r+85 if a.YCoordinate > 0 else 525-420-r-35
            sub.BaseCoverage.glyphs.append(dotted)
            sub.BaseArray.BaseRecord.append(rec)
            sub.BaseArray.BaseCount += 1
    if 'GDEF' in f and f['GDEF'].table.GlyphClassDef:
        f['GDEF'].table.GlyphClassDef.classDefs[dotted] = 1
    f['OS/2'].recalcUnicodeRanges(f)
    f['OS/2'].recalcAvgCharWidth(f)
    f.save(path)
    print('Added four characters:',path)
