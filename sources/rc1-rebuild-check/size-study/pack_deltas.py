"""Repack gvar tuples only when their fully expanded deltas remain identical."""
from copy import deepcopy
from pathlib import Path
import sys

from fontTools.ttLib import TTFont
from fontTools.varLib.iup import iup_delta_optimize

source, target = map(Path, sys.argv[1:])
with TTFont(source, recalcTimestamp=False) as font:
    glyf = font['glyf']
    metrics = font['hmtx'].metrics
    changed = 0
    for index, (name, variations) in enumerate(font['gvar'].variations.items()):
        coords, controls = glyf._getCoordinatesAndControls(name, metrics)
        for variation in variations:
            candidate = deepcopy(variation)
            candidate.calcInferredDeltas(coords, controls.endPts)
            expected = list(candidate.coordinates)
            packed = iup_delta_optimize(expected, coords, controls.endPts, tolerance=0)
            if glyf[name].isComposite() and all(delta is None for delta in packed):
                packed[0] = (0, 0)
            if any(delta is not None and any(value != int(value) for value in delta) for delta in packed):
                continue
            candidate.coordinates = [None if delta is None else tuple(map(int, delta)) for delta in packed]
            if candidate.coordinates == variation.coordinates:
                continue
            tags = sorted(variation.axes)
            original_size = sum(map(len, variation.compile(tags)))
            candidate_size = sum(map(len, candidate.compile(tags)))
            if candidate_size >= original_size:
                continue
            expanded = deepcopy(candidate)
            expanded.calcInferredDeltas(coords, controls.endPts)
            if expanded.coordinates == expected:
                variation.coordinates = candidate.coordinates
                changed += 1
        if index % 100 == 99:
            print(index + 1, 'glyphs checked', changed, 'tuples repacked', flush=True)
    font.save(target)
print('Tuples repacked:', changed)
