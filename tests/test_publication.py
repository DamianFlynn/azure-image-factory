import gzip
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from test_contract import artifact, publisher


class Publication(unittest.TestCase):
    def environment(self, root):
        return dict(RUNNER_TEMP=str(root), AZURE_SUBSCRIPTION_ID='00000000-0000-0000-0000-000000000000',
                    IMAGE_RESOURCE_GROUP='example-images', IMAGE_GALLERY_NAME='example_gallery',
                    IMAGE_LOCATION='example-region', IMAGE_DEFINITION_NAME='example-image',
                    BUILD_RUN_ID='1', GITHUB_RUN_ID='2', GITHUB_RUN_ATTEMPT='1')

    def test_generic_adopter_target(self):
        with tempfile.TemporaryDirectory() as tmp:
            value = publisher.Publisher(self.environment(Path(tmp)))
            self.assertEqual(value.definition, 'example-image')
            self.assertEqual(value.subscription, '00000000-0000-0000-0000-000000000000')

    def test_current_and_legacy_access_uri(self):
        for field in ('accessSAS', 'accessSas'):
            with self.subTest(field=field), tempfile.TemporaryDirectory() as tmp:
                value = publisher.Publisher(self.environment(Path(tmp)))
                calls = []
                uri = 'https://upload.example.invalid/temporary-access'

                def az(*args):
                    calls.append(args)
                    return {field: uri} if args[:2] == ('disk', 'grant-access') else {}

                value.az = az
                with patch.object(publisher.subprocess, 'run', return_value=subprocess.CompletedProcess([], 0)):
                    disk = value.upload(dict(file='os.vhd', lun=None, bytes=1024))
                self.assertIn('/resourceGroups/example-images/', disk)
                self.assertTrue(any(c[:2] == ('disk', 'revoke-access') for c in calls))
                self.assertNotIn(uri, (Path(tmp) / 'import-status.json').read_text())
                self.assertFalse(value.journal['disks'][0]['accessMayBeActive'])

    def test_failed_data_copy_revokes_and_retains(self):
        with tempfile.TemporaryDirectory() as tmp:
            value = publisher.Publisher(self.environment(Path(tmp)))
            calls = []

            def az(*args):
                calls.append(args)
                return {'accessSAS': 'https://upload.example.invalid/temporary-access'} if args[:2] == ('disk', 'grant-access') else {}

            value.az = az
            with patch.object(publisher.subprocess, 'run', return_value=subprocess.CompletedProcess([], 1, stderr='failed')):
                with self.assertRaises(RuntimeError):
                    value.upload(dict(file='os.vhd', lun=None, bytes=1024))
            value.cleanup()
            self.assertTrue(any(c[:2] == ('disk', 'revoke-access') for c in calls))
            self.assertFalse(any(c[:2] == ('disk', 'delete') for c in calls))
            self.assertFalse(value.sensitive.exists())

    def test_ambiguous_creation_never_deleted(self):
        with tempfile.TemporaryDirectory() as tmp:
            value = publisher.Publisher(self.environment(Path(tmp)))
            value.journal['disks'] = [dict(created=False)]
            with patch.object(value, 'az') as az:
                value.cleanup()
            az.assert_not_called()

    def test_attached_disk_cleanup_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            value = publisher.Publisher(self.environment(Path(tmp)))
            entry = dict(name='test', id='/example', uploadBytes=1024)
            with patch.object(value, 'az', return_value=dict(name='test', id='/example', managedBy='/vm')) as az:
                with self.assertRaises(RuntimeError):
                    value.delete_owned_disk(entry)
                self.assertEqual(az.call_count, 1)

    def test_artifact_tampering_and_source_binding(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            download = root / 'download'
            download.mkdir()
            footer = bytearray(512)
            footer[:8] = b'conectix'
            footer[48:56] = (1024**2).to_bytes(8, 'big')
            footer[60:64] = (2).to_bytes(4, 'big')
            disk = download / 'os.vhd'
            disk.write_bytes(bytes(1024**2) + footer)
            # Keep the byte-integrity fixture tiny. Production disk_bytes comes
            # from the validated GiB spec; the real 32-GiB path runs in hosted CI.
            env = dict(GITHUB_REPOSITORY='example/factory', GITHUB_SHA='a' * 40,
                       GITHUB_RUN_ID='1', BUILD_RUN_ID='1', IMAGE_ID='nixos')
            details = dict(lockSha256=artifact.digest('flake.lock'), nixVersion='test',
                           nixpkgsRevision=artifact.factory.load_spec('nixos')['baseImage']['version'],
                           stateFileSystemLabel='work-state')
            with patch.object(artifact.factory, 'disk_bytes', return_value=1024**2):
                metadata = artifact.factory.manifest('nixos', '0.1.0', env, details, [artifact.inspect(disk)])
            (download / 'manifest.json').write_text(json.dumps(metadata))
            with gzip.open(download / 'os.vhd.gz', 'wb') as stream:
                stream.write(disk.read_bytes())
            # Free space can be below logical VHD length: zero regions must
            # become holes while source/hash/footer verification stays strict.
            with patch.dict(os.environ, env), patch.object(artifact.factory, 'disk_bytes', return_value=1024**2), patch.object(artifact.shutil, 'disk_usage') as usage:
                usage.return_value.free = 256 * 1024**2 + 4096
                artifact.verify(download, root / 'verified')
                restored = root / 'verified/os.vhd'
                self.assertEqual(restored.read_bytes(), disk.read_bytes())
                # Physical sparsity is a Linux hosted-runner contract; some
                # developer filesystems eagerly allocate small seek gaps.
                if sys.platform.startswith('linux') and hasattr(restored.stat(), 'st_blocks'):
                    self.assertLess(restored.stat().st_blocks * 512, restored.stat().st_size)
                metadata['commit'] = 'f' * 40
                (download / 'manifest.json').write_text(json.dumps(metadata))
                with self.assertRaises(ValueError):
                    artifact.verify(download, root / 'rejected-source')
                metadata['commit'] = 'a' * 40
                metadata['disks'][0]['sha256'] = '0' * 64
                (download / 'manifest.json').write_text(json.dumps(metadata))
                with self.assertRaises(ValueError):
                    artifact.verify(download, root / 'rejected-hash')
