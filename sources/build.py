"""Build Mathematical Sans RC 2 from the five included UFOZ masters."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--fontmake', type=Path, help='Path to the pinned fontmake executable')
parser.add_argument('--output', type=Path, default=Path('fonts/MathematicalSans[wght].ttf'))
args = parser.parse_args()
fontmake = args.fontmake or shutil.which('fontmake')
if not fontmake:
    parser.error('Provide the fontmake executable with --fontmake.')
root = Path(__file__).resolve().parent
subprocess.run([sys.executable, str(root/'rc1-rebuild-check/size-study/rebuild_candidate.py'),
                '--fontmake', str(Path(fontmake).resolve(strict=True)),
                '--output', str(args.output.resolve())], check=True)
