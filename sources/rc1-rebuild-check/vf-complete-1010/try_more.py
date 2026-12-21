from pathlib import Path
p=Path(__file__).with_name('build.py')
ns={'__file__':str(p.resolve())}
exec(p.read_text().split('\nmasters = ')[0],ns)
from fontTools.ttLib import TTFont
from remove_spurs import remove_spurs
ms=[TTFont(ns['ROOT']/f'MathematicalSans-{style}.ttf') for style in ns['WEIGHTS']]
for char in 'ðħ':
    name=ms[0].getBestCmap()[ord(char)]
    outline=ns['aligned_outlines'](ms,name,fill=True)
    try:
        _,count=remove_spurs(outline, tolerance=20)
        print(char,count,flush=True)
    except ValueError as e:
        print(char,str(e),flush=True)
