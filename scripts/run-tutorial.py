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
PATTERN = re.compile(r'<!-- tutorial: (shell|console|interactive) -->\n```(?:bash|python)\n(.*?)```', re.S)


def console_confirmed(line):
    text = re.sub(r'\x1b\[[0-9;?]*[A-Za-z]', '', line).strip()
    return re.fullmatch(r'(?:(?:In \[\d+\]:|>>>)\s*)*TUTORIAL_CONSOLE_PASS', text) is not None


def commands():
    shell, console = [], []
    for name in PAGES:
        blocks = PATTERN.findall((ROOT / name).read_text())
        if not blocks:
            raise ValueError(f'No runnable commands in {name}')
        for kind, body in blocks:
            if kind == 'console':
                console.append(body)
            elif kind == 'interactive':
                # Preserve the literal command, supplying only the input a
                # reader types at its prompt. No installer can consume it.
                shell.append('{\n' + body + '} < "$TUTORIAL_CONSOLE_FILE"\n')
            else:
                shell.append('{\n' + body + '} < /dev/null\n')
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
        input_file = Path(tmp) / 'console.py'
        input_file.write_text(console)
        env['TUTORIAL_CONSOLE_FILE'] = str(input_file)
        script.write_text('set -euo pipefail\nset -x\n' + shell)
        process = subprocess.Popen(['bash', str(script)], stdin=subprocess.DEVNULL,
                                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                   text=True, env=env)
        console_pass, traceback, kvm_error = False, False, False
        for line in process.stdout:
            print(line, end='', flush=True)
            console_pass |= console_confirmed(line)
            traceback |= 'Traceback (most recent call last):' in line
            kvm_error |= 'Could not access KVM kernel module' in line or 'failed to initialize kvm' in line
        if process.wait() or traceback or kvm_error or not console_pass:
            raise SystemExit('Tutorial failed: shell/KVM error, interactive exception or missing guest confirmation')
    print('TUTORIAL PASS: install, clean clone, build, inspect, QEMU console and customization commands')
