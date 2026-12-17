# Mathematical Sans — editable UFO sources

Version 1.008: five UFO 3 archives (ExtraLight 200, Light 300, Regular 400, Medium 500, Bold 700).

The release_metadata.py script also reapplies the approved e, B, comma, semicolon, G-junction, J curve, K junction, Medium 8 and Medium outline cleanup corrections in all five weights when building from the original HTML/Python source.

These are editable interchange exports from the generated TTFs. The original HTML and Python design/build sources remain part of the project. Preserve them.

## Export

From the five fully generated and version-normalized TrueType files, run:

```sh
python sources/release_metadata.py --fonts-dir fonts
python sources/export_ufo.py --fonts-dir fonts --output-dir sources
```

Requires FontTools. The export verifies the round trip of outlines, components, horizontal advances and Unicode mapping and compiles the OpenType feature file. Each weight has 490 glyphs and 372 encoded code points. Kerning, mark positioning and contextual accent substitutions are preserved in the UFO source features. The exporter derives the UFO version from the TTF head revision.

## Build candidates

```sh
python -m pip install fontmake
python sources/build_from_ufo.py
```

The candidate TTFs are written to ufo-build/, not the reference fonts/ folder. The script checks coverage, widths, weight class and the presence of layout features. Version 1.008 removes tiny self-intersecting loops in 19 additional Medium glyph outlines; the earlier ExtraLight K, Medium 8, capital J and G corrections are retained. Accented composites inherit the corrected base glyphs. All other glyph records, character coverage and advances are unchanged from 1.004. Previous e, B, comma and semicolon corrections are retained. Rerun both QA workflows before release. Inspect the candidate fonts and Fontspector results before replacing reference binaries.

The Medium face can be regenerated from Regular and Bold using build_medium.py (Linux with FreeType 2 and FontTools).

License: SIL Open Font License 1.1 (OFL.txt).
