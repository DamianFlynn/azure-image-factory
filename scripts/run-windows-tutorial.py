"""Run the Windows tutorial's literal no-Azure blocks on the Linux CI builder."""
import os
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PATTERN = re.compile(r'<!-- windows: offline -->\n```bash\n(.*?)```', re.S)


def commands():
    blocks = PATTERN.findall((ROOT / 'docs/images/windows.md').read_text())
    if len(blocks) != 2:
        raise ValueError('Windows offline tutorial blocks changed; review its executable boundary')
    return '\n'.join(blocks)


if __name__ == '__main__':
    if os.environ.get('GITHUB_ACTIONS') != 'true':
        raise SystemExit('Use individual commands on disposable Linux; this tutorial runner is CI-only')
    with tempfile.TemporaryDirectory(prefix='windows-tutorial-') as tmp:
        script = Path(tmp) / 'commands.sh'
        script.write_text('set -euo pipefail\n' + commands())
        subprocess.run(['bash', str(script)], cwd=ROOT, check=True)
    print('WINDOWS OFFLINE TUTORIAL PASS: tools, fmt, fixtures, PowerShell syntax and attestation; no guest/image built')
