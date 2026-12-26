"""Compare actual HarfBuzz shaping at 21 weights; needs libharfbuzz on Linux."""
import ctypes as C
import ctypes.util, json, sys
from fontTools.ttLib import TTFont
h=C.CDLL(ctypes.util.find_library('harfbuzz'))
P=C.c_void_p; U=C.c_uint32; I=C.c_int32
def bind(n,restype,args):
 f=getattr(h,n);f.restype=restype;f.argtypes=args;return f
class Info(C.Structure): _fields_=[('codepoint',U),('mask',U),('cluster',U),('var1',U),('var2',U)]
class Pos(C.Structure): _fields_=[('x_advance',I),('y_advance',I),('x_offset',I),('y_offset',I),('var',U)]
class Var(C.Structure): _fields_=[('tag',U),('value',C.c_float)]
blob=bind('hb_blob_create_from_file',P,[C.c_char_p])
face=bind('hb_face_create',P,[P,U]);font=bind('hb_font_create',P,[P])
ot=bind('hb_ot_font_set_funcs',None,[P]);setvar=bind('hb_font_set_variations',None,[P,C.POINTER(Var),U])
scale=bind('hb_font_set_scale',None,[P,I,I])
buf=bind('hb_buffer_create',P,[]);add=bind('hb_buffer_add_utf8',None,[P,C.c_char_p,I,U,I])
guess=bind('hb_buffer_guess_segment_properties',None,[P]);shape=bind('hb_shape',None,[P,P,P,U])
infos=bind('hb_buffer_get_glyph_infos',C.POINTER(Info),[P,C.POINTER(U)])
positions=bind('hb_buffer_get_glyph_positions',C.POINTER(Pos),[P,C.POINTER(U)])
destroy=bind('hb_buffer_destroy',None,[P])
def load(p):
 b=blob(p.encode());assert b
 f=font(face(b,0));ot(f);scale(f,2048,2048);return f

class Feature(C.Structure): _fields_=[('tag',U),('value',U),('start',U),('end',U)]
def run(f,s,features=()):
 x=buf();data=s.encode('utf8');add(x,data,len(data),0,len(data));guess(x)
 fs=(Feature*len(features))(*[Feature(int.from_bytes(tag.encode(),'big'),val,0,0xffffffff) for tag,val in features])
 shape(f,x,fs if features else None,len(features))
 n=U();gi=infos(x,C.byref(n));gp=positions(x,C.byref(n))
 r=[(gi[i].codepoint,gi[i].cluster,gp[i].x_advance,gp[i].y_advance,gp[i].x_offset,gp[i].y_offset) for i in range(n.value)]
 destroy(x);return r

a,b=map(load,sys.argv[1:3]);old,new=map(TTFont,sys.argv[1:3])
assert old.getGlyphOrder()==new.getGlyphOrder()
assert old.getBestCmap()==new.getBestCmap()
assert len(new.getGlyphOrder())==1217 and len(new.getBestCmap())==1043
equal={t:old.getTableData(t)==new.getTableData(t) for t in ('GDEF','GPOS','GSUB','HVAR','hmtx','cmap','MVAR','STAT','avar','fvar')}
assert all(equal.values()),equal
pairs=[i+j for i in '0123456789' for j in '0123456789']
texts=['0123456789','0 1 2 3 4 5 6 7 8 9 10','AV To Ty 1,111.11','8,888.88','∀ x ∈ ℝ, x² ≥ 0; ∫₀¹ x² dx = ⅓.','α\u0313\u0301 A\u0301']
cps=sorted(old.getBestCmap())
texts+=[''.join(chr(cp) for cp in cps[i:i+64]) for i in range(0,len(cps),64)]
texts+=pairs
features=[[],[('tnum',1)],[('pnum',1)],[('pnum',1),('kern',0)]]
r={'table_byte_identical':equal,'glyphs':1217,'codepoints':1043,'strings_per_weight':len(texts),'feature_modes':len(features),'weights':[]}
for w in range(200,701,25):
 v=Var(int.from_bytes(b'wght','big'),w)
 for f in [a,b]:setvar(f,C.byref(v),1)
 for s in texts:
  for mode in features:
   assert run(a,s,mode)==run(b,s,mode),(w,s,mode)
 r['weights'].append({'weight':w,'all_shaping_equal':True})
print(json.dumps(r,indent=2))
