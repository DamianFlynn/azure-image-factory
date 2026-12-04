"""Linux/Windows Packer adapter: attested inputs; bounded, scoped adopter build.

Packer owns its temporary deployment. This wrapper additionally inventories its
exclusive initially-empty group, bounds runtime and independently removes only
known resource types whose names carry this run's generated prefix.
"""
import argparse
import ipaddress
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import time
from urllib.request import urlopen
import factory

ROOT = factory.ROOT
TYPES = ['Microsoft.Compute/virtualMachines', 'Microsoft.Compute/virtualMachines/extensions',
         'Microsoft.Network/networkInterfaces',
         'Microsoft.Compute/disks', 'Microsoft.Compute/snapshots',
         'Microsoft.Network/publicIPAddresses', 'Microsoft.Network/virtualNetworks',
         'Microsoft.Network/networkSecurityGroups']


def details(spec):
    pins = json.loads((ROOT / 'tools/packer.json').read_text())
    return dict(packerVersion=pins['packer']['version'], azurePluginVersion=pins['azure']['version'],
                toolLockSha256=factory.digest(ROOT / 'tools/packer.json'),
                inputsSha256={p: factory.digest(ROOT / p) for p in spec['buildInputs']},
                baseImageUrn=f"{spec['baseImage']['reference']}:{spec['baseImage']['version']}")


def request(image, version, env):
    spec = factory.load_spec(image)
    if spec['builder'] != 'packer':
        raise ValueError('This adapter prepares Packer inputs only')
    result = dict(kind='packer-inputs-v1', image=image, version=factory.version(version),
                  repository=env['GITHUB_REPOSITORY'], commit=env['GITHUB_SHA'],
                  buildRunId=env['GITHUB_RUN_ID'], specSha256=factory.digest(factory.spec_path(image)),
                  builderDetails=details(spec))
    return result


def verify(value, image, env):
    expected = request(image, value['version'], dict(env, GITHUB_RUN_ID=env['BUILD_RUN_ID']))
    if value != expected:
        raise ValueError('Packer inputs differ from trusted image/source/run/spec/tool/script pins')
    return factory.load_spec(image)


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + '\n')
    path.chmod(0o600)


def runner_address():
    with urlopen('https://api.ipify.org', timeout=20) as response:
        value = response.read(64).decode().strip()
    address = ipaddress.ip_address(value)
    if address.version != 4 or not address.is_global:
        raise ValueError('Runner address must be one globally routed IPv4 address')
    return f'{address}/32'


def owned(resources, group, prefix):
    for resource in resources:
        if (resource['type'].lower() not in {t.lower() for t in TYPES}
                or not resource['name'].lower().startswith(prefix.lower())
                or f'/resourcegroups/{group.lower()}/' not in resource['id'].lower()):
            raise ValueError('Unrecognized resource in exclusive build group; manual review required')
    return resources


def sanitized(text):
    lines = []
    for line in text.splitlines():
        if re.search(r'(?i)authorization|bearer |password|token|secret|private key|[?&]sig=', line):
            lines.append('[credential-related line omitted]')
        else:
            lines.append(re.sub(r'eyJ[A-Za-z0-9_.-]{40,}', '[JWT omitted]', line))
    return '\n'.join(lines) + '\n'


class Azure:
    def __init__(self, env):
        self.subscription = env['AZURE_SUBSCRIPTION_ID']
        self.group = env['PACKER_BUILD_RESOURCE_GROUP']
        self.location = env['IMAGE_LOCATION']
        self.gallery_group = env['IMAGE_RESOURCE_GROUP']
        self.directory = Path(env['RUNNER_TEMP'])
        if self.group.lower() == self.gallery_group.lower():
            raise ValueError('Temporary build group must be separate from the retained gallery group')

    def call(self, *args):
        read_only = any(verb in args[:3] for verb in ['list', 'show'])
        for attempt in range(3 if read_only else 1):
            try:
                result = subprocess.run(['az', *args, '--subscription', self.subscription, '-o', 'json', '--only-show-errors'],
                                        check=True, capture_output=True, text=True, timeout=600)
                return json.loads(result.stdout) if result.stdout.strip() else None
            except subprocess.CalledProcessError as error:
                if attempt + 1 == (3 if read_only else 1):
                    raise RuntimeError(sanitized(error.stderr)) from error
                time.sleep(2)

    def inventory(self):
        return self.call('resource', 'list', '--resource-group', self.group)

    def cleanup(self, prefix):
        resources = owned(self.inventory(), self.group, prefix)
        ledger_path = self.directory / 'cleanup-intents.json'
        ledger = json.loads(ledger_path.read_text()) if ledger_path.exists() else {}
        live = {r['id'] for r in resources}
        if any(identifier in live for identifier in ledger):
            raise RuntimeError('Previously attempted deletion still appears in inventory; inspect outcome, do not replay')
        for kind in TYPES:
            for resource in resources:
                if resource['type'].lower() == kind.lower():
                    current = owned(self.inventory(), self.group, prefix)
                    if resource['id'] not in {r['id'] for r in current}:
                        continue  # VM deletion may have already removed its disk.
                    ledger[resource['id']] = dict(startedAt=time.time(), outcome='pending')
                    write(ledger_path, ledger)
                    self.call('resource', 'delete', '--ids', resource['id'])
                    ledger[resource['id']].update(finishedAt=time.time(), outcome='returned-success')
                    write(ledger_path, ledger)
        if self.inventory():
            raise RuntimeError('Build group is not empty after cleanup')


