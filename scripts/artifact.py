"""Build/verify the public fixed-VHD contract; no Azure dependency."""
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys


def digest(path):
    value = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            value.update(chunk)
    return value.hexdigest()


def inspect(path):
    size = path.stat().st_size
    with path.open('rb') as stream:
        stream.seek(-512, 2)
        footer = stream.read(512)
    virtual = int.from_bytes(footer[48:56], 'big')
    if (footer[:8] != b'conectix' or int.from_bytes(footer[60:64], 'big') != 2
            or virtual % (1024 * 1024) or size != virtual + 512):
        raise ValueError('Not a fixed, MiB-aligned VHD')
    if virtual > 64 * 1024**3:
        raise ValueError('Image exceeds contract limit')
    return {'file': 'os.vhd', 'lun': None, 'bytes': size,
            'virtualBytes': virtual, 'sha256': digest(path)}


def create(directory, version):
    if not re.fullmatch(r'\d+\.\d+\.\d+', version):
        raise ValueError('Version must be three nonnegative integers')
    manifest = {
        'schemaVersion': 1, 'version': version,
        'repository': os.environ['GITHUB_REPOSITORY'],
        'commit': os.environ['GITHUB_SHA'], 'buildRunId': os.environ['GITHUB_RUN_ID'],
        'architecture': 'x86_64', 'hyperVGeneration': 'V2',
        'securityType': 'Standard', 'osState': 'Generalized',
        'stateDiskIncluded': False, 'stateFileSystemLabel': os.environ['STATE_LABEL'],
        'lockSha256': digest('flake.lock'),
        'nixVersion': subprocess.check_output(['nix', '--version'], text=True).strip(),
        'nixpkgsRevision': json.loads(Path('flake.lock').read_text())['nodes']['nixpkgs']['locked']['rev'],
        'disks': [inspect(directory / 'os.vhd')],
    }
    (directory / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')


def require_space(destination, allocation_bytes):
    free = shutil.disk_usage(destination.parent).free
    required = allocation_bytes + 256 * 1024**2
    if free < required:
        raise ValueError(f'Insufficient free space for VHD data allocation: {free} free, {required} required')


def verify(directory, destination):
    manifest = json.loads((directory / 'manifest.json').read_text())
    if manifest['repository'] != os.environ['GITHUB_REPOSITORY'] or manifest['commit'] != os.environ['GITHUB_SHA']:
        raise ValueError('Artifact source differs from trusted workflow commit')
    if manifest['buildRunId'] != os.environ['BUILD_RUN_ID'] or manifest['lockSha256'] != digest('flake.lock'):
        raise ValueError('Artifact run or lock differs')
    disk, = manifest['disks']
    if disk['file'] != 'os.vhd' or not 512 < disk['bytes'] <= 64 * 1024**3 + 512:
        raise ValueError('Invalid disk contract')
    require_space(destination, 0)
    destination.mkdir(parents=True, exist_ok=False)
    with gzip.open(directory / 'os.vhd.gz', 'rb') as source, (destination / 'os.vhd').open('wb') as target:
        count = 0
        for chunk in iter(lambda: source.read(1024 * 1024), b''):
            count += len(chunk)
            if count > disk['bytes']:
                raise ValueError('Decompressed artifact too large')
            # Filesystem holes read as zeros; this remains a fixed-format VHD,
            # not a dynamic VHD. Hash and footer checks cover ALL logical bytes.
            if chunk.strip(b'\0'):
                require_space(destination, len(chunk))
                target.write(chunk)
            else:
                target.seek(len(chunk), os.SEEK_CUR)
        target.truncate(count)
    if inspect(destination / 'os.vhd') != disk:
        raise ValueError('VHD digest/shape differs')
    shutil.copyfile(directory / 'manifest.json', destination / 'manifest.json')


if __name__ == '__main__':
    if sys.argv[1] == 'create':
        create(Path(sys.argv[2]), sys.argv[3])
    elif sys.argv[1] == 'verify':
        verify(Path(sys.argv[2]), Path(sys.argv[3]))
    else:
        raise SystemExit('Use create or verify')
