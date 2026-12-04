"""Proposed managed-disk import. No account keys, VM, snapshot or RBAC operations.

Compute issues a disk-specific writable SAS for 3600 seconds. Never persist it.
Failures revoke access and retain disks that received/possibly received data;
confirmed-created blank disks are deleted because revoke validates an absent VHD.
Success deletes data sources only after regional replication completes.
Journal/artifacts contain resource IDs, not SAS.
"""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import factory

def redact(text):
    text = re.sub(r'https://[^\s<>\"\']+', '<redacted-uri>', text)
    return re.sub(r'(?i)(sig=)[^&\s]+', r'\1<redacted>', text)


class Publisher:
    def __init__(self, env=os.environ):
        self.env = env
        for key in ('RUNNER_TEMP', 'AZURE_SUBSCRIPTION_ID', 'IMAGE_RESOURCE_GROUP',
                    'IMAGE_GALLERY_NAME', 'IMAGE_LOCATION', 'BUILD_RUN_ID',
                    'GITHUB_RUN_ID', 'GITHUB_RUN_ATTEMPT', 'IMAGE_DEFINITION_NAME'):
            if not env.get(key):
                raise ValueError(f'Missing {key}')
        if not re.fullmatch(r'[0-9a-fA-F-]{36}', env['AZURE_SUBSCRIPTION_ID']):
            raise ValueError('Invalid subscription ID')
        self.subscription = env['AZURE_SUBSCRIPTION_ID']
        for key in ('BUILD_RUN_ID', 'GITHUB_RUN_ID', 'GITHUB_RUN_ATTEMPT'):
            if not re.fullmatch(r'[0-9]+', env[key]):
                raise ValueError(f'Invalid {key}')
        self.root = Path(env['RUNNER_TEMP'])
        self.rg = env['IMAGE_RESOURCE_GROUP']
        self.gallery = env['IMAGE_GALLERY_NAME']
        self.location = env['IMAGE_LOCATION']
        self.definition = env['IMAGE_DEFINITION_NAME']
        self.prefix = (f"if-{env['BUILD_RUN_ID']}-{env['GITHUB_RUN_ID']}-"
                       f"{env['GITHUB_RUN_ATTEMPT']}")
        if len(self.prefix) > 74:
            raise ValueError('Disk name prefix too long')
        self.journal = {'route': 'managed-disk-upload', 'disks': [],
                        'replicationComplete': False, 'cleanupErrors': []}
        self.sensitive = self.root / 'managed-disk-upload-private'

    def save(self):
        (self.root / 'import-status.json').write_text(json.dumps(self.journal, indent=2) + '\n')

    def az(self, *args):
        command = ['az', *args, '--subscription', self.subscription, '--only-show-errors', '-o', 'json']
        result = subprocess.run(command, env=self.env, capture_output=True, text=True)
        if result.returncode:
            raise RuntimeError(f"Azure {' '.join(args[:3])} failed: {redact(result.stderr)}")
        return json.loads(result.stdout) if result.stdout.strip() else None

    def version_args(self):
        return ('--resource-group', self.rg, '--gallery-name', self.gallery,
                '--gallery-image-definition', self.definition)

    def preflight(self):
        if not shutil.which('azcopy'):
            raise RuntimeError('Hosted runner must provide AzCopy v10; no writes performed')
        manifest = json.loads((self.root / 'verified/manifest.json').read_text())
        spec = factory.validate_manifest(manifest, self.env.get('IMAGE_ID', 'nixos'))
        if manifest['artifactType'] != 'fixed-vhd' or spec['gallery']['name'] != self.definition:
            raise ValueError('Selected spec does not match disk publisher target')
        assert re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+', manifest['version'])
        assert (manifest['hyperVGeneration'], manifest['securityType'], manifest['osState'],
                manifest['architecture']) == ('V2', 'Standard', 'Generalized', 'x86_64')
        assert manifest['schemaVersion'] == 2 and manifest['stateDiskIncluded'] is False
        assert [d['file'] for d in manifest['disks']] == ['os.vhd']
        assert [d['lun'] for d in manifest['disks']] == [None]
        for disk in manifest['disks']:
            path = self.root / 'verified' / disk['file']
            assert path.stat().st_size == disk['bytes'] == disk['virtualBytes'] + 512
            with path.open('rb') as stream:
                stream.seek(-512, 2)
                footer = stream.read(512)
            assert footer[:8] == b'conectix' and int.from_bytes(footer[60:64], 'big') == 2
            assert int.from_bytes(footer[48:56], 'big') == disk['virtualBytes']
        versions = self.az('sig', 'image-version', 'list', *self.version_args())
        if any(v['name'] == manifest['version'] for v in versions):
            raise RuntimeError('Refusing to overwrite an existing image version')
        definition = self.az('sig', 'image-definition', 'show', '--resource-group', self.rg,
                             '--gallery-name', self.gallery, '--gallery-image-definition', self.definition)
        assert (definition['hyperVGeneration'], definition['osType'], definition['osState']) == ('V2', 'Linux', 'Generalized')
        assert definition.get('architecture', 'x64') == 'x64'
        assert not any(f['name'] == 'SecurityType' and f['value'] != 'Standard' for f in definition.get('features', []))
        existing = self.az('disk', 'list', '--resource-group', self.rg)
        if any(d['name'] == self.prefix + '-os' for d in existing):
            raise RuntimeError('Refusing existing temporary disk names')
        return manifest

    def upload(self, disk):
        assert disk['file'] == 'os.vhd' and disk['lun'] is None
        name = f'{self.prefix}-os'
        disk_id = f'/subscriptions/{self.subscription}/resourceGroups/{self.rg}/providers/Microsoft.Compute/disks/{name}'
        entry = {'name': name, 'id': disk_id, 'created': False, 'accessMayBeActive': False,
                 'uploadStarted': False, 'uploadComplete': False,
                 'deleted': False, 'uploadBytes': disk['bytes']}
        self.journal['disks'].append(entry)
        self.save()  # creation intent survives ambiguous API timeout; never delete an unconfirmed disk
        args = ['disk', 'create', '--resource-group', self.rg, '--name', name,
                '--location', self.location, '--upload-type', 'Upload',
                '--upload-size-bytes', str(disk['bytes']), '--sku', 'Standard_LRS',
                '--data-access-auth-mode', 'None', '--network-access-policy', 'AllowAll',
                '--tags', 'image-factory-temporary=true', f"publish-run={self.env['GITHUB_RUN_ID']}"]
        args += ['--os-type', 'Linux', '--hyper-v-generation', 'V2', '--security-type', 'Standard']
        self.az(*args)
        entry['created'] = True
        entry['accessMayBeActive'] = True  # revoke even if grant response is lost
        self.save()
        access = self.az('disk', 'grant-access', '--resource-group', self.rg, '--name', name,
                         '--access-level', 'Write', '--duration-in-seconds', '3600')
        # Current Compute/CLI response uses accessSAS (REST AccessUri schema).
        # Older CLI serializers/examples use accessSas. Never log the response.
        sas = access.get('accessSAS') or access.get('accessSas')
        if not isinstance(sas, str) or not sas.startswith('https://') or '\n' in sas or '\r' in sas:
            raise RuntimeError('Unexpected disk access URI')
        if self.env.get('GITHUB_ACTIONS') == 'true':
            print(f"::add-mask::{sas.replace('%', '%25')}", flush=True)
        # Never log the command, URI, job plans or raw AzCopy output as artifacts.
        self.sensitive.mkdir(mode=0o700, exist_ok=True)
        copy_env = dict(self.env, AZCOPY_LOG_LOCATION=str(self.sensitive),
                        AZCOPY_JOB_PLAN_LOCATION=str(self.sensitive))
        entry['uploadStarted'] = True
        self.save()  # after this point a failed copy may contain data: retain it
        result = subprocess.run(['azcopy', 'copy', str(self.root / 'verified' / disk['file']), sas,
                                 '--blob-type', 'PageBlob', '--overwrite=true',
                                 '--output-level=quiet', '--log-level=NONE'],
                                env=copy_env, capture_output=True, text=True)
        if result.returncode:
            raise RuntimeError(f'AzCopy failed ({result.returncode}): {redact(result.stderr)}')
        entry['uploadComplete'] = True
        self.save()
        self.az('disk', 'revoke-access', '--resource-group', self.rg, '--name', name)
        entry['accessMayBeActive'] = False
        self.save()
        return disk_id

    def wait_replication(self, version):
        deadline = time.monotonic() + 2700
        while time.monotonic() < deadline:
            value = self.az('sig', 'image-version', 'show', *self.version_args(),
                            '--gallery-image-version', version, '--expand', 'ReplicationStatus')
            if value.get('storageProfile', {}).get('dataDiskImages'):
                raise RuntimeError('Refusing image version containing data disk images')
            if value['provisioningState'] == 'Failed':
                raise RuntimeError('Image version provisioning failed; sources retained')
            status = value.get('replicationStatus') or {}
            if status.get('aggregatedState') == 'Failed':
                raise RuntimeError('Regional replication failed; sources retained')
            regions = status.get('summary') or []
            if (value['provisioningState'] == 'Succeeded' and status.get('aggregatedState') == 'Completed'
                    and any(r['region'].replace(' ', '').lower() == self.location
                            and r['state'] == 'Completed' for r in regions)):
                return value
            time.sleep(20)
        raise RuntimeError('Replication completion not proven within 45 minutes; sources retained')

    def delete_owned_disk(self, entry):
        # Re-read immediately before delete. No detach, force, enumeration-based
        # cleanup or deletion of pre-existing/ambiguous/other-run resources.
        disk = self.az('disk', 'show', '--resource-group', self.rg, '--name', entry['name'])
        if (disk.get('name') != entry['name'] or disk.get('id', '').lower() != entry['id'].lower()
                or disk.get('managedBy') or disk.get('managedByExtended')
                or disk.get('tags') != {'image-factory-temporary': 'true',
                                       'publish-run': self.env['GITHUB_RUN_ID']}
                or disk.get('creationData', {}).get('createOption') != 'Upload'
                or disk.get('creationData', {}).get('uploadSizeBytes') != entry['uploadBytes']):
            raise RuntimeError(f"Refusing cleanup: disk ownership/attachment changed: {entry['id']}")
        self.az('disk', 'delete', '--resource-group', self.rg, '--name', entry['name'], '--yes')
        entry['deleted'] = True
        entry['accessMayBeActive'] = False

    def cleanup(self):
        for disk in self.journal['disks']:
            if not disk['created']:
                continue
            try:
                if not disk['uploadStarted']:
                    # No data was ever sent. Revoke finalizes/validates the VHD
                    # and can fail InvalidVhd for this empty endpoint. Delete the
                    # confirmed-created owned blank disk instead, once.
                    self.delete_owned_disk(disk)
                    disk['accessRevokedByDeletion'] = True
                    self.save()
                    continue
                if disk['accessMayBeActive']:
                    self.az('disk', 'revoke-access', '--resource-group', self.rg, '--name', disk['name'])
                    disk['accessMayBeActive'] = False
                if self.journal['replicationComplete']:
                    self.delete_owned_disk(disk)
            except RuntimeError as error:
                self.journal['cleanupErrors'].append(redact(str(error)))
            self.save()
        shutil.rmtree(self.sensitive, ignore_errors=True)

    def publish(self):
        self.save()
        try:
            manifest = self.preflight()
            self.journal['version'] = manifest['version']
            self.save()
            os_disk = self.upload(manifest['disks'][0])
            self.az('sig', 'image-version', 'create', *self.version_args(),
                    '--gallery-image-version', manifest['version'], '--location', self.location,
                    '--target-regions', self.location, '--replica-count', '1',
                    '--storage-account-type', 'Standard_LRS', '--exclude-from-latest', 'true',
                    '--os-snapshot', os_disk)
            version = self.wait_replication(manifest['version'])
            self.journal['replicationComplete'] = True
            self.journal['galleryImageVersionId'] = version['id']
            self.save()
            manifest.update(galleryImageVersionId=version['id'], buildRunId=self.env['BUILD_RUN_ID'],
                            imageDefinition=self.definition, region=self.location,
                            replication={'status': version['replicationStatus'],
                                         'publishingProfile': version['publishingProfile']},
                            buildRunUrl=f"https://github.com/{manifest['repository']}/actions/runs/{self.env['BUILD_RUN_ID']}",
                            publishRunUrl=f"https://github.com/{manifest['repository']}/actions/runs/{self.env['GITHUB_RUN_ID']}",
                            importRoute='managed-disks-os-only', temporaryDiskIds=[os_disk])
            (self.root / 'published-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
        finally:
            self.cleanup()
        if self.journal['cleanupErrors']:
            raise RuntimeError('Version published but temporary disk cleanup incomplete; inspect import-status.json')
        print('Published and replicated; temporary disks deleted; resource ID in publication artifact')


if __name__ == '__main__':
    try:
        Publisher().publish()
    except (RuntimeError, ValueError, AssertionError, KeyError) as error:
        print(redact(str(error)), file=sys.stderr)
        sys.exit(1)
