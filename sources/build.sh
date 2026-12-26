#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p build qa fonts
TOOLS=sources/build-tools
python "$TOOLS/prepare_base.py" sources build/base-sources build/numeral-plan.json
python -m fontmake -m build/base-sources/MathematicalSans.designspace -o variable \
 --output-path 'build/MathematicalSans-Recovery[wght].ttf' \
 --keep-direction --keep-overlaps --ttf-curves keep-quad --no-production-names \
 --no-subset --no-autohint --no-auto-use-my-metrics --validate-ufo
python "$TOOLS/restore_metrics.py" 'build/MathematicalSans-Recovery[wght].ttf' "$TOOLS/restore" 'build/MathematicalSans-Metrics[wght].ttf'
python "$TOOLS/restore_layout.py" 'build/MathematicalSans-Metrics[wght].ttf' "$TOOLS/restore" 'build/MathematicalSans-Layout[wght].ttf'
python "$TOOLS/restore_metadata.py" 'build/MathematicalSans-Layout[wght].ttf' "$TOOLS/restore" 'build/MathematicalSans-Metadata[wght].ttf'
python "$TOOLS/assemble_numerals.py" 'build/MathematicalSans-Metadata[wght].ttf' 'build/MathematicalSans-Substitution[wght].ttf' qa/numeral-assembly.json build/numeral-plan.json sources/numeral-substitution.fea
python "$TOOLS/assemble_kerning.py" 'build/MathematicalSans-Substitution[wght].ttf' 'build/MathematicalSansIntegratedPreview[wght].ttf' qa/numeral-kerning.json sources/numeral-kerning.fea
python "$TOOLS/optimization/optimize.py" 'build/MathematicalSansIntegratedPreview[wght].ttf' 'build/MathematicalSansSparsePreview[wght].ttf' sources "$TOOLS/optimization/supports.json" qa/sparse-recovery.json
python "$TOOLS/optimization/resolve_ambiguous.py" apply 'build/MathematicalSansSparsePreview[wght].ttf' 'build/MathematicalSansOptimizedPreview[wght].ttf' sources "$TOOLS/optimization/ambiguous-variations.json" qa/ambiguity-resolution.json
python "$TOOLS/finalize_release.py" 'build/MathematicalSansOptimizedPreview[wght].ttf' 'build/MathematicalSans-Base[wght].ttf' "$TOOLS/restore/overlap-flags.json" qa/finalization.json
python "$TOOLS/assemble_latin_plus.py" 'build/MathematicalSans-Base[wght].ttf' sources 'build/MathematicalSans-Pre-ANG[wght].ttf' qa/latin-plus-assembly.json
python "$TOOLS/correct_ang.py" 'build/MathematicalSans-Pre-ANG[wght].ttf' 'build/MathematicalSans[wght].ttf' "$TOOLS/ang-200-deltas.json"

# Publish only the final completed binary; intermediate files are not artifacts.
cp "build/MathematicalSans[wght].ttf" "fonts/.MathematicalSans-build.tmp"
mv -f "fonts/.MathematicalSans-build.tmp" "fonts/MathematicalSans[wght].ttf"
