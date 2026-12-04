"""No-cloud Packer policy, tool-integrity, request, cleanup and gate regressions."""
import copy
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile
from test_contract import ROOT, load

adapter = load('packer_adapter_tests', 'scripts/packer.py')
installer = load('packer_installer_tests', 'scripts/install-packer.py')


class Packer(unittest.TestCase):
    def env(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        return dict(RUNNER_TEMP=scratch.name, GITHUB_REPOSITORY='example/factory', GITHUB_SHA='a' * 40,
                    GITHUB_RUN_ID='1', BUILD_RUN_ID='1', GITHUB_RUN_ATTEMPT='1',
                    AZURE_SUBSCRIPTION_ID='example-subscription',
                    IMAGE_RESOURCE_GROUP='retained-gallery', PACKER_BUILD_RESOURCE_GROUP='exclusive-build',
                    IMAGE_LOCATION='example-region')

    def resource(self, name='ifexamplevm', kind='Microsoft.Compute/virtualMachines'):
        return dict(name=name, type=kind, id=f'/subscriptions/example/resourceGroups/exclusive-build/providers/{kind}/{name}')

    def test_checksum_before_single_member_extraction(self):
        archive = io.BytesIO()
        with zipfile.ZipFile(archive, 'w') as stream:
            stream.writestr('packer', b'fixture-binary')
            stream.writestr('../escape', b'not-extracted')
        data = archive.getvalue()
        self.assertEqual(installer.unpack(data, hashlib.sha256(data).hexdigest(), 'packer'), b'fixture-binary')
        with self.assertRaises(ValueError):
            installer.unpack(data, '0' * 64, 'packer')

    def test_installer_does_not_install_on_developer_mac(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(installer.platform, 'system', return_value='Darwin'):
            destination = Path(tmp) / 'not-created'
            with self.assertRaises(ValueError):
                installer.install(destination)
            self.assertFalse(destination.exists())

    def test_real_request_binding_without_fake_disk_artifact(self):
        env = self.env()
        value = adapter.request('ubuntu', '0.1.0', env)
        adapter.verify(value, 'ubuntu', env)
        self.assertEqual(value['kind'], 'packer-inputs-v1')
        self.assertNotIn('galleryImageVersionId', value)
        for field, wrong in [('commit', 'b' * 40), ('specSha256', '0' * 64),
                             ('image', 'nixos'), ('buildRunId', '2'), ('unknown', True)]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                adapter.verify(dict(value, **{field: wrong}), 'ubuntu', env)
        bad = copy.deepcopy(value)
        bad['builderDetails']['packerVersion'] = 'latest'
        with self.assertRaises(ValueError):
            adapter.verify(bad, 'ubuntu', env)

    def test_ubuntu_rejects_unimplemented_contracts_and_unpinned_bases(self):
        original = adapter.factory.load_spec('ubuntu')
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'image.json'
            for field, value in [('osDiskGiB', 16), ('securityType', 'TrustedLaunch'), ('id', 'windows')]:
                path.write_text(json.dumps(dict(original, **{field: value})))
                with patch.object(adapter.factory, 'spec_path', return_value=path), self.assertRaises(ValueError):
                    adapter.factory.load_spec('ubuntu')
            bad = copy.deepcopy(original)
            bad['baseImage']['version'] = 'latest'
            path.write_text(json.dumps(bad))
            with patch.object(adapter.factory, 'spec_path', return_value=path), self.assertRaises(ValueError):
                adapter.factory.load_spec('ubuntu')

    def test_cleanup_refuses_unknown_names_types_and_scope(self):
        self.assertEqual(adapter.owned([self.resource()], 'exclusive-build', 'ifexample'), [self.resource()])
        for resource in [self.resource('unrelated'), self.resource(kind='Microsoft.KeyVault/vaults'),
                         dict(self.resource(), id='/subscriptions/example/resourceGroups/other/providers/example')]:
            with self.assertRaises(ValueError):
                adapter.owned([resource], 'exclusive-build', 'ifexample')

    def test_cleanup_vm_then_nic_then_disk_and_no_mutation_replay(self):
        azure = adapter.Azure(self.env())
        resources = [self.resource(kind='Microsoft.Compute/disks'), self.resource(),
                     self.resource(kind='Microsoft.Network/networkInterfaces')]
        with patch.object(azure, 'inventory', side_effect=[resources, resources, [resources[2], resources[0]], [resources[0]], []]), patch.object(azure, 'call') as call:
            azure.cleanup('ifexample')
            ids = [args.args[-1] for args in call.call_args_list]
            self.assertEqual(ids, [resources[i]['id'] for i in [1, 2, 0]])
        azure = adapter.Azure(self.env())
        with patch.object(azure, 'inventory', return_value=[self.resource()]), patch.object(azure, 'call', side_effect=RuntimeError('ambiguous')) as call:
            with self.assertRaises(RuntimeError):
                azure.cleanup('ifexample')
            with self.assertRaisesRegex(RuntimeError, 'Previously attempted deletion'):
                azure.cleanup('ifexample')
            self.assertEqual(call.call_count, 1)

    def test_retained_and_build_groups_must_be_separate(self):
        with self.assertRaises(ValueError):
            adapter.Azure(dict(self.env(), PACKER_BUILD_RESOURCE_GROUP='retained-gallery'))

    def test_attempt_prefix_is_stable_and_distinct(self):
        env = self.env()
        self.assertEqual(adapter.prefix(env), adapter.prefix(env))
        self.assertNotEqual(adapter.prefix(env), adapter.prefix(dict(env, GITHUB_RUN_ATTEMPT='2')))
        self.assertRegex(adapter.prefix(env), '^if[0-9a-f]{8}$')

    def test_deprovision_account_removal_is_last_privileged_command(self):
        script = (ROOT / 'images/ubuntu/deprovision.sh').read_text()
        remove_user = script.index('sudo /usr/sbin/waagent -deprovision+user -force')
        self.assertLess(script.index('sudo rm -f /etc/ssh/ssh_host_*'), remove_user)
        self.assertEqual(script[remove_user:].splitlines()[1:], ['sync'])
        self.assertIn('skip_clean = true', (ROOT / 'images/ubuntu/ubuntu.pkr.hcl').read_text())

    def test_log_secrets_are_not_published(self):
        text = adapter.sanitized('normal event\nAuthorization: Bearer opaque\npassword=value\nurl?sig=credential\nFACTORY_EXPECTED_FAILURE_42')
        self.assertNotIn('opaque', text)
        self.assertNotIn('credential\n', text)
        self.assertIn('normal event', text)
        self.assertIn('FACTORY_EXPECTED_FAILURE_42', text)

    def test_no_subscription_or_role_management_build_grant(self):
        text = (ROOT / 'infra/packer-build-role.bicep').read_text()
        self.assertIn('assignableScopes: [resourceGroup().id]', text)
        self.assertNotIn('Microsoft.Authorization/roleAssignments/write', text)
        self.assertNotIn("'*'", text)
        self.assertNotIn('Microsoft.Storage/', text)
        self.assertNotIn('Microsoft.KeyVault/', text)

    def test_runtime_keeps_gate_and_single_runner_cidr(self):
        hcl = (ROOT / 'images/ubuntu/ubuntu.pkr.hcl').read_text()
        self.assertRegex(hcl, r'allowed_inbound_ip_addresses\s*=\s*\[var.runner_cidr\]')
        self.assertNotIn('0.0.0.0/0', hcl)
        pub = (ROOT / '.github/workflows/publish.yml').read_text()
        self.assertIn('environment: image-publish', pub)
        self.assertIn('PACKER_AZURE_CLIENT_ID', pub)
        self.assertIn('scripts/packer.py verify', pub)
        self.assertIn('steps.azure-login.outcome', pub)
        ci = (ROOT / '.github/workflows/ci.yml').read_text()
        self.assertNotIn("if: needs.offline.outputs.builder == 'nix'", ci)
        self.assertIn('scripts/run-ubuntu-tutorial.py', ci)
        guide = (ROOT / 'docs/images/ubuntu.md').read_text()
        self.assertIn('fmt -check -diff', guide)
        self.assertIn('validate -var-file=examples/ubuntu/offline.pkrvars.json', guide)
        runner = load('ubuntu_docs_test', 'scripts/run-ubuntu-tutorial.py')
        import subprocess
        subprocess.run(['bash', '-n'], input=runner.commands(), text=True, check=True)
        self.assertNotIn('id-token: write', ci)
