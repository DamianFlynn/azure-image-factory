"""Select mounted consumer storage (or OS fallback) before SSH/Tailscale start.

Never mounts/formats/partitions a disk and never prints identity material.
"""
import os
from pathlib import Path
import subprocess


def secure_dir(path):
    if path.is_symlink():
        raise ValueError('Unsafe identity directory')
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    if not path.is_dir() or path.stat().st_uid != os.geteuid():
        raise ValueError('Unsafe identity owner')
    path.chmod(0o700)
    os.chown(path, os.geteuid(), os.getegid())


def prepare(root=Path('/'), mounted=os.path.ismount, run=subprocess.run, log=print):
    state = root / 'srv/state'
    if mounted(state):
        base = state / 'identity'
        log('factory-host-identity: state-disk-selected', flush=True)
    else:
        base = root / 'var/lib/factory-host-identity'
        log('factory-host-identity: state-disk-absent-or-blank; using-os-disk', flush=True)
    runtime = root / 'run/factory-host-identity'
    for directory in (base, base / 'ssh', base / 'tailscale', runtime):
        secure_dir(directory)
    for name in ('ssh', 'tailscale'):
        link = runtime / name
        if link.exists() and not link.is_symlink():
            raise ValueError('Unsafe runtime path')
        link.unlink(missing_ok=True)
        link.symlink_to(base / name, target_is_directory=True)
    for kind in ('ed25519', 'rsa'):
        key = base / 'ssh' / ('ssh_host_' + kind + '_key')
        if key.is_symlink() or (key.exists() and not key.is_file()):
            raise ValueError('Unsafe host key')
        if not key.exists():
            args = ['ssh-keygen', '-q', '-t', kind, '-N', '', '-f', str(key)]
            if kind == 'rsa':
                args += ['-b', '4096']
            run(args, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30)
            log('factory-host-identity: generated-' + kind + '-host-key', flush=True)
        if key.stat().st_uid != os.geteuid():
            raise ValueError('Unsafe host key owner')
        key.chmod(0o600)
        # Validate existing private keys without overwriting a corrupt identity.
        public = run(['ssh-keygen', '-y', '-P', '', '-f', str(key)], check=True,
                     stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=5).stdout
        pub = key.with_name(key.name + '.pub')
        if pub.is_symlink():
            raise ValueError('Unsafe public key path')
        pub.write_bytes(public)
        pub.chmod(0o644)
    log('factory-host-identity: ready', flush=True)


if __name__ == '__main__':
    try:
        prepare()
    except Exception:
        print('factory-host-identity: preparation-failed; refusing-new-identity', flush=True)
        raise SystemExit(1)
