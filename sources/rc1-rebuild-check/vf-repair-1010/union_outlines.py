"""Normalize intersecting polygon contours with nonzero-winding fill."""
import ctypes as c
from ctypes.util import find_library
import numpy as np

lib = c.CDLL(find_library('geos_c'))

def bind(name, result, *arguments):
    fn = getattr(lib, name)
    fn.restype, fn.argtypes = result, list(arguments)
    return fn

ptr, integer, uint, double = c.c_void_p, c.c_int, c.c_uint, c.c_double
bind('initGEOS', None, ptr, ptr)(None, None)
reader = bind('GEOSWKTReader_create', ptr)()
read_wkt = bind('GEOSWKTReader_read', ptr, ptr,c.c_char_p)
union = bind('GEOSUnaryUnion', ptr, ptr)
polygonize = bind('GEOSPolygonize', ptr, c.POINTER(ptr), uint)
destroy = bind('GEOSGeom_destroy', None, ptr)
clone = bind('GEOSGeom_clone', ptr, ptr)
size = bind('GEOSGetNumGeometries', integer, ptr)
child = bind('GEOSGetGeometryN', ptr, ptr, integer)
inside = bind('GEOSPointOnSurface', ptr, ptr)
get_x = bind('GEOSGeomGetX', integer, ptr,c.POINTER(double))
get_y = bind('GEOSGeomGetY', integer, ptr,c.POINTER(double))
collection = bind('GEOSGeom_createCollection', ptr, integer,c.POINTER(ptr),uint)
exterior = bind('GEOSGetExteriorRing', ptr, ptr)
hole_count = bind('GEOSGetNumInteriorRings', integer, ptr)
hole = bind('GEOSGetInteriorRingN', ptr, ptr,integer)
coordseq = bind('GEOSGeom_getCoordSeq', ptr, ptr)
coordsize = bind('GEOSCoordSeq_getSize', integer, ptr,c.POINTER(uint))
coordxy = bind('GEOSCoordSeq_getXY', integer, ptr,uint,c.POINTER(double),c.POINTER(double))


def winding(ring, x, y):
    a,b=ring,np.roll(ring,-1,axis=0)
    turn=(b[:,0]-a[:,0])*(y-a[:,1])-(x-a[:,0])*(b[:,1]-a[:,1])
    return np.count_nonzero((a[:,1]<=y)&(b[:,1]>y)&(turn>0))-np.count_nonzero(
        (a[:,1]>y)&(b[:,1]<=y)&(turn<0))


def coordinates(geometry, clockwise):
    seq=coordseq(geometry)
    n,x,y=uint(),double(),double()
    assert coordsize(seq,c.byref(n))
    result=[]
    for i in range(n.value-1):
        assert coordxy(seq,i,c.byref(x),c.byref(y))
        result.append((x.value,y.value))
    ring=np.asarray(result)
    xx,yy=ring.T
    signed=np.sum(xx*np.roll(yy,-1)-yy*np.roll(xx,-1))
    return ring if (signed<0)==clockwise else ring[::-1]


def filled_boundaries(rings):
    lines='MULTILINESTRING (' + ','.join(
        '('+','.join(f'{x:.8f} {y:.8f}' for x,y in np.vstack((r,r[0])))+')'
        for r in rings)+')'
    original=read_wkt(reader, lines.encode())
    assert original
    noded=union(original)
    destroy(original)
    assert noded
    faces=polygonize((ptr*1)(noded),1)
    destroy(noded)
    assert faces
    chosen=[]
    for i in range(size(faces)):
        face=child(faces,i)
        point=inside(face)
        x,y=double(),double()
        assert point and get_x(point,c.byref(x)) and get_y(point,c.byref(y))
        destroy(point)
        if sum(winding(r,x.value,y.value) for r in rings):
            chosen.append(clone(face))
    destroy(faces)
    assert chosen
    combined=collection(7,(ptr*len(chosen))(*chosen),len(chosen))
    final=union(combined)
    destroy(combined)
    assert final
    result=[]
    for i in range(size(final)):
        poly=child(final,i)
        result.append(coordinates(exterior(poly),True))
        result.extend(coordinates(hole(poly,j),False) for j in range(hole_count(poly)))
    destroy(final)
    return result
