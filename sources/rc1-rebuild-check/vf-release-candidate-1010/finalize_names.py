from pathlib import Path
from fontTools.otlLib.builder import buildStatTable
from fontTools.ttLib import TTFont

out=Path(__file__).resolve().parent
source=out.parent/'release-1009-public/upload/fonts/MathematicalSans-Regular.ttf'
with TTFont(source) as static, TTFont(out/'Base-Variable.ttf') as font:
    names=font['name']
    official='Mathematical Sans'
    ps='MathematicalSans'
    entries={i:static['name'].getDebugName(i) for i in (0,7,8,9,10,11,12,13,14)}
    entries.update({
        1:official,2:'Regular',3:'TAPER.DESIGN:MathematicalSans-Variable:1.010',
        4:f'{official} Regular',5:'Version 1.010',6:f'{ps}-Regular',25:ps,
    })
    for i,value in entries.items():
        if value:
            names.removeNames(nameID=i)
            names.setName(value,i,3,1,0x409)
    values=[]
    for instance in font['fvar'].instances:
        style=names.getDebugName(instance.subfamilyNameID)
        weight=instance.coordinates['wght']
        instance.postscriptNameID=names.addName(f'{ps}-{style}',platforms=((3,1,0x409),))
        value={'value':weight,'name':style}
        if weight==400:
            value.update({'flags':2,'linkedValue':700})
        values.append(value)
    buildStatTable(font,[{'tag':'wght','name':'Weight','ordering':0,'values':values}])
    font['head'].fontRevision=1.010
    font.save(out/'MathematicalSans[wght].ttf')