def prefix(env):
    import hashlib
    return 'if' + hashlib.sha256(f"{env['GITHUB_RUN_ID']}-{env['GITHUB_RUN_ATTEMPT']}".encode()).hexdigest()[:8]


def check_features(spec, source, label):
    """Image support metadata must match; this does not enable VM capabilities."""
    flags = {item['name']: item['value'] for item in source.get('features', [])}
    for key in ('isAcceleratedNetworkSupported', 'isHibernateSupported'):
        feature = key[0].upper() + key[1:]
        expected = spec['gallery'].get(key, False)
        value = flags.get(feature, 'False')
        if value not in ('True', 'False') or (value == 'True') != expected:
            raise ValueError(f'{label} {feature} differs from reviewed spec; definition features must match before deployment')


def check_base(spec, base):
    if (base.get('name'), base.get('hyperVGeneration'), base.get('architecture')) != (
            spec['baseImage']['version'], spec['hyperVGeneration'], 'x64'):
        raise ValueError('Marketplace metadata differs from pinned version/x64 Gen2 contract')
    check_features(spec, base, 'Marketplace base')
    if spec['id'] == 'windows':
        flags = {item['name']: item['value'] for item in base.get('features', [])}
        # The Standard build does not qualify confidential computing. Retain the
        # supported Trusted Launch subset, not the base's confidential capability.
        if (flags.get('SecurityType') not in ('TrustedLaunchSupported', 'TrustedLaunchAndConfidentialVmSupported')
                or spec['securityType'] != 'TrustedLaunchSupported'
                or base.get('osDiskImage', {}).get('operatingSystem') != 'Windows'
                or base.get('plan') is not None):
            raise ValueError('Windows base security/OS/plan differs from the reviewed PAYG contract')


def check_capabilities(spec, base, definition):
    check_base(spec, base)
    check_features(spec, definition, 'gallery definition')
    if spec['id'] == 'windows':
        flags = {item['name']: item['value'] for item in definition.get('features', [])}
        if (flags.get('SecurityType') != spec['securityType']
                or (definition.get('osType'), definition.get('osState'), definition.get('architecture'),
                    definition.get('hyperVGeneration')) != ('Windows', 'Generalized', 'x64', 'V2')):
            raise ValueError('Windows definition OS/generation/state/security differs from base-derived spec')


