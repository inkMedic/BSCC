"""Accept community commits built on the locked Ballistica revision."""

import json
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parents[2]
pin = json.loads(Path(__file__).with_name('dependency-lock.json').read_text())['upstream_commit']
if subprocess.run(['git', 'merge-base', '--is-ancestor', pin, 'HEAD'], cwd=root).returncode:
    raise SystemExit(f'This checkout must include the locked upstream revision {pin}.')
