from array import array
from pathlib import Path
import argparse
import json

import numpy as np
from fontTools.ttLib import TTFont
from fontTools.misc.roundTools import otRound
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates

out = Path(__file__).resolve().parent
source = out.parent / 'reproduced-with-dense-crossing-repair' / 'MathematicalSans[wght].ttf'
parser = argparse.ArgumentParser(description='Simplify only the breve contour of Ŏ.')
parser.add_argument('--input', type=Path, default=source)
parser.add_argument('--output', type=Path, default=out / 'mathematicalsans' / source.name)
args = parser.parse_args()
source = args.input
font = TTFont(source, recalcTimestamp=False)
tolerance = 2.0

def retain(points):
    keep = {0, points.shape[1] - 1, *points.argmin(axis=1).ravel(), *points.argmax(axis=1).ravel()}
    landmarks = sorted(keep)
    pending = list(zip(landmarks, landmarks[1:]))
    while pending:
        left, right = pending.pop()
        if right - left < 2:
            continue
        chord = points[:, right] - points[:, left]
        offsets = points[:, left + 1:right] - points[:, left:left+1]
        denom = np.square(chord).sum()
        position = np.einsum('kni,ki->n', offsets, chord) / denom if denom else np.zeros(right-left-1)
        position = np.clip(position, 0, 1)
        error = np.linalg.norm(offsets - chord[:,None] * position[None,:,None], axis=2).max(axis=0)
        pivot = int(error.argmax())
        if error[pivot] > tolerance or np.any(np.diff(position)<0):
            mid = left + pivot + 1
            keep.add(mid)
            pending.extend(((left, mid), (mid, right)))
    return sorted(keep)

def simplify(char):
    name = font.getBestCmap()[ord(char)]
    table = font['glyf']
    glyph = table[name]
    assert all(flag == 1 for flag in glyph.flags)
    coords, controls = table._getCoordinatesAndControls(name, font['hmtx'].metrics)
    variations = font['gvar'].variations[name]
    weights = (200, 300, 400, 500, 700)
    master_coords = []
    for weight in weights:
        glyphset = font.getGlyphSet(location={'wght':weight})
        from fontTools.pens.recordingPen import RecordingPen
        pen = RecordingPen()
        glyphset[name].draw(pen)
        master_coords.append([args[0] for cmd,args in pen.value if cmd in ('moveTo','lineTo')])
    points = np.asarray(master_coords, dtype=float)
    assert points.shape == (5, len(glyph.coordinates), 2)
    from copy import deepcopy
    expanded = [deepcopy(v) for v in variations]
    for v in expanded:
        v.calcInferredDeltas(coords, controls.endPts)

    selected, ends = [], []
    start=0
    for end in glyph.endPtsOfContours:
        ring = points[:, start:end+1]
        ring = np.concatenate((ring, ring[:, :1]), axis=1)
        kept = retain(ring)[:-1] if start == glyph.endPtsOfContours[-2]+1 else list(range(end-start+1))
        assert len(kept)>=3
        selected.extend(start+i for i in kept)
        ends.append(len(selected)-1)
        start=end+1
    before=len(glyph.coordinates)
    glyph.coordinates=GlyphCoordinates([glyph.coordinates[i] for i in selected])
    glyph.flags=array('B',[1]*len(selected))
    glyph.endPtsOfContours=ends
    accent_start = controls.endPts[-2] + 1
    for variation, original in zip(variations, expanded):
        variation.coordinates = [
            variation.coordinates[i] if i < accent_start else tuple(map(otRound, original.coordinates[i]))
            for i in selected
        ] + variation.coordinates[-4:]
    return before, len(selected)

counts = {}
for char in 'Ŏ':
    counts[char] = simplify(char)
    print(char, counts[char], flush=True)
target = args.output
font.save(target)
result = {'glyph_point_counts': counts, 'before_bytes': source.stat().st_size,
          'after_bytes': target.stat().st_size, 'master_tolerance_units': tolerance}
(out / 'Simplification.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
print(result)
