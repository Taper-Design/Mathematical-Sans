# Mathematical Sans v1.012 RC1 — Source Sync 08 / Latin Plus
Internal checkpoint, not an official release. The 11 editable UFO masters
contain 1,217 glyphs, with 1,043 encoded Unicode characters. The extra Latin Plus
set is complete (GF Latin Core 319/319; GF Latin Plus add-on 110/110).
42 added glyphs and one additional Unicode alias (Ohm = Omega) are represented
in the actual UFO masters, not copied from a binary during building.
 
## Build
Use an isolated environment with the pinned requirements:
```sh
python -m pip install -r requirements.txt
bash build.sh
```
The final production-named candidate is build/MathematicalSans[wght].ttf.
The included fonts/ binary was the exact FontBakery test input. A separate
clean source rebuild matches all non-head tables byte for byte; timestamps
and checksum fields in head may differ. Optional HarfBuzz OT repacker
installations can change GPOS/GSUB binary serialization, so the clean
comparison used only the pinned build dependency environment.
 
The pre-existing Source Sync 07 hybrid build is retained: prepare_base.py
removes the Latin Plus additions and one alias before the recovered original
pipeline. It still uses legacy source-restoration sidecars as explained in
README-Source-Sync-07.md. assemble_latin_plus.py reads the actual appended UFOs,
compiles the 42 outlines and reconstructs integer variation coefficients from
six weight peaks (200/300/400/500/600/700). Five intermediate UFOs are derived
validation nodes; edit them consistently with the six peak masters.
The overlap-bit and glyph order/alias manifest is sources/latin-plus.json.
No original TTF or preview TTF is needed to build the final font.
 
## Verified
- The 11 source UFOs have 1,217 glyphs and 1,043 encodings each.
- All 42 added glyphs at all 11 masters: 0 point difference.
- Clean full source build succeeded; original Preview 03 glyf/gvar/hmtx/cmap,
  GPOS/GSUB/GDEF/HVAR/MVAR/STAT/avar/fvar and other tested tables match byte for byte.
- 21 sampled weights, 123 strings and four shaping modes: 10,332 HarfBuzz
  comparisons against the approved preview, all equal.
- FontBakery 1.1.0 Google Fonts profile (--skip-network):
  236 checks, PASS 130, INFO 9, SKIP 93, WARN 4, FAIL/ERROR/FATAL 0.
  Warnings: estimated mark U+212E outer contour direction (new), subset
  declarations, missing article in isolated QA directory, and vendor ID.
- Fontspector not rerun in this checkpoint: standalone executable unavailable.
  Native Windows test also remains pending.
 
## Next
Reverse both outlines of U+212E together to retain the filling appearance,
rerun checks, review actual Google Fonts metadata and vendor ID, and perform
Fontspector/native platform QA. The current mark is a design preview, not
certification of statutory packaging-mark geometry.
No published font or GitHub repository was changed.
