"""Restore RC1 family naming and original overlap flags; add smart dropout.
No glyph outline, metrics, shaping or variation changes."""
import sys,json
from pathlib import Path
from fontTools.ttLib import TTFont,newTable
from fontTools.ttLib.tables.ttProgram import Program
src,dst,sidecar,report=sys.argv[1:5]
f=TTFont(src,recalcTimestamp=False)
ref=json.loads(Path(sidecar).read_text())
changed=[]
for n in f['name'].names:
 old=n.toUnicode()
 if n.nameID==5:
  new='Version 1.012'
 else:
  new=old.replace('Mathematical Sans Integrated Preview','Mathematical Sans').replace('MathematicalSansIntegratedPreview','MathematicalSans')
 if new!=old:
  n.string=new.encode(n.getEncoding())
  changed.append(n.nameID)
assert set(changed)=={1,3,4,5,6,25,266,267,268,269,270,271}
for n in ref['simple']:
 g=f['glyf'][n];assert not g.isComposite() and g.numberOfContours>0,n
 g.flags[0]|=0x40
for n in ref['composite']:
 g=f['glyf'][n];assert g.isComposite() and g.components,n
 g.components[0].flags|=0x400
assert 'prep' not in f
f['prep']=newTable('prep')
f['prep'].program=Program()
f['prep'].program.fromBytecode(bytes.fromhex('b8 01 ff 85 b0 04 8d'))
f['maxp'].maxStackElements=max(f['maxp'].maxStackElements,1)
f.save(dst)
r=TTFont(dst)
assert r['name'].getDebugName(1)=='Mathematical Sans'
assert r['prep'].program.getBytecode()==bytes.fromhex('b8 01 ff 85 b0 04 8d')
assert all(r['glyf'][n].flags[0]&0x40 for n in ref['simple'])
assert all(r['glyf'][n].components[0].flags&0x400 for n in ref['composite'])
a=TTFont(src)
unchanged={t:a.getTableData(t)==r.getTableData(t) for t in ('GDEF','GPOS','GSUB','HVAR','hmtx','cmap','MVAR','STAT','avar','fvar','gvar','OS/2','hhea','post','gasp')}
assert all(unchanged.values()),unchanged
Path(report).write_text(json.dumps({'changed_name_ids':sorted(set(changed)),'overlap_simple':len(ref['simple']),'overlap_composite':len(ref['composite']),'smart_dropout':'b801ff85b0048d','unchanged_tables':unchanged,'font_bytes':Path(dst).stat().st_size},indent=2))
