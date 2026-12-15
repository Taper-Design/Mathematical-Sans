# Mathematical Sans — editable UFO sources

Four UFO 3 archives (`.ufoz`) representing the generated ExtraLight (200), Light (300), Regular (400) and Bold (700) fonts.

These archives are editable interchange exports from the current generated TTFs, not a claim that UFO was the original design format. The original HTML and Python design/build files remain the upstream development sources. Do not remove them.

## Export

From the original project's fully built and metadata-fixed TTF files, run:

```sh
python sources/export_ufo.py --fonts-dir fonts --output-dir sources
```

Requires FontTools. The exporter checks the round trip of each glyph's outline, components, horizontal advance and Unicode mapping, and compiles its OpenType feature file. There are 490 glyphs and 372 encoded code points per weight. The existing kerning, mark positioning and contextual accent substitutions are represented in the UFO feature files.

## Build candidates

```sh
python -m pip install fontmake
python sources/build_from_ufo.py
```

This writes candidate binaries to `ufo-build/`, not to the tested reference `fonts/` folder. The build script checks character coverage, advances, weight and the presence of the layout features. Fontmake itself could not be installed in the export environment; its output has not yet been tested. Before adopting this build path, run it in CI, inspect outlines and shaping and run the Google Fonts profile of Fontspector on the output. The original working TTF build is kept unchanged.

Licensed under the project's SIL Open Font License 1.1 (see root OFL.txt).
