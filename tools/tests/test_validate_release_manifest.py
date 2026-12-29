"""Offline checks for the PR workflow, including actual Git change selection."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import unittest

import yaml


SCRIPT = Path(__file__).resolve().parents[1] / 'validate_release_manifest.py'


class ValidateManifestTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.folder = self.root / 'releases/send'
        self.folder.mkdir(parents=True)
        self.summary = self.root / 'summary.md'
        self.file = self.folder / 'sample.yaml'
        self.release = dict(product='SEND', version='sample', description='test', quarter='2027-Q1',
                            status='in-progress', **{'work-items': [
                                dict(id='PN-22516', sequence=1, qa_epic=None, repo='qe_suit',
                                     branch=None, strategies=['TA VERTICALE'], priority='Medium')]})
        self.save()

    def save(self):
        self.file.write_text(yaml.safe_dump({'release': self.release}), encoding='utf-8')

    def validate(self, *args, expected=0):
        result = subprocess.run([sys.executable, str(SCRIPT), *args], cwd=self.root, text=True,
                                capture_output=True, env={**os.environ, 'GITHUB_ACTIONS': 'true',
                                                         'GITHUB_STEP_SUMMARY': str(self.summary)})
        self.assertEqual(result.returncode, expected, result.stderr + result.stdout)
        return result.stdout

    def git(self, *args):
        return subprocess.check_output(['git', '-c', 'user.name=Test', '-c', 'user.email=test@example.org',
                                        *args], cwd=self.root, text=True).strip()

    def test_only_changed_product_manifests_from_merge_base(self):
        self.git('init', '-q', '-b', 'develop')
        (self.folder / 'unchanged.yaml').write_text('invalid')
        deleted = self.folder / 'deleted.yaml'
        deleted.write_text('invalid')
        self.git('add', '.')
        self.git('commit', '-qm', 'base')
        self.git('branch', 'feature')
        (self.folder / 'base-only.yaml').write_text('invalid')
        self.git('add', '.')
        self.git('commit', '-qm', 'develop changes')
        self.git('switch', '-q', 'feature')
        deleted.unlink()
        (self.folder.parent / 'template.yaml').write_text('invalid')
        (self.folder / 'README.md').write_text('ignored')
        self.file.write_text(self.file.read_text() + '\n')
        (self.folder / 'new file.yml').write_text('release: [bad')
        self.git('add', '.')
        self.git('commit', '-qm', 'feature changes')
        output = self.validate('--base', 'develop', '--informational')
        self.assertIn('Manifest verificati: 2 · Segnalazioni: 1', self.summary.read_text())
        self.assertIn('::warning file=releases/send/new file.yml::', output)
        self.assertIn('releases/send/sample.yaml · 0 segnalazioni', output)
        self.assertIn('Manifest verificati: 0', self.validate('--base', 'HEAD'))

    def test_aggregate_errors_with_context_and_informational_exit(self):
        self.release['work-items'][0].update(strategies=['TA VERTICALEE'], branch='feature/QA-2',
                                             priority='Wrong')
        self.save()
        output = self.validate(self.file, expected=1)
        self.assertIn('PN-22516 · work-items[1].strategies: strategia non valida', output)
        self.assertIn('TA VERTICALEE', output)
        self.assertIn('.priority non valida', output)
        self.assertIn('.branch: valorizzare qa_epic', output)
        self.assertEqual(output.count('::warning file='), 3)
        self.assertEqual(self.validate(self.file, '--informational'), output)

    def test_standard_nrt_git_fields_warn_even_if_empty(self):
        item = self.release['work-items'][0]
        item.update(strategies=['NRT TA STANDARD', 'NRT TM STANDARD'], size=0)
        self.save()
        output = self.validate(self.file)
        self.assertIn('PN-22516 · work-items[1] · Solo NRT STANDARD', output)
        self.assertIn('omettere il campo repo', output)
        self.assertIn('omettere il campo branch', output)
        self.assertEqual(output.count('::warning file='), 2)
        del item['repo']
        item.update(repos=['pn-b2b-client', 'qe_suit'], qa_epic='QA-123', branch='feature/QA-123')
        self.save()
        output = self.validate(self.file, '--informational')
        self.assertIn('QA-123 · PN-22516', output)
        self.assertIn('omettere il campo repos', output)
        self.assertIn('omettere il campo branch', output)

    def test_standard_nrt_requires_explicit_zero_from_planned(self):
        item = self.release['work-items'][0]
        del item['repo'], item['branch']
        for strategy in ('NRT TA STANDARD', 'NRT TM STANDARD'):
            item['strategies'] = [strategy]
            for status, size, expected in [('draft', None, False), ('planned', None, True),
                                           ('in-progress', 3, True), ('execution', 0.5, True),
                                           ('planned', 0, False), ('execution', 0.0, False)]:
                with self.subTest(strategy=strategy, status=status, size=size):
                    self.release['status'] = status
                    item['size'] = size
                    self.save()
                    output = self.validate(self.file)
                    self.assertEqual('indicare esplicitamente size: 0' in output, expected)
        del item['size']
        self.save()
        self.assertIn('indicare esplicitamente size: 0', self.validate(self.file))

    def test_ad_hoc_and_mixed_strategies_are_exempt(self):
        item = self.release['work-items'][0]
        for strategies in (['NRT TM AD-HOC'], ['NRT TA STANDARD', 'NRT TA AD-HOC'],
                           ['NRT TM STANDARD', 'TA VERTICALE']):
            with self.subTest(strategies=strategies):
                item.update(strategies=strategies, size=3)
                self.save()
                self.assertIn('0 segnalazioni', self.validate(self.file))

    def test_closed_release_does_not_get_new_nrt_warnings(self):
        self.release['status'] = 'closed'
        self.release['work-items'][0].update(strategies=['NRT TA STANDARD'], size=None)
        self.save()
        self.assertIn('0 segnalazioni', self.validate(self.file))

    def test_standard_nrt_warnings_do_not_mask_schema_errors(self):
        self.release['work-items'][0].update(strategies=['NRT TA STANDARD'], size=False)
        self.save()
        output = self.validate(self.file, expected=1)
        self.assertIn('numero non negativo richiesto', output)
        self.assertIn('indicare esplicitamente size: 0', output)

    def test_unreadable_manifest_does_not_stop_later_files(self):
        missing = self.folder / 'missing.yaml'
        directory = self.folder / 'directory.yaml'
        directory.mkdir()
        for path in (missing, directory):
            with self.subTest(path=path):
                output = self.validate(path, self.file, '--informational')
                self.assertIn(f'::warning file={path}::Impossibile leggere il manifest', output)
                self.assertIn(f'Manifest {self.file} · 0 segnalazioni', output)
                self.assertIn('Manifest verificati: 2 · Segnalazioni: 1', output)
                self.assertEqual(self.validate(path, self.file, expected=1), output)

    def test_invalid_utf8_is_reported_without_interrupting_validation(self):
        broken = self.folder / 'invalid.yaml'
        broken.write_bytes(b'release: \xff')
        output = self.validate(broken, self.file, '--informational')
        self.assertIn(f'::warning file={broken}::Codifica UTF-8 non valida', output)
        self.assertIn(f'Manifest {self.file} · 0 segnalazioni', output)
        self.assertEqual(self.validate(broken, self.file, expected=1), output)

    def test_duplicate_keys_and_invalid_documents(self):
        for raw, message in [('release: {status: draft, status: closed}', 'Chiave YAML duplicata'),
                             ('release: []', 'release deve essere una mappa')]:
            with self.subTest(raw=raw):
                self.file.write_text(raw)
                self.assertIn(message, self.validate(self.file, expected=1))

    def test_legacy_closed_is_reported_once(self):
        self.file.write_text('release: {status: closed}')
        output = self.validate(self.file, '--informational')
        self.assertIn('storica chiusa', output)
        self.assertEqual(output.count('::warning'), 1)

    def test_path_mismatch(self):
        self.release.update(product='INTEROP', version='other')
        self.save()
        output = self.validate(self.file, expected=1)
        self.assertIn('release.product non coerente', output)
        self.assertIn('release.version non coerente', output)

    def test_annotation_escaping_and_symlink(self):
        self.file.write_text('release: {"a%\\n::error::": 1, "a%\\n::error::": 2}')
        output = self.validate(self.file, expected=1)
        self.assertIn('a%25%0A::error::', output)
        self.assertNotIn('\n::error::', output)
        link = self.folder / 'link.yaml'
        link.symlink_to(self.file)
        self.assertIn('Link simbolico', self.validate(link, expected=1))
