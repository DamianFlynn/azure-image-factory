"""Shared image catalogue, schema, version and provenance policy; no cloud access.

The tiny schema evaluator implements only the keywords used in our checked-in
schemas, fails on unsupported keywords, and requires no third-party packages.
Builder execution lives in adapters, not in this contract.
"""
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
KEYWORDS = {'$schema', 'title', 'type', 'properties', 'required', 'additionalProperties',
            'items', 'minItems', 'minLength', 'minimum', 'maximum', 'pattern', 'enum', 'const'}


def validate(value, schema, path='$'):
    if set(schema) - KEYWORDS:
        raise ValueError(f'{path}: unsupported schema keywords')
    types = {'object': lambda v: isinstance(v, dict), 'array': lambda v: isinstance(v, list),
             'string': lambda v: isinstance(v, str), 'boolean': lambda v: isinstance(v, bool),
             'integer': lambda v: isinstance(v, int) and not isinstance(v, bool)}
    if 'type' in schema and not types[schema['type']](value):
        raise ValueError(f'{path}: expected {schema["type"]}')
    if 'const' in schema and (type(value) is not type(schema['const']) or value != schema['const']):
        raise ValueError(f'{path}: incorrect constant')
    if 'enum' in schema and value not in schema['enum']:
        raise ValueError(f'{path}: value not in enum')
    if isinstance(value, dict):
        if set(schema.get('required', [])) - value.keys():
            raise ValueError(f'{path}: missing required fields')
        properties = schema.get('properties', {})
        if schema.get('additionalProperties') is False and value.keys() - properties.keys():
            raise ValueError(f'{path}: unknown fields')
        for key in value.keys() & properties.keys():
            validate(value[key], properties[key], f'{path}.{key}')
    if isinstance(value, list):
        if len(value) < schema.get('minItems', 0):
            raise ValueError(f'{path}: too few items')
        if 'items' in schema:
            for i, item in enumerate(value):
                validate(item, schema['items'], f'{path}[{i}]')
    if isinstance(value, str):
        if len(value) < schema.get('minLength', 0) or ('pattern' in schema and not re.fullmatch(schema['pattern'], value)):
            raise ValueError(f'{path}: invalid string')
    if isinstance(value, int) and not isinstance(value, bool):
        if value < schema.get('minimum', value) or value > schema.get('maximum', value):
            raise ValueError(f'{path}: number outside bounds')


def schema(name):
    return json.loads((ROOT / 'schemas' / f'{name}.schema.json').read_text())


def digest(path):
    result = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            result.update(chunk)
    return result.hexdigest()


def spec_path(image):
    if not re.fullmatch(r'[a-z][a-z0-9-]{0,39}', image):
        raise ValueError('Invalid image ID')
    path = ROOT / 'images' / image / 'image.json'
    if path.resolve() != path:
        raise ValueError('Image spec symlinks are not allowed')
    return path


def load_spec(image):
    path = spec_path(image)
    spec = json.loads(path.read_text())
    validate(spec, schema('image'))
    if spec['id'] != image:
        raise ValueError('Image ID differs from its directory')
    if spec['baseImage']['version'].lower() == 'latest':
        raise ValueError('Base image must be pinned, not latest')
    for name in spec['buildInputs']:
        target = (ROOT / name).resolve()
        if not target.is_relative_to(ROOT) or '.git' in target.parts or not target.exists():
            raise ValueError(f'Invalid build input: {name}')
    if spec['builder'] == 'nix':
        if any(spec['gallery'].get(key, False) for key in ('isAcceleratedNetworkSupported', 'isHibernateSupported')):
            raise ValueError('Nix adapter does not qualify acceleration/hibernation image capabilities')
        if spec['id'] != 'nixos' or spec['operatingSystem']['distribution'] != 'nixos':
            raise ValueError('Nix adapter only maps the implemented NixOS image/output')
        if (spec['operatingSystem']['type'], spec['architecture'], spec['hyperVGeneration'],
                spec['securityType'], spec['osState']) != ('Linux', 'x86_64', 'V2', 'Standard', 'Generalized'):
            raise ValueError('Nix adapter only supports generalized Linux x86_64 V2 Standard')
        rev = json.loads((ROOT / 'flake.lock').read_text())['nodes']['nixpkgs']['locked']['rev']
        if spec['baseImage'] != {'kind': 'nixpkgs', 'reference': 'github:NixOS/nixpkgs', 'version': rev}:
            raise ValueError('Nix base differs from locked nixpkgs')
    elif spec['id'] == 'windows':
        if (spec['operatingSystem'], spec['architecture'], spec['hyperVGeneration'],
                spec['securityType'], spec['osState'], spec['baseImage']['kind'], spec['baseImage']['reference']) != (
                {'type': 'Windows', 'distribution': 'windows-server', 'version': '2025'},
                'x86_64', 'V2', 'TrustedLaunchSupported', 'Generalized', 'marketplace',
                'MicrosoftWindowsServer:WindowsServer:2025-datacenter-g2'):
            raise ValueError('Windows adapter maps only Server 2025 Datacenter x64 Gen2 TrustedLaunchSupported')
        if spec['osDiskGiB'] < 128 or not re.fullmatch(r'26100\.\d+\.\d{6}', spec['baseImage']['version']):
            raise ValueError('Windows needs at least 128 GiB and an exact Server 2025 Marketplace pin')
    elif (spec['id'], spec['operatingSystem'], spec['architecture'], spec['hyperVGeneration'],
          spec['securityType'], spec['osState'], spec['baseImage']['kind'], spec['baseImage']['reference']) != (
            'ubuntu', {'type': 'Linux', 'distribution': 'ubuntu', 'version': '24.04'},
            'x86_64', 'V2', 'Standard', 'Generalized', 'marketplace', 'Canonical:ubuntu-24_04-lts:server'):
        raise ValueError('Packer adapter currently maps only the Ubuntu 24.04 x64 Gen2 Standard contract')
    elif spec['osDiskGiB'] < 32 or not re.fullmatch(r'24\.04\.\d{9}', spec['baseImage']['version']):
        raise ValueError('Ubuntu needs at least 32 GiB and an exact Marketplace version pin')
    return spec


