import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


artifact = load('artifact', 'scripts/artifact.py')
trust = load('trust', 'scripts/trust-build.py')
safety = load('safety', 'scripts/public-safety.py')
identity = load('identity', 'images/nixos/modules/host-identity.py')
enroll = load('enroll', 'images/nixos/modules/tailscale-enroll.py')
publisher = load('publisher', 'scripts/publish-managed-disks.py')


class Contract(unittest.TestCase):
    def test_trust(self):
        run = dict(repository={'full_name': 'example/factory'}, head_repository={'full_name': 'example/factory'},
                   head_branch='main', head_sha='abc', event='push', path='.github/workflows/ci.yml',
                   status='completed', conclusion='success')
        self.assertTrue(trust.trusted(run, 'example/factory', 'abc'))
        for field, value in [('head_branch', 'feature'), ('event', 'pull_request'), ('conclusion', 'failure'),
                             ('path', 'other.yml'), ('head_sha', 'stale'),
                             ('head_repository', {'full_name': 'fork/factory'})]:
            with self.subTest(field=field):
                self.assertFalse(trust.trusted(dict(run, **{field: value}), 'example/factory', 'abc'))

    def test_fixed_vhd(self):
        with tempfile.TemporaryDirectory() as tmp:
            disk = Path(tmp) / 'os.vhd'
            footer = bytearray(512)
            footer[:8] = b'conectix'
            footer[48:56] = (1024**2).to_bytes(8, 'big')
            footer[60:64] = (2).to_bytes(4, 'big')
            disk.write_bytes(bytes(1024**2) + footer)
            self.assertEqual(artifact.inspect(disk)['virtualBytes'], 1024**2)
            footer[60:64] = (3).to_bytes(4, 'big')
            disk.write_bytes(bytes(1024**2) + footer)
            with self.assertRaises(ValueError):
                artifact.inspect(disk)

    def test_verification_free_space_budget(self):
        destination = Path('verified')
        with patch.object(artifact.shutil, 'disk_usage') as usage:
            usage.return_value.free = 1024 + 256 * 1024**2
            artifact.require_space(destination, 1024)
            usage.return_value.free -= 1
            with self.assertRaisesRegex(ValueError, 'Insufficient free space'):
                artifact.require_space(destination, 1024)

    def test_generated_files(self):
        for name in ['a/__pycache__/x.pyc', '.env', 'x.vhd', 'evidence/result.json', '.vscode/settings.json',
                     'build/output.json', 'image.tar.gz', '.pytest_cache/data', '.DS_Store', 'result-boot',
                     'gallery.bicep.json', 'saved.what-if.json', 'agent.deb']:
            self.assertTrue(safety.findings(Path(name), b''))
        self.assertFalse(safety.findings(Path('README.md'), b'# Public documentation'))

    def test_identity_reuses_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            identity.prepare(root, mounted=lambda _: False, log=lambda *a, **k: None)
            key = root / 'var/lib/factory-host-identity/ssh/ssh_host_ed25519_key'
            before = key.read_bytes()
            identity.prepare(root, mounted=lambda _: False, log=lambda *a, **k: None)
            self.assertEqual(before, key.read_bytes())
            self.assertEqual(key.stat().st_mode & 0o777, 0o600)

    def test_identity_state_backend(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            identity.prepare(root, mounted=lambda _: True, log=lambda *a, **k: None)
            self.assertEqual((root / 'run/factory-host-identity/ssh').resolve(), (root / 'srv/state/identity/ssh').resolve())

    def test_identity_symlink_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'srv/state').mkdir(parents=True)
            (root / 'srv/state/identity').symlink_to(root)
            with self.assertRaises(ValueError):
                identity.prepare(root, mounted=lambda _: True)

    def test_no_enrollment_without_tags(self):
        self.assertIsNone(enroll.settings({'tagsList': []}))
        with self.assertRaises(ValueError):
            enroll.settings({'tagsList': [{'name': enroll.SECRET_TAG, 'value': 'https://example.invalid'}]})

    def test_untrusted_vault_url_rejected(self):
        tags = [dict(name=enroll.SECRET_TAG, value='https://example.invalid/secrets/key'),
                dict(name=enroll.IDENTITY_TAG, value='00000000-0000-0000-0000-000000000000')]
        with self.assertRaises(ValueError):
            enroll.settings(dict(name='test-vm', tagsList=tags))

    def test_access_uri_redaction(self):
        self.assertNotIn('secret', publisher.redact('https://example.invalid' + '?sig=' + 'secret'))

    def test_publisher_requires_adopter_configuration(self):
        with self.assertRaises(ValueError):
            publisher.Publisher({})

    def test_actions_pinned_and_publish_manual_only(self):
        import re
        for path in (ROOT / '.github/workflows').glob('*.yml'):
            text = path.read_text()
            for action in re.findall(r'uses: ([^\s]+)', text):
                self.assertRegex(action, r'@[0-9a-f]{40}$')
            self.assertNotIn('pull_request_target', text)
        text = (ROOT / '.github/workflows/publish.yml').read_text()
        self.assertNotIn('pull_request:', text)
        self.assertIn("vars.IMAGE_FACTORY_PUBLISH_ENABLED == 'true'", text)
        self.assertIn('environment: image-publish', text)

    def test_fork_pr_cannot_reach_publication(self):
        run = dict(repository={'full_name': 'example/factory'},
                   head_repository={'full_name': 'contributor/factory'},
                   head_branch='main', head_sha='abc', path='.github/workflows/ci.yml',
                   status='completed', conclusion='success')
        for event in ('pull_request', 'pull_request_target', 'workflow_dispatch'):
            self.assertFalse(trust.trusted(dict(run, event=event), 'example/factory', 'abc'))
        workflow = (ROOT / '.github/workflows/publish.yml').read_text()
        trigger = workflow.split('permissions:', 1)[0]
        self.assertIn('workflow_dispatch:', trigger)
        for forbidden in ('pull_request', 'workflow_run', 'workflow_call'):
            self.assertNotIn(forbidden, trigger)
        verify = workflow.split('  verify:', 1)[1].split('  publish:', 1)[0]
        for gate in ("github.ref == 'refs/heads/main'", 'inputs.enablePublish',
                     "vars.IMAGE_FACTORY_PUBLISH_ENABLED == 'true'"):
            self.assertIn(gate, verify)
        self.assertNotIn('id-token: write', verify)
        ci = (ROOT / '.github/workflows/ci.yml').read_text()
        for forbidden in ('id-token: write', 'secrets: inherit', 'publish.yml'):
            self.assertNotIn(forbidden, ci)

    def test_community_agents_remain_a_separate_project(self):
        for name in ('flake.nix', 'flake.lock'):
            self.assertNotIn('nixos-azure-agents', (ROOT / name).read_text())

    def test_mermaid_notes_do_not_split_sequence_statements(self):
        import re
        for path in [ROOT / 'README.md', *(ROOT / 'docs').rglob('*.md')]:
            for block in re.findall(r'```mermaid\n(.*?)```', path.read_text(), re.S):
                if block.startswith('sequenceDiagram'):
                    for line in block.splitlines():
                        if line.strip().startswith('Note '):
                            # Mermaid treats bare semicolons as new statements.
                            text = re.sub(r'#\d+;', '', line)
                            self.assertNotIn(';', text, str(path))

    def test_local_markdown_heading_fragments(self):
        import re
        for path in ROOT.rglob('*.md'):
            if '.git' in path.parts:
                continue
            for dest in re.findall(r'!?\[[^\]]*\]\(([^)]+)\)', path.read_text()):
                if '://' in dest or '#' not in dest:
                    continue
                name, fragment = dest.split('#', 1)
                target = (path.parent / name).resolve() if name else path
                self.assertTrue(target.is_file(), (str(path), dest))
                if target.suffix == '.md':
                    # The plain headings used here follow GitHub's punctuation
                    # removal and space-to-hyphen fragment convention.
                    headings = re.findall(r'^#{1,6}\s+(.+)$', target.read_text(), re.M)
                    slugs = [re.sub(r'[^\w\s-]', '', h.lower()).replace(' ', '-') for h in headings]
                    self.assertIn(fragment, slugs, (str(path), dest))

    def test_tutorial_commands_are_executable_documentation(self):
        import re
        runner = load('tutorial', 'scripts/run-tutorial.py')
        shell, console = runner.commands()
        self.assertIn('nix build --no-update-lock-file .#default -L', shell)
        self.assertIn('machine.wait_for_unit', console)
        for name in runner.PAGES:
            text = (ROOT / name).read_text()
            marked = runner.PATTERN.findall(text)
            for language, body in re.findall(r'```(bash|python)\n(.*?)```', text, re.S):
                kinds = ('shell', 'interactive') if language == 'bash' else ('console',)
                self.assertTrue(any((kind, body) in marked for kind in kinds), (name, body))
        workflow = (ROOT / '.github/workflows/ci.yml').read_text()
        self.assertIn('  docs-execution:', workflow)
        self.assertIn('python3 -B scripts/run-tutorial.py', workflow)
        self.assertNotIn('az ', shell)
        self.assertNotIn('gh ', shell)

    def test_tutorial_requires_real_console_confirmation(self):
        runner = load('tutorial_console', 'scripts/run-tutorial.py')
        for line in ('TUTORIAL_CONSOLE_PASS\n', '>>> TUTORIAL_CONSOLE_PASS',
                     'In [5]: TUTORIAL_CONSOLE_PASS', '\x1b[32mIn [5]:\x1b[0m TUTORIAL_CONSOLE_PASS'):
            self.assertTrue(runner.console_confirmed(line), line)
        for line in ('print("TUTORIAL_CONSOLE_PASS")', 'In [5]: print("TUTORIAL_CONSOLE_PASS")',
                     'Traceback (most recent call last):', 'not TUTORIAL_CONSOLE_PASS'):
            self.assertFalse(runner.console_confirmed(line), line)

    def test_local_shell_syntax(self):
        subprocess.run(['bash', '-n', 'images/nixos/build.sh'], cwd=ROOT, check=True)


if __name__ == '__main__':
    unittest.main()
