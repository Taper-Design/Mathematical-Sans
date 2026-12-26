# Mathematical Sans — Google Fonts subsetting investigation
2026-12-26 / v1.012 RC1 Source Sync 09

## Decision
Keep the full 1,043-character, 1,217-glyph font and the metadata draft's
latin / latin-ext / greek / greek-ext / math / symbols / menu declarations.
Do not delete the 20 warned characters or declare unrelated scripts only to
work around the diagnostic. This is a QA investigation, not a new font build.
No upstream changes or issue comments were made.

## Evidence
gfsubsets 2025.11.4 and glyphsets 1.1.0 describe different things: delivery
subsets and design coverage respectively. Against the local delivery
definitions, 20 characters are not covered by the selected subset union.
The font itself has all 20 in its Unicode cmap.

- 9 combining marks, 3 spacing diacritics, 2 Latin letters, 4 symbols or
  punctuation marks, 2 layout separators.
- 8 of these are in GF Latin Core; 4 in GF Latin Plus add-on. Two are in
  GF Greek Plus. Thus the missing delivery coverage is not evidence that
  these characters should be removed from the font.
- GF Latin Core 319/319, GF Latin Plus 110/110, GF Greek Core 197/197.
  Greek Plus is partial (115/238), not a claim of complete Greek expansion.
- A local fontTools union subset with retained glyph IDs contains 1,023
  encoded characters. It is an intentionally simplified reproduction of the
  metadata warning, NOT a Google Fonts API production test.
- Across six weights (200, 300, 400, 500, 600, 700), 155 affected retained
  precomposed forms in NFC and NFD gave 1,860 comparisons. 1,752 match;
  108 cases (18 Greek NFD forms x 6 weights) contain .notdef in the
  simulated subset, versus zero in the original.
- 18 explicit probes x 6 weights: original has zero .notdef; simulated
  union has 96 .notdef cases. Lack of .notdef alone is not a claim of
  visual/mark positioning quality.
- No MATH table is present; this diagnostic concerns character coverage,
  not OpenType MATH or a complete math typesetting implementation.

## Recommended upstream action
Ask the onboarding maintainers to confirm current production subset ranges
and whether the 20 characters require changes to delivery definitions.
See qa/proposed-routing.csv for nonbinding proposed routing; no metadata
subset should be invented, and separators need a separate policy decision.
The explanatory message is in maintainer-note.md; do not post automatically.

Source/binary unchanged, SHA-256:
665a360853aa855ed7837cb76b33ac0637dc20acbe8e9d97db06a7212272b3d2

## Reproduction
Place this directory next to gf-metadata-draft and final-qa-deps from the
previous local workspace; run PYTHONPATH=final-qa-deps python gf-subset-review/audit.py
from the workspace root. The original TTF and dependency packages are not
duplicated in this ZIP. The simulation binary is in memory only, not for
distribution. Tables and report outputs are included.

References:
- https://github.com/googlefonts/glyphsets
- https://github.com/googlefonts/nam-files/issues/6
- https://github.com/fonttools/fontbakery/issues/4097
- https://googlefonts.github.io/gf-guide/metadata.html
