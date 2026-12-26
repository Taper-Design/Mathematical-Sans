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
a,b=map(load,sys.argv[1:3])
def run(f,s):
 x=buf();data=s.encode('utf8');add(x,data,len(data),0,len(data));guess(x);shape(f,x,None,0)
 n=U();gi=infos(x,C.byref(n));gp=positions(x,C.byref(n))
 r=[(gi[i].codepoint,gi[i].cluster,gp[i].x_advance,gp[i].y_advance,gp[i].x_offset,gp[i].y_offset) for i in range(n.value)]
 destroy(x);return r
tt=TTFont(sys.argv[1])
cps=sorted(tt.getBestCmap())
texts=['AV WAVE To Ty Ta VA WA Yo LT','Geometry gives form to thought.',
'0123456789 1,234.56 ½ ⅓ ⅔ ⅛','∀ x ∈ ℝ, x² ≥ 0; ∫₀¹ x² dx = ⅓.',
'ΑΒΓΔΕΖΗΘ ΙΚΛΜΝΞΟΠ αβγδεζηθ',
'A\u0301 a\u0308 o\u0302 e\u0301\u0304 n\u0303','α\u0313\u0301 ω\u0342\u0345']
texts+=[''.join(chr(cp) for cp in cps[i:i+64]) for i in range(0,len(cps),64)]
report={'strings_per_weight':len(texts),'weights':[]}
for w in range(200,701,25):
 v=Var(int.from_bytes(b'wght','big'),w)
 for f in (a,b):setvar(f,C.byref(v),1)
 mismatches=[];maxdiff=0
 for j,s in enumerate(texts):
  x,y=run(a,s),run(b,s)
  if x!=y: 
   mismatches.append(j)
   if len(x)==len(y):
    maxdiff=max(maxdiff,max((abs(p-q) for m,n in zip(x,y) for p,q in zip(m[2:],n[2:])),default=0))
 report['weights'].append({'weight':w,'mismatched_strings':mismatches,'max_position_difference':maxdiff})
print(json.dumps(report,indent=2))
