# Mathematical Sans v1.012 RC1 — Source Sync 07 / Rendering QA
An internal, reproducible source checkpoint. Eleven editable quadratic UFO
masters now contain 1,175 glyphs (1,165 original plus 10 unencoded proportional
numeral components). Unicode coverage remains 1,000 encoded characters.
The approved Numeral Preview 03 is the comparison reference.

## Build
```sh
python -m pip install -r requirements.txt
bash build.sh
```
The final output is build/MathematicalSans[wght].ttf; a production-named test binary is
included under fonts/. This is still a release candidate, not a public release.
Remove previous installed versions before native installation tests to avoid conflicts.
Build logs and QA are included.

The full UFOs include the numeral components. The build creates a temporary
base-only copy for fontmake and extracts the new component positions and widths
from the actual masters. Six named master weights determine numeral
interpolation; the other five numeral positions are derived nodes checked
within one design unit. The original metrics/layout/metadata are restored
from editable JSON/TTX sidecars. The numeral substitutions and five pair
adjustments are compiled from sources/numeral-substitution.fea and
sources/numeral-kerning.fea and appended to the restored tables.

This approach preserves the original RC1 glyph-ID and variation-store contracts.
Original outline/metric edits or glyph additions may require updating the base
restoration sidecars; do not apply this recovery pipeline blindly to redesigned
base glyphs. Original layout is still low-level TTX rather than fully
reconstructed high-level UFO feature code.

## Checks
- All 11 UFO masters: 1,175 glyphs and 10 pnum component sources.
- Clean end-to-end source build succeeded.
- 21 sampled weights, 122 strings and 4 feature modes: 10,248
  HarfBuzz comparisons against Numeral Preview 03, all equal.
- GDEF, GPOS, GSUB, HVAR, hmtx, cmap, MVAR, STAT, avar and fvar are
  byte-identical to the approved numeral preview.
- Before sparse optimization: no topology mismatches; maximum
  point error 2 units, advance error 0, LSB error 1.
- After sparse optimization and ambiguity resolution: all 21 sampled weights,
  all 1,175 glyphs, zero point/advance/LSB differences, zero topology mismatches.
  All 10,248 HarfBuzz comparisons also match the approved preview.
- tnum remains the default equal-width numeral mode. pnum and the five approved
  pair adjustments are retained.

## Sparse variation reconstruction
The original support topology and IUP point masks are kept in
optimization/supports.json (not the original delta values). The optimization
solves for sparse integer variation coefficients from the actual 11 editable
UFO masters and checks the predicted master coordinates. 1,014 glyphs recover
through this sparse solve; 74 require no change. The remaining 87 are
rank-deficient, so their exact original tuple records are preserved in an
editable supplemental JSON sidecar. A SHA-256 fingerprint of the source
geometry, widths and encoding at every master guards each supplemental record:
a changed glyph causes the build to stop rather than silently override edits.
This is a hybrid recovery build, not a wholly UFO-native gvar generator.
Future design edits may require updating topology/metric/layout sidecars.

The integrated gvar drops from 1,475,648 to 700,336 bytes; the font drops from
1,733,124 to 957,812 bytes. See qa/optimized-geometry.json and
qa/optimized-shaping.json for comparisons against approved Preview 03.

## Remaining
Native Windows/browser testing, Google Fonts metadata/subset review, and vendor ID follow-up. No published
font or GitHub repository has been changed.
The older verify_metadata.py and verify_layout.py are base-only QA helpers.
Use verify_integrated.py and verify_build.py on the complete approved preview
and the integrated candidate (requires Linux libharfbuzz for shaping).

Restoration scripts export_masters.py and export_rc1_metrics.py are base-only;
import_numeral_masters.py adds the approved Preview 03 alternate components.

## Source Sync 07 finalization
Restored original production naming (version 1.012 remains unchanged), original
RC1 overlap flags on 181 simple and four composite glyphs, and smart dropout
control in the prep table. This is not full autohinting. No outlines, metrics,
substitutions, kerning, or variation coefficients were changed by finalization.
All 21 sampled weights / 1175 glyphs have zero point, advance and LSB delta
versus approved Numeral Preview 03. All 10,248 shaping comparisons match.
Fontspector v1.6.0: FATAL 0, ERROR 0, FAIL 0, WARN 3 (vendor ID, contour
counts, subset coverage). See qa/Fontspector-final.html.
FontBakery 1.1.0 Google Fonts profile (--skip-network): 236 check executions,
PASS 131, INFO 9, SKIP 93, WARN 3, FAIL/ERROR/FATAL 0. Warnings are
subset coverage, article not included in isolated QA folder, and vendor ID.
Clean end-to-end source build succeeded and the rebuilt binary was compared
against the exact tested binary; see qa/final-rebuild-comparison.json.
