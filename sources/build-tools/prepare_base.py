"""Extract approved numeral component metrics from editable masters; prepare base-only UFOs for fontmake."""
import json,shutil,sys
from pathlib import Path
from ufoLib2 import Font
src=Path(sys.argv[1]);target=Path(sys.argv[2]);planfile=Path(sys.argv[3])
if target.exists():shutil.rmtree(target)
target.mkdir(parents=True)
weights=[400,300,200,500,600,700];plan={}
latin=json.loads((src/'latin-plus.json').read_text())
for w in range(200,701,50):
 path=src/f'MathematicalSans-{w}.ufoz';f=Font.open(path,lazy=False)
 order=list(f.glyphOrder)
 assert order[latin['base_count']:]==latin['added']
 for n in latin['added']:del f[n]
 for cp,n in latin['aliases'].items():
  cp=int(cp);assert cp in f[n].unicodes;f[n].unicodes=[x for x in f[n].unicodes if x!=cp]
 order=order[:latin['base_count']];f.glyphOrder=order
 alts=order[-10:]
 assert all(g.endswith('.pnum') for g in alts) and len(order)==1175
 for n in alts:
  g=f[n];assert len(g.components)==1 and not g.contours and not g.unicodes
  c=g.components[0];t=list(c.transformation);assert t[:4]==[1,0,0,1] and t[5]==0 and c.baseGlyph==n[:-5]
  plan.setdefault(n,{})[str(w)]={'base':c.baseGlyph,'x_offset':t[4],'advance':g.width}
  del f[n]
 f.glyphOrder=order[:-10];f.save(target/f"MathematicalSans-{w}.ufo",overwrite=True)
shutil.copy2(src/'MathematicalSans.designspace',target/'MathematicalSans.designspace')
planfile.write_text(json.dumps({'master_weights':weights,'alternates':plan},indent=2))
