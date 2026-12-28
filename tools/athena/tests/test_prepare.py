import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import yaml

spec = importlib.util.spec_from_file_location('athena_prepare', Path(__file__).parents[1] / 'prepare.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class PrepareTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.repo = Path(self.temp.name)
        self.git('init', '-q')
        self.git('config', 'user.email', 'test@example.com')
        self.git('config', 'user.name', 'Test')
        (self.repo / 'pst_QA-123.md').write_text('# PST originale\n')
        self.git('add', '.')
        self.git('commit', '-qm', 'snapshot')
        self.commit = self.git('rev-parse', 'HEAD').strip()
        self.git('update-ref', 'refs/remotes/origin/pst-output', self.commit)
        # A different working copy must never replace the branch snapshot.
        (self.repo / 'pst_QA-123.md').write_text('# PST locale diverso\n')
        self.manifest()

    def git(self, *args):
        return subprocess.check_output(['git', '-C', str(self.repo), *args], text=True)

    def manifest(self, product='SEND', issue='PN-456', name='1.yaml'):
        path = self.repo / 'releases' / 'send' / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(yaml.safe_dump({'release': {
            'version': '1', 'status': 'closed', 'product': product,
            'work-items': [{'qa_epic': 'QA-123', 'id': issue,
                            'repo': 'qe_suit', 'branch': 'feature/QA-123'}],
        }}))

    def test_without_branch_rejects_review_even_if_old_pst_exists(self):
        path = self.repo / 'releases/send/1.yaml'
        document = yaml.safe_load(path.read_text())
        item = document['release']['work-items'][0]
        del item['repo'], item['branch']
        item.update(sequence=1, strategies=['NRT TA STANDARD'], priority='Medium')
        path.write_text(yaml.safe_dump(document))
        result = subprocess.run([sys.executable, module.__file__, 'QA-123', '--check-scope',
                                 '--repo', str(self.repo)], capture_output=True, text=True, check=True)
        self.assertEqual(result.stdout.strip(), 'applicable=false')
        with self.assertRaisesRegex(ValueError, 'review non applicabile'):
            module.prepare(self.repo, 'QA-123')

    def test_qa_repositories_share_branch(self):
        path = self.repo / 'releases/send/1.yaml'
        path.write_text(path.read_text().replace('repo: qe_suit', 'repos: [pn-b2b-client, qe_suit]'))
        metadata, _ = module.prepare(self.repo, 'QA-123')
        self.assertEqual(metadata['qa_repos'], ['pn-b2b-client', 'qe_suit'])
        self.assertEqual(metadata['qa_branch'], 'feature/QA-123')

    def test_reads_pinned_snapshot_and_product_issue_even_for_closed_release(self):
        metadata, text = module.prepare(self.repo, 'QA-123')
        self.assertEqual(text, '# PST originale\n')
        self.assertEqual(metadata['product_work_item'], 'PN-456')
        self.assertEqual(metadata['pst_commit'], self.commit)
        self.assertEqual(metadata['product'], 'SEND')
        self.assertEqual(metadata['qa_repo'], 'qe_suit')
        self.assertEqual(metadata['qa_branch'], 'feature/QA-123')

    def test_duplicate_epic_is_ambiguous(self):
        self.manifest(name='2.yaml')
        with self.assertRaisesRegex(ValueError, 'ambigua'):
            module.prepare(self.repo, 'QA-123')

    def test_missing_epic(self):
        with self.assertRaisesRegex(ValueError, 'non trovata'):
            module.prepare(self.repo, 'QA-999')

    def test_missing_pst(self):
        self.git('rm', '-f', 'pst_QA-123.md')
        self.git('commit', '--allow-empty', '-qm', 'remove PST')
        self.git('update-ref', 'refs/remotes/origin/pst-output', 'HEAD')
        with self.assertRaisesRegex(ValueError, 'non leggibile'):
            module.prepare(self.repo, 'QA-123')

    def test_missing_remote_ref(self):
        self.git('update-ref', '-d', 'refs/remotes/origin/pst-output')
        with self.assertRaisesRegex(ValueError, 'riferimenti Git'):
            module.prepare(self.repo, 'QA-123')

    def test_invalid_product_or_issue(self):
        for product, issue in [('OTHER', 'PN-456'), ('INTEROP', 'PN-456'), ('SEND', None)]:
            with self.subTest(product=product, issue=issue):
                self.manifest(product=product, issue=issue)
                with self.assertRaises(ValueError):
                    module.prepare(self.repo, 'QA-123')

    def test_legacy_manifest_product_comes_from_directory(self):
        self.manifest(product=None)
        metadata, _ = module.prepare(self.repo, 'QA-123')
        self.assertEqual(metadata['product'], 'SEND')

    def test_padded_keys_are_preserved(self):
        self.manifest(issue='PIN-001')
        metadata, _ = module.prepare(self.repo, 'QA-123')
        self.assertEqual(metadata['product_work_item'], 'PIN-001')
        path = self.repo / 'releases/send/1.yaml'
        path.write_text(path.read_text().replace('QA-123', 'QA-0002'))
        self.assertEqual(module.resolve_item(self.repo, 'QA-0002')[2]['qa_epic'], 'QA-0002')

    def test_invalid_epic(self):
        with self.assertRaisesRegex(ValueError, 'non valida'):
            module.prepare(self.repo, '../QA-123')


if __name__ == '__main__':
    unittest.main()
