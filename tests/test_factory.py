"""Builder-neutral contract and migration regression tests (no Azure)."""
import copy
import json
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch
from test_contract import ROOT, load

factory = load('factory_policy', 'scripts/factory.py')
release = load('factory_release', 'scripts/release.py')


class MultiImage(unittest.TestCase):
    def manifest(self):
        spec = factory.load_spec('nixos')
        return factory.manifest('nixos', '0.1.0', dict(GITHUB_REPOSITORY='example/factory',
            GITHUB_SHA='a' * 40, GITHUB_RUN_ID='1'), dict(lockSha256=factory.digest(ROOT / 'flake.lock'),
            nixVersion='test', nixpkgsRevision=spec['baseImage']['version'], stateFileSystemLabel='work-state'),
            [dict(file='os.vhd', lun=None, bytes=factory.disk_bytes(spec) + 512,
                  virtualBytes=factory.disk_bytes(spec), sha256='b' * 64)])

    def test_registered_specs_and_parameters(self):
        specs = factory.catalog()
        self.assertEqual([s['id'] for s in specs], ['nixos'])
        generated = json.loads(subprocess.check_output(['python3', 'scripts/catalog.py', 'parameters'], cwd=ROOT))
        self.assertEqual(generated['parameters']['imageDefinitions']['value'], factory.definitions())
        self.assertEqual(factory.definitions()[0]['osType'], 'Linux')
        self.assertTrue(factory.definitions()[0]['diskUploader'])

    def test_schema_rejects_bad_specs(self):
        spec = factory.load_spec('nixos')
        for field, value in [('osDiskGiB', True), ('osDiskGiB', 0), ('osDiskGiB', 4096),
                             ('id', '../escape'), ('securityType', 'magic'), ('typo', 32)]:
            bad = dict(spec, **{field: value})
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                factory.validate(bad, factory.schema('image'))
        with self.assertRaises(ValueError):
            factory.validate(spec, {'unsupported': True})

    def test_spec_disk_size_is_not_a_flake_constant(self):
        text = (ROOT / 'flake.nix').read_text()
        self.assertIn('spec.osDiskGiB * 1024', text)
        self.assertNotIn('32768', text)

    def test_version_and_safe_image_names(self):
        self.assertEqual(factory.release_tag('ubuntu-lts', '1.2.10'), 'ubuntu-lts/1.2.10')
        for value in ['1.2', '01.2.3', '1.2.3;exit', '1.2.-1', '2147483648.0.0']:
            with self.assertRaises(ValueError):
                factory.version(value)
        for image in ['../nixos', 'nixos\nattack', 'NixOS', 'x/y']:
            with self.assertRaises(ValueError):
                factory.spec_path(image)

    def test_manifest_binds_spec_and_has_typed_adapter_metadata(self):
        value = self.manifest()
        factory.validate_manifest(value, 'nixos')
        self.assertEqual(value['builder'], 'nix')
        self.assertEqual(value['artifactType'], 'fixed-vhd')
        self.assertNotIn('nixVersion', value)
        for field, wrong in [('image', 'other'), ('specSha256', '0' * 64), ('osDiskGiB', 40),
                             ('builder', 'packer'), ('schemaVersion', 1), ('artifactType', 'azure-gallery-version')]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                factory.validate_manifest(dict(value, **{field: wrong}), 'nixos')
        bad = copy.deepcopy(value)
        bad['builderDetails']['lockSha256'] = '0' * 64
        with self.assertRaises(ValueError):
            factory.validate_manifest(bad, 'nixos')
        for field, wrong in [('nixVersion', True), ('stateFileSystemLabel', '../escape'), ('unknown', 'value')]:
            bad = copy.deepcopy(value)
            bad['builderDetails'][field] = wrong
            with self.subTest(field=field), self.assertRaises(ValueError):
                factory.validate_manifest(bad, 'nixos')
        bad = copy.deepcopy(value)
        bad['disks'][0]['virtualBytes'] -= 1024**2
        with self.assertRaises(ValueError):
            factory.validate_manifest(bad, 'nixos')

    def test_cloud_capture_contract_does_not_invent_disk_hash(self):
        spec = copy.deepcopy(factory.load_spec('nixos'))
        spec.update(id='example-cloud', builder='packer')
        value = self.manifest()
        value.update(image='example-cloud', builder='packer', artifactType='azure-gallery-version', disks=[])
        with patch.object(factory, 'load_spec', return_value=spec), patch.object(factory, 'digest', return_value=value['specSha256']):
            factory.validate_manifest(value, 'example-cloud')
            value['disks'] = [dict(file='os.vhd', lun=None, bytes=513, virtualBytes=1, sha256='b' * 64)]
            with self.assertRaises(ValueError):
                factory.validate_manifest(value, 'example-cloud')

    def test_release_binds_image_version_source_and_replication(self):
        value = self.manifest()
        value.update(galleryImageVersionId='/subscriptions/example-subscription/resourceGroups/example-group/providers/Microsoft.Compute/galleries/example-gallery/images/nixos-gen2/versions/0.1.0',
                     replication={'status': {'aggregatedState': 'Completed'}})
        env = dict(IMAGE_ID='nixos', GITHUB_REPOSITORY='example/factory', GITHUB_SHA='a' * 40, BUILD_RUN_ID='1',
                   AZURE_SUBSCRIPTION_ID='example-subscription', IMAGE_RESOURCE_GROUP='example-group',
                   IMAGE_GALLERY_NAME='example-gallery')
        args = release.release_arguments(value, Path('published-manifest.json'), env)
        self.assertEqual(args[3], 'nixos/0.1.0')
        for key, wrong in [('galleryImageVersionId', '/example/images/other/versions/0.1.0'),
                           ('replication', {}), ('commit', 'f' * 40)]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                release.release_arguments(dict(value, **{key: wrong}), Path('manifest.json'), env)

    def test_cli_rejects_unknown_selector_before_execution(self):
        value = subprocess.run(['python3', 'scripts/catalog.py', 'select', '--image', 'missing'], cwd=ROOT, capture_output=True)
        self.assertNotEqual(value.returncode, 0)
        self.assertEqual(value.stdout, b'')
        value = subprocess.check_output(['python3', 'scripts/catalog.py', 'definition', '--image', 'nixos'], cwd=ROOT, text=True)
        self.assertEqual(value.strip(), factory.load_spec('nixos')['gallery']['name'])

    def test_multi_definition_bootstrap_does_not_grant_disk_identity_to_direct_builders(self):
        text = (ROOT / 'infra/gallery.bicep').read_text()
        self.assertIn('param imageDefinitions ImageDefinition[]', text)
        self.assertIn('for def in imageDefinitions', text)
        self.assertIn('roleAssignments: def.diskUploader ?', text)
        self.assertIn("resourceId('Microsoft.Compute/galleries/images', galleryName, def.name)", text)
        self.assertNotIn("guid(publisher.outputs.principalId", text)
        fixture = (ROOT / 'infra/tests/multiple-definitions.bicep').read_text()
        self.assertIn("osType: 'Windows'", fixture)
        self.assertIn("securityType: 'TrustedLaunch'", fixture)
        self.assertIn('diskUploader: false', fixture)

    def test_common_workflows_select_image_and_keep_privilege_separate(self):
        ci = (ROOT / '.github/workflows/ci.yml').read_text()
        pub = (ROOT / '.github/workflows/publish.yml').read_text()
        for text in [ci, pub]:
            self.assertIn('      image:', text)
            self.assertNotIn('name: nixos-image', text)
        self.assertIn('scripts/build.py --image', ci)
        self.assertIn('Verify the compressed artifact round trip without Azure', ci)
        self.assertIn('scripts/artifact.py verify', ci)
        self.assertIn('python3 scripts/release.py', pub)
        self.assertNotIn('gh release create "nixos/', pub)
        self.assertIn('scripts/catalog.py select', pub)
        self.assertNotIn('vars.IMAGE_DEFINITION_NAME', pub)
