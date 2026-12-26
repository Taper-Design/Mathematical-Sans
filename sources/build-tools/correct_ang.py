"""Approved ANG 200 correction. Local variation only; base masters unchanged."""
import argparse,json
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.varLib.iup import iup_delta

def apply(source,output,design):
 font=TTFont(source,recalcTimestamp=False)
 ref=instantiateVariableFont(TTFont(source),{'wght':200},inplace=True)
 data=json.loads(Path(design).read_text())
 for ch,entry in data.items():
  g=ref['glyf'][ch]
  assert list(map(list,g.coordinates))==entry['before'],f'Unrecognized base outline {ch}'
  assert len(entry['delta'])==len(g.coordinates)
  # Existing -1 support reaches zero at -0.5 (=300). At 250, scale=0.5.
  support={'wght':(-1.,-1.,-.5)}
  vs=font['gvar'].variations[ch]
  v=next(v for v in vs if v.axes==support)
  coords,ctrl=font['glyf']._getCoordinatesAndControls(ch,font['hmtx'].metrics,None)
  original=iup_delta(v.coordinates,coords,ctrl.endPts) if None in v.coordinates else v.coordinates
  correction=[tuple(x) for x in entry['delta']]+[(0,0)]*4
  assert len(original)==len(correction)
  v.coordinates=[(round(a+c),round(b+d)) for (a,b),(c,d) in zip(original,correction)]
 font.save(output)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('output');p.add_argument('design');a=p.parse_args();apply(a.source,a.output,a.design)
