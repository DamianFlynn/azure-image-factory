"""Execute the tutorial's marked commands, without Azure, on a fresh Linux runner.

The URL rewrite is process-local: clone the checked-out PR/main tree rather than
silently testing a different main. No credentials or persistent Git config.
"""
import os
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PAGES = ['docs/01-getting-started.md', 'docs/tutorial/02-customize.md']
PATTERN = re.compile(r'<!-- tutorial: (shell|console) -->\n```(?:bash|python)\n(.*?)```', re.S)


def commands():
    shell, console = [], []
    for name in PAGES:
        blocks = PATTERN.findall((ROOT / name).read_text())
        if not blocks:
            raise ValueError(f'No runnable commands in {name}')
        for kind, body in blocks:
            (shell if kind == 'shell' else console).append(body)
    return '\n'.join(shell), '\n'.join(console)


if __name__ == '__main__':
    shell, console = commands()
    env = dict(os.environ)
    env.update(GIT_CONFIG_COUNT='1',
               GIT_CONFIG_KEY_0=f'url.file://{ROOT}.insteadOf',
               GIT_CONFIG_VALUE_0='https://github.com/DamianFlynn/azure-image-factory.git')
    # The disposable runner must not already have the tutorial clone or Nix.
    assert not (Path.home() / 'Development/DamianFlynn/azure-image-factory').exists()
    with tempfile.TemporaryDirectory(prefix='factory-tutorial-') as tmp:
        script = Path(tmp) / 'commands.sh'
        script.write_text('set -euo pipefail\nset -x\n' + shell)
        subprocess.run(['bash', str(script)], input=console, text=True, env=env, check=True)
    print('TUTORIAL PASS: install, clean clone, build, inspect, QEMU console and customization commands')
