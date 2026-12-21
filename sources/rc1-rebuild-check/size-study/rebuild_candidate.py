"""Rebuild the current lightweight candidate from the staged RC 1 rebuild or the five UFOZ sources."""
import argparse
import json
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from fontTools.ttLib import TTFont

from compose_glyph import compose

NAME = 'MathematicalSans[wght].ttf'
EXPECTED_SHA256 = '840589b56d3c160a39bd322da9ab207b8d4a07527902094e02fc9bd73eb5bd56'
STAGES = (
    ('digit8', 'simplify.py', ()),
    ('four-glyphs', 'simplify.py', ()),
    ('top-three', 'simplify.py', ()),
    ('composite-O-dieresis', 'build.py', ()),
    ('composite-O-candidate', 'build.py', ()),
    ('composite-O-grave-acute-macron', 'build.py', ('ÒÓŌ',)),
    ('subscript-eight-candidate', 'build.py', ('₈',)),
    ('composite-e-candidate', 'build.py', ('ëé',)),
    ('composite-e-grave-circumflex-macron', 'build.py', ('èêē',)),
    ('composite-e-dot-caron-candidate', 'build.py', ('ėě',)),
    ('composite-g-batch', 'build.py', ('ġĝǵ',)),
    ('composite-S-batch', 'build.py', ('ŚŜŠ',)),
    ('composite-a-ring-dieresis-candidate', 'build.py', ('åä',)),
    ('composite-a-grave-acute-macron', 'build.py', ('àáā',)),
    ('composite-a-circumflex-caron-candidate', 'build.py', ('âǎ',)),
    ('composite-lower-s-batch', 'build.py', ('śŝš',)),
    ('composite-lower-s-below', 'build.py', ('şș',)),
    ('composite-U-upper-batch', 'build.py', ('ÙÚŪ',)),
    ('composite-U-circumflex-dieresis-ring', 'build.py', ('ÛÜŮ',)),
    ('composite-U-doubleacute-caron-candidate', 'build.py', ('ŰǓ',)),
    ('composite-lower-u-candidate', 'build.py', ('ůüűǔûúùū',)),
    ('C-base-trial', 'simplify.py', ()),
    ('composite-C-simplified', 'build.py', ('ĆČĊ',)),
    ('c-base-trial', 'simplify.py', ()),
    ('composite-C-c-remainder', 'build.py', ('ÇĈçċĉčć',)),
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path, help='New output TTF path')
    parser.add_argument('--checkpoint', action='store_true', help='Rebuild the earlier 3.47 MB checkpoint')
    parser.add_argument('--before-crossing-repair', action='store_true',
                        help='Rebuild the initial 3.35 MB RC 2 candidate')
    parser.add_argument('--before-breve-repair', action='store_true',
                        help='Rebuild the RC 2 candidate before the breve repair')
    parser.add_argument('--fontmake', type=Path, help='Rebuild from UFOZ using this fontmake executable')
    args = parser.parse_args()
    fontmake = args.fontmake.resolve(strict=True) if args.fontmake else None
    study = Path(__file__).resolve().parent
    workspace = study.parent
    if args.output.exists():
        parser.error('Choose a new output path.')
    with TemporaryDirectory(prefix='ms-lightweight-rebuild-') as temp:
        work = Path(temp)
        if fontmake:
            source_root = work / 'source'
            source_root.mkdir()
            sources = Path('release-1009-public/upload/sources')
            shutil.copytree(workspace.parent / sources, work / sources)
            for folder in workspace.glob('vf-*-1010'):
                scripts = list(folder.glob('*.py'))
                if scripts:
                    destination = work / folder.name
                    destination.mkdir()
                    for script in scripts:
                        shutil.copyfile(script, destination / script.name)
            shutil.copyfile(workspace / 'rebuild.py', source_root / 'rebuild.py')
            subprocess.run([sys.executable, str(source_root / 'rebuild.py'), str(fontmake)], check=True)
            baseline = work / 'mathematicalsans'
            baseline.mkdir()
            # Fontmake and the RC build timestamp their output at generation time.
            # Use the archived RC timestamps to reproduce the archived candidate bytes.
            with TTFont(source_root / 'vf-outline-qa-1010' / NAME, recalcTimestamp=False) as font:
                font['head'].created = 3880569475
                font['head'].modified = 3880570485
                font.save(baseline / NAME)
            masters = Path('release-1009-public/upload/fonts')
            shutil.copytree(source_root / masters, work / masters)
        else:
            for folder in ('mathematicalsans', 'release-1009-public/upload/fonts'):
                shutil.copytree(workspace / folder, work / folder)
        for stage, script, flags in STAGES:
            target = work / 'size-study' / stage
            target.mkdir(parents=True)
            shutil.copyfile(study / stage / script, target / script)
            print(f'Building {stage}', flush=True)
            subprocess.run([sys.executable, str(target / script), *flags], check=True)
        previous = target / NAME
        batches = json.loads((study / 'component_batches.json').read_text())
        for batch, glyphs in batches.items():
            print(f'Building {batch}', flush=True)
            target = work / 'size-study' / batch
            target.mkdir()
            with TTFont(previous, recalcTimestamp=False) as font:
                for char, base, dx, dy in glyphs:
                    compose(font, char, base, dx, dy)
                previous = target / NAME
                font.save(previous)
        expected = EXPECTED_SHA256
        if not args.checkpoint:
            packed = work / 'packed.ttf'
            subprocess.run([sys.executable, str(study / 'pack_deltas.py'), str(previous), str(packed)], check=True)
            previous = packed
            latest = json.loads((study / 'latest_component_batches.json').read_text())
            for batch, glyphs in latest['batches'].items():
                print(f'Building {batch}', flush=True)
                with TTFont(previous, recalcTimestamp=False) as font:
                    for char, base in glyphs:
                        compose(font, char, base, 0, 0)
                    previous = work / f'{batch}.ttf'
                    font.save(previous)
            expected = latest['sha256']
            if not args.before_crossing_repair:
                repaired = work / 'crossing-repair.ttf'
                subprocess.run([sys.executable, str(study / 'subscript-crossing-repair' / 'repair.py'),
                                '--input', str(previous), '--output', str(repaired)], check=True)
                previous = repaired
                repair_report = json.loads((study / 'subscript-crossing-repair' / 'Dense-Summary.json').read_text())
                expected = repair_report['sha256']
                if not args.before_breve_repair:
                    aligned = work / 'breve-repair.ttf'
                    breve = study / 'breve-final-trial'
                    subprocess.run([sys.executable, str(breve / 'simplify.py'),
                                    '--input', str(previous), '--output', str(aligned)], check=True)
                    previous = aligned
                    expected = json.loads((breve / 'Summary.json').read_text())['sha256']
        rebuilt = previous.read_bytes()
        digest = sha256(rebuilt).hexdigest()
        if digest != expected:
            raise SystemExit(f'Rebuilt font differs from the verified candidate; SHA-256 {digest}')
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open('xb') as file:
            file.write(rebuilt)
        print(f'Exact match: {len(rebuilt):,} bytes, SHA-256 {digest}')


if __name__ == '__main__':
    main()
