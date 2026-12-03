"""Reject accidentally tracked local/generated files and obvious sensitive text.

This is a guardrail, not a substitute for human review or a secret scanner.
"""
from pathlib import Path
import re
import subprocess


def findings(path, data):
    errors = []
    name = str(path)
    if (any(p in path.parts for p in ('__pycache__', '.venv', '.pytest_cache', '.mypy_cache',
                                    'evidence', 'node_modules', '.idea', '.vscode', 'build', 'dist'))
            or path.suffix in ('.pyc', '.pyo', '.vhd', '.vhdx', '.qcow2', '.raw', '.log', '.gz', '.deb', '.rpm', '.exe')
            or path.name in ('.env', '.DS_Store', 'result') or path.name.startswith(('.env.', 'result-'))
            or name.endswith(('.what-if.json', '.bicep.json'))):
        errors.append('local/generated file')
    if path.suffix == '.png':
        return errors
    text = data.decode('utf-8', errors='replace')
    patterns = [
        r'-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----',
        r'gh[pousr]_[A-Za-z0-9]{30,}',
        r'(?i)https?://[^\s]+[?&]sig=[^\s]+',
        r'/(?:Users/[a-zA-Z0-9_.-]+|home/(?!sysadmin/)[a-zA-Z0-9_.-]+)/',
        r'(?i)tskey-auth-[A-Za-z0-9_-]{20,}',
    ]
    if any(re.search(p, text) for p in patterns):
        errors.append('potential sensitive text')
    return errors


if __name__ == '__main__':
    bad = []
    for name in subprocess.check_output(['git', 'ls-files', '-z']).decode().split('\0'):
        if name:
            bad.extend(f'{name}: {error}' for error in findings(Path(name), Path(name).read_bytes()))
    if bad:
        raise SystemExit('\n'.join(bad))
    print('Tracked-file public-safety guard passed')
