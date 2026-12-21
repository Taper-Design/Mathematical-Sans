from pathlib import Path
import shutil
import subprocess
import sys

from fontTools.ttLib import TTFont

work = Path(__file__).resolve().parent
root = work.parent
masters = work / 'release-1009-public/upload/fonts'
masters.mkdir(parents=True, exist_ok=True)
for style in ('ExtraLight', 'Light', 'Regular', 'Medium', 'Bold'):
    stem = f'MathematicalSans-{style}'
    target = masters / f'{stem}.ttf'
    if not target.exists():
        ufo = root / 'release-1009-public/upload/sources' / f'{stem}.ufoz'
        subprocess.run([sys.argv[1], '-u', str(ufo), '-o', 'ttf', '--keep-overlaps',
                        '--keep-direction', '--no-production-names', '--output-path', str(target)], check=True)

stages = (
    ('math', 'build.py', False, False),
    ('greek', 'build.py', False, True),
    ('latin', 'build.py', False, True),
    ('latin-extended', 'build.py', False, True),
    ('full-screen', 'build.py', True, True),
    ('repair', 'build.py', True, True),
    ('final-repair', 'build.py', True, True),
    ('complete', 'build.py', True, True),
    ('stroke', 'repair.py', True, False),
    ('layout', 'build_layout.py', True, False),
    ('release-candidate', 'finalize_names.py', True, False),
    ('outline-qa', 'clean_duplicates.py', True, False),
)
previous = coverage = None
for stage, script, needs_font, needs_coverage in stages:
    name = f'vf-{stage}-1010'
    target = work / name
    target.mkdir(exist_ok=True)
    output = 'MathematicalSans[wght].ttf' if stage in ('release-candidate', 'outline-qa') else 'MathematicalVariableStudy.ttf'
    if not (target / '.completed').exists():
        for file in (root / name).glob('*.py'):
            shutil.copyfile(file, target / file.name)
        if needs_font:
            shutil.copyfile(previous, target / 'Base-Variable.ttf')
        if needs_coverage:
            shutil.copyfile(coverage, target / 'Base-Coverage.json')
        print('Building', stage, flush=True)
        with (target / 'Build.log').open('w') as log:
            result = subprocess.run([sys.executable, str(target / script)], cwd=work, stdout=log, stderr=subprocess.STDOUT)
        if result.returncode:
            print((target / 'Build.log').read_text()[-5000:], flush=True)
            raise SystemExit(result.returncode)
        (target / '.completed').touch()
    previous = target / output
    if (target / 'Coverage.json').exists():
        coverage = target / 'Coverage.json'
    with TTFont(previous) as font:
        print(stage, len(font.getBestCmap()), flush=True)
