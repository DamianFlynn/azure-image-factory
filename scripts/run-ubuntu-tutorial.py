"""Run only the Ubuntu guide's literal no-Azure blocks on the CI Linux builder."""
import os
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PATTERN = re.compile(r'<!-- ubuntu: offline -->\n```bash\n(.*?)```', re.S)


def commands():
    blocks = PATTERN.findall((ROOT / 'docs/images/ubuntu.md').read_text())
    if len(blocks) != 2:
        raise ValueError('Ubuntu offline tutorial blocks changed; review its executable boundary')
    return '\n'.join(blocks)


if __name__ == '__main__':
    if os.environ.get('GITHUB_ACTIONS') != 'true':
        raise SystemExit('Use the published individual commands on a disposable Linux host; this runner is CI-only')
    with tempfile.TemporaryDirectory(prefix='ubuntu-tutorial-') as tmp:
        script = Path(tmp) / 'commands.sh'
        script.write_text('set -euo pipefail\n' + commands())
        subprocess.run(['bash', str(script)], cwd=ROOT, check=True)
    print('UBUNTU OFFLINE TUTORIAL PASS: checked tools, fmt, fixture validation, lint and input attestation; no Azure image built')
