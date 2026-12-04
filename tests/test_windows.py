"""Offline Windows boundaries: metadata, credential-free bootstrap and tutorials."""
import copy
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from test_contract import ROOT, load

adapter = load('windows_packer_tests', 'scripts/packer.py')


class Windows(unittest.TestCase):
    def test_base_flags_security_os_and_plan_checked_before_creation(self):
        spec = adapter.factory.load_spec('windows')
        base = json.loads((ROOT / 'examples/windows/base-metadata.json').read_text())
        adapter.check_base(spec, base)
        definition = dict(copy.deepcopy(base), osType='Windows', osState='Generalized', architecture='x64', hyperVGeneration='V2')
        next(f for f in definition['features'] if f['name'] == 'SecurityType')['value'] = 'TrustedLaunchSupported'
        adapter.check_capabilities(spec, base, definition)
        for field, wrong in [('name', 'latest'), ('architecture', 'Arm64'), ('plan', {'name': 'paid-plan'})]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                adapter.check_base(spec, dict(base, **{field: wrong}))
        for feature in ['SecurityType', 'IsAcceleratedNetworkSupported', 'IsHibernateSupported']:
            bad = copy.deepcopy(base)
            next(f for f in bad['features'] if f['name'] == feature)['value'] = 'False'
            with self.subTest(feature=feature), self.assertRaises(ValueError):
                adapter.check_base(spec, bad)
        with self.assertRaises(ValueError):
            adapter.check_capabilities(spec, base, base)  # combined base != selected definition subset

    def test_windows_contract_and_manifest_do_not_invent_disk_hash(self):
        spec = adapter.factory.load_spec('windows')
        env = dict(GITHUB_REPOSITORY='example/factory', GITHUB_SHA='a' * 40, GITHUB_RUN_ID='1', BUILD_RUN_ID='1')
        request = adapter.request('windows', '0.1.0', env)
        adapter.verify(request, 'windows', env)
        manifest = adapter.factory.manifest('windows', '0.1.0', env, adapter.details(spec), [])
        self.assertEqual(manifest['osType'], 'Windows')
        self.assertEqual(manifest['artifactType'], 'azure-gallery-version')
        self.assertEqual(manifest['disks'], [])
        for field, wrong in [('osDiskGiB', 32), ('securityType', 'ConfidentialVM')]:
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / 'image.json'
                path.write_text(json.dumps(dict(spec, **{field: wrong})))
                with patch.object(adapter.factory, 'spec_path', return_value=path), self.assertRaises(ValueError):
                    adapter.factory.load_spec('windows')

    def test_no_vault_https_exact_runner_and_no_explicit_password(self):
        hcl = (ROOT / 'images/windows/windows.pkr.hcl').read_text()
        for pattern in [r'skip_create_build_key_vault\s*=\s*true', r'winrm_use_ssl\s*=\s*true',
                        r'winrm_insecure\s*=\s*true', r'allowed_inbound_ip_addresses\s*=\s*\[var.runner_cidr\]']:
            self.assertRegex(hcl, pattern)
        self.assertNotIn('winrm_password', hcl)
        script = (ROOT / 'images/windows/bootstrap.ps1').read_text()
        self.assertIn("-RemoteAddress '${runner_cidr}'", script)
        self.assertIn('-LocalPort 5986', script)
        self.assertIn('AllowUnencrypted -Value $false', script)
        self.assertNotIn('0.0.0.0/0', script)
        role = (ROOT / 'infra/packer-build-role.bicep').read_text()
        self.assertIn('param windowsBootstrap bool = false', role)
        self.assertIn('Microsoft.Compute/virtualMachines/extensions/write', role)
        self.assertNotIn('Microsoft.KeyVault/', role)

    def test_updates_restart_sysprep_and_first_boot_cleanup(self):
        hcl = (ROOT / 'images/windows/windows.pkr.hcl').read_text()
        self.assertEqual(hcl.count('provisioner "windows-restart"'), 2)
        self.assertEqual(hcl.count('elevated_user     = "SYSTEM"'), 2)
        self.assertEqual(hcl.count('elevated_password = ""'), 2)
        self.assertEqual(hcl.count('script           = "images/windows/updates.ps1"'), 2)
        updates = (ROOT / 'images/windows/updates.ps1').read_text()
        self.assertIn('Microsoft.Update.Session', updates)
        self.assertIn("$round -notin @('1', '2')", updates)
        final = (ROOT / 'images/windows/sysprep.ps1').read_text()
        for value in ['Remove-LocalUser -Name packer', 'FirstBootCleanup.ps1', 'SetupComplete.cmd',
                      '/oobe /generalize /quiet /quit', 'IMAGE_STATE_GENERALIZE_RESEAL_TO_OOBE']:
            self.assertIn(value, final)
        self.assertIn('$invoke + "`r`n" + $existing', final)
        self.assertIn('skip_clean  = true', hcl)
        self.assertIn('FACTORY_DELIBERATE_FAILURE=${var.deliberate_failure}', hcl)
        baseline = (ROOT / 'images/windows/baseline.ps1').read_text()
        self.assertLess(baseline.index('FACTORY_EXPECTED_FAILURE_42'), baseline.index('$directory'))
        self.assertIn('exit 42', baseline)

    def test_definition_parameters_honor_explicit_image_selector(self):
        import sys
        command = [sys.executable, str(ROOT / 'scripts/catalog.py'), 'parameters']
        all_values = json.loads(subprocess.check_output(command))['parameters']['imageDefinitions']['value']
        selected = json.loads(subprocess.check_output(command + ['--image', 'windows']))['parameters']['imageDefinitions']['value']
        self.assertEqual(len(all_values), 3)
        self.assertEqual(len(selected), 1)
        self.assertEqual(selected[0]['name'], 'windows-server-2025-gen2')

    def test_tutorial_commands_and_gate_are_explicit(self):
        runner = load('windows_tutorial_tests', 'scripts/run-windows-tutorial.py')
        subprocess.run(['bash', '-n'], input=runner.commands(), text=True, check=True)
        ci = (ROOT / '.github/workflows/ci.yml').read_text()
        self.assertIn('scripts/run-windows-tutorial.py', ci)
        self.assertNotIn('id-token: write', ci)
        pub = (ROOT / '.github/workflows/publish.yml').read_text()
        self.assertIn('PACKER_WINDOWS_AZURE_CLIENT_ID', pub)
        self.assertIn('PACKER_WINDOWS_BUILD_RESOURCE_GROUP', pub)
        self.assertIn("inputs.image == 'windows' && 115 || 90", pub)
        wrapper = (ROOT / 'scripts/packer.py').read_text()
        self.assertIn("ingress_port = '5986' if windows else '22'", wrapper)
        self.assertIn('watchdog_minutes = 90 if windows else 45', wrapper)
        self.assertIn("'--signal=INT', '--kill-after=120s'", wrapper)
