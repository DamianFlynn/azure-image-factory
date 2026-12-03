"""Follow this boot's existing identity selection; never format or late-switch."""
import os
from pathlib import Path


def prepare(root=Path('/')):
    root = root.resolve()
    selected = (root / 'run/factory-host-identity/ssh').resolve(strict=True)
    if selected == root / 'srv/state/identity/ssh':
        base, event = root / 'srv/state/docker', 'state-disk-selected'
    elif selected == root / 'var/lib/factory-host-identity/ssh':
        base, event = root / 'var/lib/factory-docker', 'state-disk-absent-or-blank; using-os-disk'
    else:
        raise ValueError('unexpected identity backend')
    runtime = root / 'run/factory-container-storage'
    for directory in (base, runtime):
        if directory.is_symlink():
            raise ValueError('symlink directory refused')
        directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        if not directory.is_dir() or directory.stat().st_uid != os.geteuid():
            raise ValueError('unsafe directory owner/type')
        directory.chmod(0o700)
    link = runtime / 'data'
    if link.is_symlink():
        link.unlink()
    elif link.exists():
        raise ValueError('unexpected runtime data')
    link.symlink_to(base, target_is_directory=True)
    print('factory-container-storage: ' + event, flush=True)


if __name__ == '__main__':
    try:
        prepare()
    except Exception:
        print('factory-container-storage: preparation-failed', flush=True)
        raise SystemExit(1)
