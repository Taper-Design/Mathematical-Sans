# Mathematical Sans

Geometry. Proportion. Continuity.

An original geometric sans-serif designed by Takashi Nagai of TAPER.DESIGN.
The upright variable font includes Latin and Greek letters, numerals, fractions,
currency and mathematical symbols, with proportional and tabular figures.
AI-assisted design prototyping and font engineering were used.

![Mathematical Sans specimen](documentation/article/specimen.png)

[Typeface samples and tester](https://taper.design/mathematical-sans/)

## ANG low-weight revision (2026-12-26)

This development branch preserves the submitted Sync 10 checkpoint on
`v1.012-rc1-sync10`. The approved A, N and G outline corrections affect
weight 200 and taper to zero at 300. The base masters are unchanged;
`sources/build.sh` applies the recorded variation deltas as a final step.
Weights 300–700 are unchanged, and character count, glyph count,
advance widths and numeric features are preserved. Composite glyphs
referencing the corrected bases inherit the low-weight adjustment.
The clean rebuild has identical gvar and decompiled GPOS/GSUB data;
raw layout serialization and head checksums can differ. See
[ANG correction QA](qa/ang-correction.json). The offline FontBakery 1.1.0 Google Fonts profile rerun (235 checks,
network skipped, date_added excluded pending onboarding) returned 176 PASS,
49 SKIP, 8 INFO, 2 WARN and no FAIL, FATAL or ERROR. A separate matched
comparison of 238 check executions found no changed statuses. The existing
subset coverage and vendor-ID warnings remain. See
[ANG regression QA](qa/ang-regression-qa.json). Fresh native Windows and
Fontspector testing are pending. This is not a new release
or a Google Fonts acceptance claim. The specimen and Sync 10 baseline
records below remain historical.

## Build from source

The v1.012 RC1 Source Sync 10 candidate is an upstream-layout preparation
of the verified Sync 09 font. Use Python 3.12 in an isolated virtual
environment:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
bash sources/build.sh
```

The final variable TTF is `fonts/MathematicalSans[wght].ttf`. The root
`build.sh` is a compatibility wrapper. Intermediate artifacts are generated
in `build/` (ignored by Git), and QA records in `qa/`. A failed build
does not overwrite the existing final font.

### Why a build script?

The Google Fonts upstream guide allows either a builder config.yaml or a
build.sh when a custom build is required. Mathematical Sans uses fontmake
followed by project-specific fontTools restoration and assembly steps.
A plain gftools builder configuration that compiles the full designspace
directly would bypass those steps. This project therefore uses
`sources/build.sh` as its one-command entry point, not a misleading
untested config.yaml. gftools builder is not a tested dependency for
this checkpoint.

### Source organization

- `sources/`: eleven editable UFOZ masters, designspace, numeral feature
  sources, Latin Plus assembly definitions.
- `sources/build-tools/`: rebuild scripts, restoration and optimization
  sidecars, and historical migration/verification helpers. Only the
  explicit scripts called by build.sh are required for the build.
- `fonts/`: final variable TTF.
- `qa/`: clean build log and reproducibility verification.
- `documentation/`: technical records and subset audit.
  Historical Sync 07–09 documentation refers to its original file paths.

The custom pipeline is a hybrid source recovery build, not a wholly
UFO-native reconstruction. Low-level TTX/JSON sidecars preserve exact
layout, metrics and sparse variation details. Base design edits can
require updating sidecars; consult the historical documentation.
Do not run one-time migration scripts on already migrated sources.

## Candidate status

1,043 encoded characters; 1,217 glyphs. Weight 200–700, default 400.
GF Latin Core 319/319, Latin Plus add-on 110/110, Greek Core 197/197,
as tested using glyphsets 1.1.0. The 20-codepoint delivery-subset
warning is documented, not hidden by unrelated script declarations.
Earlier Sync 10 proof records are historical; current ANG offline QA
is linked above. Native Windows tests have not been repeated. Vendor ID and Google Fonts onboarding
remain pending. No adoption or release is claimed.

Apart from the ANG low-weight correction described above, the Sync 10
geometry and font data are preserved. Dependencies are pinned to the observed local tool
versions; an independent fresh pip installation and hosted CI were not
performed in this environment.

## Links

- https://taper.design/mathematical-sans/
- https://github.com/Taper-Design/Mathematical-Sans
- https://github.com/google/fonts/issues/11731
- https://googlefonts.github.io/gf-guide/upstream.html

## License

Font software: SIL Open Font License, version 1.1. See [OFL.txt](OFL.txt).

Specimen image: © 2026 Takashi Nagai / TAPER.DESIGN, licensed under
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
See [image-license.txt](documentation/image-license.txt).

## Sync 10 baseline rebuild

With an empty build/ and fonts/ directory, the new sources/build.sh
successfully reproduced all 21 raw non-head sfnt tables, with identical
glyph order. The head table also matches when only checksumAdjustment
and the creation/modification timestamps are masked. Original source
tree: 13,446 files compared byte for byte, zero differences. See
qa/rebuild-verification.json and qa/source-comparison.json for exact
table hashes. The compact UFOZ GitHub build is separately verified in qa/github-rebuild-verification.json.
