# Mathematical Sans — v1.012 Release Candidate 1

Development preview, 24 December 2026 (Checkpoint 27).

Mathematical Sans is an original geometric sans serif typeface designed by
Takashi Nagai of TAPER.DESIGN in collaboration with AI.

- Variable weight axis: 200–700 (default 400), six named instances
- 1,000 encoded Unicode codepoints; 1,165 glyphs; 2,048 units per em
- TrueType variable font and WOFF for evaluation
- SIL Open Font License 1.1 (see OFL.txt)

Compared with the archived v1.009 stable version, the candidate expands Latin,
Greek and mathematical coverage, including fractions and integral symbols,
and refines spacing, kerning and variable-outline compatibility.

## Quality assurance

Fontspector v1.6.0 (Google Fonts profile, INFO, standalone TTF): FATAL 0,
ERROR 0, FAIL 0, WARN 3, INFO 8. The three remaining warning categories are
vendor ID, metadata subset coverage and recommended contour counts.
Vendor ID registration and the Google Fonts math subset question are pending.
The latest seven-glyph repair preserves the normalized outline across all
501 integer weights tested; its detailed results are in QA/.

This is a binary evaluation candidate, not a Google Fonts-approved release.
The older editable UFO and build files in the repository are not the complete
matching build sources for this candidate; source synchronization and further
review of known interpolation findings are still pending.
The existing v1.009 stable distribution remains unchanged.

Typeface website: https://taper.design/mathematical-sans
