from array import array
from copy import deepcopy
from pathlib import Path
from string import ascii_letters, digits
from scipy.optimize import linear_sum_assignment
import json

from remove_spurs import remove_spurs
import numpy as np
from fontTools import subset, varLib
from fontTools.designspaceLib import AxisDescriptor, DesignSpaceDocument, SourceDescriptor
from fontTools.misc.roundTools import otRound
from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
from fontTools.ttLib.tables.ttProgram import Program
from fontTools.varLib.instancer import instantiateVariableFont

OUT = Path(__file__).resolve().parent
ROOT = OUT.parent / 'release-1009-public/upload/fonts'
WEIGHTS = dict(ExtraLight=200, Light=300, Regular=400, Medium=500, Bold=700)

class OutlinePen(BasePen):
    def __init__(self, glyph_set):
        super().__init__(glyph_set)
        self.rings = []

    def _moveTo(self, point):
        self.rings.append([point])

    def _lineTo(self, point):
        if point != self.rings[-1][-1]:
            self.rings[-1].append(point)

    def _qCurveToOne(self, control, end):
        start = np.array(self._getCurrentPoint())
        control, end = np.array(control), np.array(end)
        for t in np.linspace(0, 1, 17)[1:]:
            self._lineTo(tuple((1-t)**2 * start + 2*t*(1-t) * control + t*t * end))

    def _closePath(self):
        if self.rings[-1][0] == self.rings[-1][-1]:
            self.rings[-1].pop()

    _endPath = _closePath


def parameterize(ring):
    closed = np.vstack([ring, ring[0]])
    t = np.r_[0., np.cumsum(np.linalg.norm(np.diff(closed, axis=0), axis=1))]
    return closed, t / t[-1]


def sample(curve, at):
    points, t = curve
    return np.column_stack([np.interp(at, t, points[:, axis]) for axis in (0, 1)])


def area(ring):
    x,y = ring.T
    return np.sum(x*np.roll(y,-1) - y*np.roll(x,-1))


def normalized(points):
    return (points-points.mean(axis=0)) / np.sqrt(np.mean(np.sum((points-points.mean(axis=0))**2, axis=1)))


def align_ring(reference, candidate):
    if np.sign(area(reference)) != np.sign(area(candidate)):
        candidate = candidate[::-1]
    times = np.arange(64) / 64
    target = normalized(sample(parameterize(reference), times))
    def cost(shift):
        ring = np.roll(candidate, -shift, axis=0)
        return np.sum((target-normalized(sample(parameterize(ring),times)))**2)
    return np.roll(candidate, -min(range(len(candidate)), key=cost), axis=0)


def center(ring):
    return (ring.min(axis=0)+ring.max(axis=0))/2


def aligned_outlines(masters, name, *, fill=False, keep_base_g=False):
    rings_by_master = []
    for font in masters:
        pen = OutlinePen(font.getGlyphSet())
        font['glyf'][name].draw(pen, font['glyf'])
        rings = [np.asarray(ring) for ring in pen.rings]
        if keep_base_g:
            base = font['glyf']['G']
            assert base.numberOfContours == 1
            rings[0] = np.asarray(list(base.coordinates))
        rings_by_master.append(filled_boundaries(rings) if fill else rings)
    aligned = [rings_by_master[0]]
    for candidate in rings_by_master[1:]:
        previous = aligned[-1]
        if len(candidate) != len(previous):
            raise ValueError('different contour counts')
        previous_centers = np.asarray([center(ring) for ring in previous])
        candidate_centers = np.asarray([center(ring) for ring in candidate])
        cost = np.sum((previous_centers[:,None] - candidate_centers[None,:])**2, axis=2)
        _, order = linear_sum_assignment(cost)
        aligned.append([b if keep_base_g and i==0 else align_ring(a,b)
                        for i,(a,b) in enumerate(zip(previous,[candidate[j] for j in order]))])
    result = [[] for _ in masters]
    for index,rings in enumerate(zip(*aligned)):
        if keep_base_g and index==0:
            for glyph, ring in zip(result,rings):
                glyph.append(np.asarray(ring,dtype=np.int64))
            continue
        curves = [parameterize(ring) for ring in rings]
        locations = np.unique(np.concatenate([t[:-1] for _,t in curves]))
        for glyph,curve in zip(result,curves):
            glyph.append(np.floor(sample(curve,locations)+.5).astype(np.int64))
    return result


def brace_outlines(masters, name):
    landmarks = [
        (0,106,107,235,236,364,365),
        (0,102,103,231,232,360,361),
        (0,97,98,226,227,355,356),
        (0,97,98,226,227,355,356),
        (0,89,90,218,219,347,348),
    ]
    rings = [np.asarray(list(font['glyf'][name].coordinates)) for font in masters]
    result = [[] for _ in masters]
    for i in range(len(landmarks[0])):
        runs = []
        for ring, indices in zip(rings, landmarks):
            start = indices[i]
            stop = indices[i+1] if i+1 < len(indices) else len(ring)
            run = np.vstack((ring[start:stop], ring[stop % len(ring)]))
            run = run[np.r_[True,np.any(np.diff(run,axis=0)!=0,axis=1)]]
            t = np.r_[0.,np.cumsum(np.linalg.norm(np.diff(run,axis=0),axis=1))]
            runs.append((run,t/t[-1]))
        locations = np.unique(np.concatenate([t[:-1] for _,t in runs]))
        for ring,run in zip(result,runs):
            ring.extend(np.floor(sample(run,locations)+.5).astype(np.int64))
    return [[np.asarray(ring)] for ring in result]


def write_outlines(masters, name, outlines):
    for font,rings in zip(masters,outlines):
        glyph=font['glyf'][name]
        if glyph.isComposite():
            del glyph.components
            glyph.program=Program()
        glyph.numberOfContours=len(rings)
        glyph.coordinates=GlyphCoordinates([tuple(p) for ring in rings for p in ring])
        glyph.endPtsOfContours=list(np.cumsum([len(ring) for ring in rings])-1)
        glyph.flags=array('B',[1]*len(glyph.coordinates))


def crossing(rings):
    a = np.concatenate(rings)
    b = np.concatenate([np.roll(ring,-1,axis=0) for ring in rings])
    low,high=np.minimum(a,b),np.maximum(a,b)
    for start in range(0,len(a),128):
        stop=min(start+128,len(a))
        possible=(low[start:stop,None,0]<=high[None,:,0]) & (high[start:stop,None,0]>=low[None,:,0])
        possible&=(low[start:stop,None,1]<=high[None,:,1]) & (high[start:stop,None,1]>=low[None,:,1])
        possible&=np.arange(start,stop)[:,None]<np.arange(len(a))[None,:]
        i,j=np.nonzero(possible)
        i+=start
        def side(u,v,p):
            v,p=v-u,p-u
            return v[...,0]*p[...,1]-v[...,1]*p[...,0]
        if np.any((side(a[i],b[i],a[j])*side(a[i],b[i],b[j])<0) &
                  (side(a[j],b[j],a[i])*side(a[j],b[j],b[i])<0)):
            return True
    return False