def catalog():
    result = [load_spec(p.parent.name) for p in sorted((ROOT / 'images').glob('*/image.json'))]
    names = [s['gallery']['name'] for s in result]
    if not result or len(names) != len(set(names)):
        raise ValueError('Empty catalogue or duplicate gallery definition names')
    return result


def version(value):
    if not re.fullmatch(r'(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)', value):
        raise ValueError('Version must be three canonical nonnegative integers')
    if any(int(part) > 2147483647 for part in value.split('.')):
        raise ValueError('Version component exceeds Azure limit')
    return value


def release_tag(image, value):
    spec_path(image)
    return f'{image}/{version(value)}'


def disk_bytes(spec):
    return spec['osDiskGiB'] * 1024**3


def manifest(image, value, env, details, disks):
    spec = load_spec(image)
    result = dict(schemaVersion=2, image=image, version=version(value), builder=spec['builder'],
                  artifactType='fixed-vhd' if spec['builder'] == 'nix' else 'azure-gallery-version',
                  specSha256=digest(spec_path(image)), repository=env['GITHUB_REPOSITORY'],
                  commit=env['GITHUB_SHA'], buildRunId=env['GITHUB_RUN_ID'],
                  architecture=spec['architecture'], osType=spec['operatingSystem']['type'],
                  hyperVGeneration=spec['hyperVGeneration'], securityType=spec['securityType'],
                  osState=spec['osState'], osDiskGiB=spec['osDiskGiB'], baseImage=spec['baseImage'],
                  builderDetails=details, disks=disks, stateDiskIncluded=False)
    validate_manifest(result, image)
    return result


def validate_manifest(value, image):
    validate(value, schema('manifest'))
    spec = load_spec(image)
    version(value['version'])
    expected = dict(image=image, builder=spec['builder'], specSha256=digest(spec_path(image)),
                    architecture=spec['architecture'], osType=spec['operatingSystem']['type'],
                    hyperVGeneration=spec['hyperVGeneration'], securityType=spec['securityType'],
                    osState=spec['osState'], osDiskGiB=spec['osDiskGiB'], baseImage=spec['baseImage'])
    if any(value[key] != item for key, item in expected.items()):
        raise ValueError('Manifest differs from selected image specification')
    if spec['builder'] == 'nix':
        if value['artifactType'] != 'fixed-vhd' or len(value['disks']) != 1:
            raise ValueError('Nix adapter requires one fixed OS VHD')
        disk = value['disks'][0]
        if disk['virtualBytes'] != disk_bytes(spec) or disk['bytes'] != disk['virtualBytes'] + 512:
            raise ValueError('VHD size differs from image specification')
        details = value['builderDetails']
        validate(details, {'type': 'object', 'additionalProperties': False,
            'required': ['lockSha256', 'nixpkgsRevision', 'nixVersion', 'stateFileSystemLabel'],
            'properties': {
                'lockSha256': {'type': 'string', 'pattern': '[0-9a-f]{64}'},
                'nixpkgsRevision': {'type': 'string', 'pattern': '[0-9a-f]{40}'},
                'nixVersion': {'type': 'string', 'minLength': 1},
                'stateFileSystemLabel': {'type': 'string', 'pattern': '[A-Za-z0-9_-]{1,16}'}}})
        if details.get('lockSha256') != digest(ROOT / 'flake.lock') or details.get('nixpkgsRevision') != spec['baseImage']['version']:
            raise ValueError('Nix lock provenance differs')
        if not details.get('nixVersion') or not details.get('stateFileSystemLabel'):
            raise ValueError('Missing Nix adapter metadata')
    else:
        if value['artifactType'] != 'azure-gallery-version' or value['disks']:
            raise ValueError('Cloud capture must not invent a local VHD/digest')
        import packer
        if value['builderDetails'] != packer.details(spec):
            raise ValueError('Packer tool/base/input provenance differs')
    return spec


def definitions():
    return [dict(name=s['gallery']['name'], publisher=s['gallery']['publisher'],
                 offer=s['gallery']['offer'], sku=s['gallery']['sku'],
                 osType=s['operatingSystem']['type'], osState=s['osState'],
                 architecture={'x86_64': 'x64', 'aarch64': 'Arm64'}[s['architecture']],
                 hyperVGeneration=s['hyperVGeneration'], securityType=s['securityType'],
                 diskUploader=s['builder'] == 'nix',
                 **{key: s['gallery'][key] for key in ('isAcceleratedNetworkSupported', 'isHibernateSupported')
                    if key in s['gallery']}) for s in catalog()]
