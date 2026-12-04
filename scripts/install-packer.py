"""Install checksum-pinned Linux/amd64 Packer and Azure plugin on a builder.

No archive extractall, PATH search, package manager or developer-machine install.
Checksums come from the corresponding official release SHA256SUMS, reviewed in Git.
"""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import subprocess
from urllib.request import urlopen
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def unpack(data, expected, binary):
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError('Tool archive SHA-256 differs from reviewed pin')
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        info = archive.getinfo(binary)
        if info.file_size > 512 * 1024**2 or info.is_dir():
            raise ValueError('Invalid tool archive member')
        return archive.read(binary)


def install(destination):
    if platform.system() != 'Linux' or platform.machine() not in ('x86_64', 'amd64'):
        raise ValueError('Use the hosted Linux/amd64 job; this installer does not install on macOS/Windows/ARM')
    pins = json.loads((ROOT / 'tools/packer.json').read_text())
    destination.mkdir(parents=True, exist_ok=False, mode=0o700)
    for key in ('packer', 'azure'):
        pin = pins[key]
        with urlopen(pin['url'], timeout=90) as response:
            data = response.read(150 * 1024**2 + 1)
        if len(data) > 150 * 1024**2:
            raise ValueError('Tool archive exceeds download bound')
        path = destination / pin['binary']
        path.write_bytes(unpack(data, pin['sha256'], pin['binary']))
        path.chmod(0o700)
    env = dict(os.environ, PACKER_PLUGIN_PATH=str(destination / 'plugins'), CHECKPOINT_DISABLE='1')
    core = subprocess.run([str(destination / 'packer'), 'version'], env=env, check=True, capture_output=True, text=True).stdout.splitlines()[0]
    plugin = json.loads(subprocess.run([str(destination / pins['azure']['binary']), 'describe'],
        env=env, check=True, capture_output=True, text=True).stdout)
    if core != 'Packer v' + pins['packer']['version'] or plugin['version'].lstrip('v') != pins['azure']['version']:
        raise ValueError('Actual binary versions differ from reviewed tool metadata')
    subprocess.run([str(destination / 'packer'), 'plugins', 'install', '--path',
                    str(destination / pins['azure']['binary']), 'github.com/hashicorp/azure'], env=env, check=True)
    print(core + '; Azure plugin ' + plugin['version'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    install(parser.parse_args().directory.resolve())
