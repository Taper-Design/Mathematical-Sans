"""Remove short backtracking segments from two subscript glyphs."""
import argparse
from array import array
from copy import deepcopy
from pathlib import Path
from fontTools.misc.roundTools import otRound
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates

out = Path(__file__).resolve().parent
name = 'MathematicalSans[wght].ttf'
source = out.parent / 'reproduced-latest' / name
# Keep the two end points of each replaced run.
runs = {
    '₆': [(1217, 1232), (2257, 2264), (2274, 2283), (2292, 2299), (2313, 2319)],
    '₉': [(90, 114), (1076, 1086), (1098, 1120)],
}


def repair(font, char, windows):
    n = font.getBestCmap()[ord(char)]
    glyf = font['glyf']
    glyph = glyf[n]
    assert all(flag == 1 for flag in glyph.flags)
    coords, controls = glyf._getCoordinatesAndControls(n, font['hmtx'].metrics)
    variations = font['gvar'].variations[n]
    removed = {i for a, b in windows for i in range(a + 1, b)}
    keep = [i for i in range(len(glyph.coordinates)) if i not in removed]
    assert all(end in keep for end in glyph.endPtsOfContours)
    index = {old: new for new, old in enumerate(keep)}
    ends = [index[i] for i in glyph.endPtsOfContours]
    glyph.coordinates = GlyphCoordinates([glyph.coordinates[i] for i in keep])
    glyph.flags = array('B', [1] * len(keep))
    glyph.endPtsOfContours = ends
    new_coords, new_controls = glyf._getCoordinatesAndControls(n, font['hmtx'].metrics)
    max_error = 0
    for variation in variations:
        old = deepcopy(variation)
        old.calcInferredDeltas(coords, controls.endPts)
        expected = [old.coordinates[i] for i in keep] + old.coordinates[-4:]
        variation.coordinates = [variation.coordinates[i] for i in keep] + variation.coordinates[-4:]
        result = deepcopy(variation)
        result.calcInferredDeltas(new_coords, new_controls.endPts)
        # Keep the neighboring interpolation runs intact by explicitly recording
        # only surviving points whose inferred delta changed.
        for i, (was, now) in enumerate(zip(expected, result.coordinates)):
            if was != now:
                variation.coordinates[i] = tuple(otRound(v) for v in was)
        result = deepcopy(variation)
        result.calcInferredDeltas(new_coords, new_controls.endPts)
        max_error = max(max_error, max(abs(a - b) for x, y in zip(expected, result.coordinates)
                                      for a, b in zip(x, y)))
        assert expected[-4:] == result.coordinates[-4:]
    print(char, len(removed), 'points removed; max retained-point delta change', max_error)
    return keep


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, default=source)
    parser.add_argument('--output', type=Path, default=out / 'mathematicalsans' / name)
    args = parser.parse_args()
    with TTFont(args.input, recalcTimestamp=False) as font:
        for char, windows in runs.items():
            repair(font, char, windows)
        font.save(args.output)
