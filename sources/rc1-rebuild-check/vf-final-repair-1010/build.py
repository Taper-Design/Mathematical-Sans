from array import array
from copy import deepcopy
from pathlib import Path
from string import ascii_letters, digits
from scipy.optimize import linear_sum_assignment
import json
from union_outlines import filled_boundaries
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


masters = [TTFont(ROOT/f'MathematicalSans-{style}.ttf') for style in WEIGHTS]
cmap = masters[0].getBestCmap()
included, excluded = ' ', {}
previous = json.loads((OUT/'Base-Coverage.json').read_text())
included = previous['included']
targets = ''.join(chr(cp) for cp in sorted(cmap) if chr(cp) not in included)
already_screened = set(included)
base_variable = TTFont(OUT/'Base-Variable.ttf')
for master, weight in zip(masters, WEIGHTS.values()):
    instance = instantiateVariableFont(base_variable, {'wght':weight}, inplace=False)
    for name in instance.getGlyphOrder():
        master['glyf'][name] = deepcopy(instance['glyf'][name])
        master['hmtx'][name] = instance['hmtx'][name]
base_variable.close()
for char in targets:
    name = cmap.get(ord(char))
    if name is None:
        excluded[char] = 'not encoded in the masters'
        continue
    if all(font['glyf'][name].numberOfContours == 0 for font in masters):
        included += char
        continue
    if char in 'ĄĮį':
        # Keep the intended base/ogonek overlap as a composite. Its components
        # are independently screened and the original offsets remain variable.
        components = [font['glyf'][name].components for font in masters]
        assert all([part.glyphName for part in parts] == [part.glyphName for part in components[0]]
                   for parts in components)
        for parts in components:
            parts[0].flags |= 0x0400
        included += char
        print(char,end='',flush=True)
        continue
    if char in '©®':
        symbol = 'C' if char == '©' else 'R'
        circle = 'circle.00A9' if char == '©' else 'circle.00AE'
        circles = aligned_outlines(masters, circle)
        write_outlines(masters,circle,circles)
        # Preserve the ring and letter as separate components, reducing the
        # registered letter slightly to provide clearance at heavy weights.
        for font in masters:
            part = font['glyf'][name].components[1]
            assert part.glyphName == symbol
            if char == '®':
                base = font['glyf'][symbol]
                x,y = zip(*base.coordinates)
                scale = part.transform[0][0]
                target = 0.52
                part.x += otRound((min(x)+max(x))/2*(scale-target))
                part.y += otRound((min(y)+max(y))/2*(scale-target))
                part.transform = [[target,0],[0,target]]
        ring_sets = []
        for font in masters:
            coords, ends, _ = font['glyf'][name].getCoordinates(font['glyf'])
            starts = [0] + [end+1 for end in ends[:-1]]
            ring_sets.append([np.floor(np.asarray(list(coords[start:end+1]))+.5)
                              .astype(np.int64) for start,end in zip(starts,ends)])
        probes = [ring_sets[0]]
        for left,right in zip(ring_sets,ring_sets[1:]):
            probes.extend([[np.floor(u+(v-u)*t+.5).astype(np.int64) for u,v in zip(left,right)]
                           for t in (.25,.5,.75,1)])
        if any(crossing(rings) for rings in probes):
            excluded[char]='circle and letter intersect at a sampled weight'
        else:
            included+=char
            print(char,end='',flush=True)
        continue
    try:
        outlines = (brace_outlines(masters,name) if char in '{}' else
                    aligned_outlines(masters,name,fill=char=='ϗ'))
    except (ValueError, AttributeError, AssertionError) as exc:
        excluded[char]=str(exc)
        continue
    probes = [outlines[0]]
    for left,right in zip(outlines,outlines[1:]):
        probes.extend([[np.floor(u+(v-u)*t+.5).astype(np.int64) for u,v in zip(left,right)]
                       for t in (.25,.5,.75,1)])
    if any(crossing(rings) for rings in probes):
        excluded[char]='strict segment crossing at a sampled weight'
        continue
    write_outlines(masters,name,outlines)
    included+=char
    print(char,end='',flush=True)

ds=DesignSpaceDocument()
axis=AxisDescriptor()
axis.name,axis.tag,axis.minimum,axis.default,axis.maximum='Weight','wght',200,400,700
ds.addAxis(axis)
for (style,weight),font in zip(WEIGHTS.items(),masters):
    for tag in ('GSUB','GPOS','GDEF','kern','DSIG'):
        if tag in font:
            del font[tag]
    options=subset.Options()
    options.hinting=False
    options.glyph_names=True
    options.notdef_outline=True
    sub=subset.Subsetter(options=options)
    sub.populate(text=included)
    sub.subset(font)
    for record in font['name'].names:
        record.string=record.toUnicode().replace('Mathematical Sans','Mathematical Variable Study').replace('MathematicalSans','MathematicalVariableStudy')
    source=SourceDescriptor()
    source.name,source.font,source.location=style,font,{'Weight':weight}
    ds.addSource(source)
    instance=ds.newInstanceDescriptor()
    instance.name,instance.familyName,instance.styleName,instance.location=style,'Mathematical Variable Study',style,{'Weight':weight}
    ds.addInstance(instance)
semibold=ds.newInstanceDescriptor()
semibold.name,semibold.familyName,semibold.styleName='SemiBold','Mathematical Variable Study','SemiBold'
semibold.location={'Weight':600}
ds.addInstance(semibold)
ds.instances.sort(key=lambda instance: instance.location['Weight'])
vf,_,_=varLib.build(ds)
path=OUT/'MathematicalVariableStudy.ttf'
vf.save(path)
vf=TTFont(path)
assert set(vf.getBestCmap())==set(map(ord,included))
for source in ds.sources:
    instance=instantiateVariableFont(vf,{'wght':source.location['Weight']},inplace=False)
    for name in instance.getGlyphOrder():
        assert instance['hmtx'][name][0]==source.font['hmtx'][name][0],name
        a=instance['glyf'][name].getCoordinates(instance['glyf'])[0]
        b=source.font['glyf'][name].getCoordinates(source.font['glyf'])[0]
        assert len(a)==len(b) and all(max(abs(x-u),abs(y-v))<=1 for (x,y),(u,v) in zip(a,b)),name
vf.close()
from preserve_base import preserve_base
preserve_base(path, OUT/'Base-Variable.ttf')
(OUT/'Coverage.json').write_text(json.dumps(dict(included=included,excluded=excluded),ensure_ascii=False,indent=2)+'\n')
print('\n',len(included),excluded)