def build(value, image, env, root, fail=False):
    spec = verify(value, image, env)
    if fail and image != 'ubuntu':
        raise ValueError('Deliberate failure exercise is implemented only for Ubuntu')
    template = f'images/{image}/{image}.pkr.hcl'
    windows = spec['operatingSystem']['type'] == 'Windows'
    ingress_port = '5986' if windows else '22'
    watchdog_minutes = 90 if windows else 45
    azure = Azure(env)
    run_prefix = prefix(env)
    status = dict(image=image, buildPrefix=run_prefix, startedAt=time.time(),
                  subscription=azure.subscription, buildResourceGroup=azure.group,
                  runId=env['GITHUB_RUN_ID'], runAttempt=env['GITHUB_RUN_ATTEMPT'],
                  inventory=[], deliberateFailure=fail, cleanupComplete=False)
    raw_log = root / 'packer-private-output.txt'
    process = None
    root.mkdir(parents=True, exist_ok=True)
    if azure.inventory():
        raise ValueError('Build group is not empty: refusing to build or delete anything')
    group = azure.call('group', 'show', '--name', azure.group)
    if group['location'].replace(' ', '').lower() != azure.location.replace(' ', '').lower():
        raise ValueError('Existing build group location differs from requested single-region contract')
    base = azure.call('vm', 'image', 'show', '--location', azure.location,
                      '--urn', details(spec)['baseImageUrn'])
    if base['hyperVGeneration'] != 'V2' or base['architecture'] != 'x64':
        raise ValueError('Marketplace base is not the selected x64 Gen2 contract')
    definition = azure.call('sig', 'image-definition', 'show', '--resource-group', azure.gallery_group,
                            '--gallery-name', env['IMAGE_GALLERY_NAME'],
                            '--gallery-image-definition', spec['gallery']['name'])
    check_capabilities(spec, base, definition)
    versions = azure.call('sig', 'image-version', 'list', '--resource-group', azure.gallery_group,
                          '--gallery-name', env['IMAGE_GALLERY_NAME'],
                          '--gallery-image-definition', spec['gallery']['name'])
    if any(item['name'] == value['version'] for item in versions):
        raise ValueError('Gallery version already exists: immutable publication refuses an update')
    publisher, offer, sku = spec['baseImage']['reference'].split(':')
    variables = dict(subscription_id=azure.subscription, tenant_id=env['AZURE_TENANT_ID'],
        client_id=env['PACKER_AZURE_CLIENT_ID'], build_group=azure.group,
        gallery_group=azure.gallery_group, gallery_name=env['IMAGE_GALLERY_NAME'],
        definition=spec['gallery']['name'], location=azure.location, version=value['version'],
        source_commit=value['commit'], build_prefix=run_prefix, runner_cidr=runner_address(),
        os_disk_gib=spec['osDiskGiB'], base_publisher=publisher, base_offer=offer,
        base_sku=sku, base_version=spec['baseImage']['version'], deliberate_failure=fail)
    write(root / 'runtime.pkrvars.json', variables)
    status['runnerCidr'] = variables['runner_cidr']
    output = None
    write(root / 'import-status.json', status)
    try:
        output = raw_log.open('w')
        raw_log.chmod(0o600)
        # The explicit failure exercise tests our recovery against real leftovers,
        # rather than only observing Packer's own successful cleanup.
        on_error = 'abort' if fail else 'cleanup'
        # GNU timeout is independent of blocking Azure inventory calls. Stop the
        # builder at its deadline, allow two minutes for SDK cleanup, then kill.
        process = subprocess.Popen(['timeout', '--signal=INT', '--kill-after=120s',
            f'{watchdog_minutes}m', env['PACKER_BIN'], 'build', '-color=false', '-on-error=' + on_error,
            '-var-file=' + str(root / 'runtime.pkrvars.json'), template], cwd=ROOT,
            stdout=output, stderr=subprocess.STDOUT,
            env=dict(env, PACKER_LOG='0', CHECKPOINT_DISABLE='1'), start_new_session=True)
        deadline = time.monotonic() + watchdog_minutes * 60
        seen = {}
        while process.poll() is None:
            resources = owned(azure.inventory(), azure.group, run_prefix)
            observed = time.time()
            for resource in resources:
                if resource['id'] not in seen:
                    seen[resource['id']] = dict(id=resource['id'], type=resource['type'],
                        firstSeen=observed, sku=resource.get('sku'), location=resource.get('location'))
                if windows and resource['type'].lower() == 'microsoft.compute/virtualmachines' and 'buildVm' not in status:
                    vm = azure.call('vm', 'show', '--ids', resource['id'])
                    status['buildVm'] = dict(id=vm['id'], hardwareProfile=vm.get('hardwareProfile'),
                        securityProfile=vm.get('securityProfile'),
                        osDisk=vm.get('storageProfile', {}).get('osDisk', {}).get('managedDisk'))
                if resource['type'].lower() == 'microsoft.network/networksecuritygroups':
                    nsg = azure.call('network', 'nsg', 'show', '--ids', resource['id'])
                    rules = nsg.get('securityRules', [])
                    for rule in rules:
                        if rule['direction'] == 'Inbound' and rule['access'] == 'Allow':
                            sources = rule.get('sourceAddressPrefixes') or [rule.get('sourceAddressPrefix')]
                            if (sources != [variables['runner_cidr']] or rule.get('destinationPortRange') != ingress_port
                                    or rule.get('protocol', '').lower() != 'tcp'):
                                raise ValueError('Unexpected Packer ingress: refusing a broader inbound allowance')
                            status['runnerIngressVerified'] = True
                    seen[resource['id']]['securityRules'] = rules
                seen[resource['id']]['lastSeen'] = observed
            status['inventory'] = list(seen.values())
            write(root / 'import-status.json', status)
            if time.monotonic() > deadline:
                raise TimeoutError(f'Packer exceeded {watchdog_minutes}-minute build watchdog')
            time.sleep(10)
        status['packerExitCode'] = process.returncode
        if process.returncode:
            raise RuntimeError('Packer failed; independently checking/removing owned temporary resources')
        if fail:
            raise RuntimeError('Deliberate-failure build unexpectedly succeeded')
        if not status.get('runnerIngressVerified'):
            raise RuntimeError('Capture completed but exact runner-only ingress was not witnessed')
        version_args = ['sig', 'image-version', 'show', '--resource-group', azure.gallery_group,
                        '--gallery-name', env['IMAGE_GALLERY_NAME'],
                        '--gallery-image-definition', spec['gallery']['name'],
                        '--gallery-image-version', value['version'], '--expand', 'ReplicationStatus']
        result = azure.call(*version_args)
        if (result['provisioningState'] != 'Succeeded'
                or result.get('replicationStatus', {}).get('aggregatedState') != 'Completed'):
            raise RuntimeError('Published version is not completely replicated')
        manifest = factory.manifest(image, value['version'],
            dict(env, GITHUB_RUN_ID=value['buildRunId']), details(spec), [])
        manifest.update(galleryImageVersionId=result['id'], imageDefinition=spec['gallery']['name'],
            region=azure.location, replication=dict(status=result['replicationStatus'],
            profile=result['publishingProfile']), importRoute='packer-azure-arm-direct-gallery',
            buildRunUrl=f"https://github.com/{env['GITHUB_REPOSITORY']}/actions/runs/{value['buildRunId']}",
            publishRunUrl=f"https://github.com/{env['GITHUB_REPOSITORY']}/actions/runs/{env['GITHUB_RUN_ID']}")
        factory.validate_manifest(manifest, image)
        write(root / 'published-manifest.json', manifest)
    finally:
        if process is not None and process.poll() is None:
            os.killpg(process.pid, signal.SIGINT)
            try:
                process.wait(timeout=120)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait(timeout=30)
        if output:
            output.close()
        if raw_log.exists():
            safe = sanitized(raw_log.read_text(errors='replace'))
            (root / 'build.log').write_text(safe)
            (root / 'build.log').chmod(0o600)
            status['expectedFailureMarker'] = 'FACTORY_EXPECTED_FAILURE_42' in safe
            raw_log.unlink()
        try:
            azure.cleanup(run_prefix)
            status['cleanupComplete'] = True
            print('Build group empty; scoped cleanup confirmed')
        finally:
            status['finishedAt'] = time.time()
            write(root / 'import-status.json', status)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['prepare', 'verify', 'build', 'cleanup'])
    parser.add_argument('--image', default='ubuntu')
    parser.add_argument('--version')
    parser.add_argument('--directory', type=Path, required=True)
    parser.add_argument('--failure', action='store_true')
    args = parser.parse_args()
    env = dict(os.environ)
    if args.command == 'prepare':
        write(args.directory / 'request.json', request(args.image, args.version, env))
    elif args.command == 'cleanup':
        azure = Azure(env)
        status_path = azure.directory / 'import-status.json'
        if status_path.exists():
            intent = json.loads(status_path.read_text())
            if (intent['buildPrefix'] != prefix(env) or intent['subscription'] != azure.subscription
                    or intent['buildResourceGroup'] != azure.group):
                raise ValueError('Cleanup intent does not belong to this exact run and target')
            azure.cleanup(prefix(env))
        elif azure.inventory():
            raise ValueError('No build intent: refusing to adopt/delete existing resources')
        print('Build group empty')
    else:
        value = json.loads((args.directory / 'request.json').read_text())
        if args.command == 'verify':
            verify(value, args.image, env)
            print('Packer source/run/spec/tool inputs verified; no Azure image has been built yet')
        else:
            build(value, args.image, env, Path(env['RUNNER_TEMP']), args.failure)
