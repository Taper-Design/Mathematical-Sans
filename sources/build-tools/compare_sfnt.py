"""Compare actual raw sfnt tables, allowing only volatile head fields."""
import argparse, hashlib, json, struct
from pathlib import Path
from fontTools.ttLib import TTFont
parser=argparse.ArgumentParser()
parser.add_argument('reference',type=Path)
parser.add_argument('rebuilt',type=Path)
parser.add_argument('report',type=Path)
args=parser.parse_args()
def sha(b): return hashlib.sha256(b).hexdigest()
a,b=TTFont(args.reference),TTFont(args.rebuilt)
tags=sorted(set(a.reader.keys())|set(b.reader.keys()))
def head_normalized(data):
    data=bytearray(data)
    # checksumAdjustment and creation/modification timestamps only.
    data[8:12]=b'\0'*4
    data[20:36]=b'\0'*16
    return bytes(data)
out={}
for t in tags:
    x=a.reader[t] if t in a.reader else None
    y=b.reader[t] if t in b.reader else None
    out[t]={'identical':x==y,'sha256_reference':sha(x) if x is not None else None,'sha256_rebuilt':sha(y) if y is not None else None}
head_ok=head_normalized(a.reader['head'])==head_normalized(b.reader['head'])
nonhead_ok=all(v['identical'] for t,v in out.items() if t!='head')
report={'reference_file_sha256':sha(args.reference.read_bytes()),'rebuilt_file_sha256':sha(args.rebuilt.read_bytes()),'glyphs':len(b.getGlyphOrder()),'encoded':len(b.getBestCmap()),'all_nonhead_tables_identical':nonhead_ok,'head_normalized_identical':head_ok,'identical_glyph_order':a.getGlyphOrder()==b.getGlyphOrder(),'tables':out}
args.report.write_text(json.dumps(report,indent=2)+'\n')
assert nonhead_ok and head_ok and report['identical_glyph_order'],report
print(json.dumps({k:v for k,v in report.items() if k!='tables'},indent=2))
