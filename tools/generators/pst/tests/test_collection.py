import contextlib
import io
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from collections import Counter
from unittest.mock import patch

from pst_generator.collection import (ScenarioCollector, CollectionError,
                                      active_source_specs, collect_from_sources)
from pst_generator.cli import generate_active, generate_pst
from pst_generator.core import parse_test_cases
from pst_generator.markdown import render_document
from pst_generator.state import version_history


class CollectionTest(unittest.TestCase):
    def test_duplicate_release_status_rejected_by_all_pst_readers(self):
        from pst_generator.cli import release_metadata_for_qa_epic, work_item_ids_for_qa_epic
        path = self.repo / 'releases/send/broken.yml'
        path.parent.mkdir(parents=True)
        path.write_text('release:\n  status: draft\n  status: in-progress\n')
        for reader, args in [(active_source_specs, ()), (release_metadata_for_qa_epic, ('QA-1',)),
                             (work_item_ids_for_qa_epic, ('QA-1',))]:
            with self.subTest(reader=reader.__name__), self.assertRaisesRegex(
                    CollectionError, r'broken.yml: Chiave YAML duplicata: status'):
                reader(self.repo, *args)

    def test_manifest_cache_is_phase_local_and_separate_from_config(self):
        from pst_generator.collection import read_release_manifest
        from pst_generator.run_cache import phase, read_yaml
        path = self.repo / 'sample.yaml'
        path.write_text('release: {version: old}')
        with phase('first'):
            self.assertEqual(read_release_manifest(path)['version'], 'old')
            path.write_text('release: {version: new, version: latest}')
            self.assertEqual(read_release_manifest(path)['version'], 'old')
        with phase('second'):
            self.assertEqual(read_yaml(path)['release']['version'], 'latest')
            with self.assertRaisesRegex(CollectionError, 'Chiave YAML duplicata: version'):
                read_release_manifest(path)

    def test_branchless_epic_does_not_inherit_release_sources(self):
        release = self.repo / 'releases/product/test.yaml'
        release.parent.mkdir(parents=True)
        release.write_text('release:\n  status: in-progress\n  work-items:\n'
                           '    - id: PN-1\n      sequence: 1\n      qa_epic: QA-123\n'
                           '      strategies: [NRT TA STANDARD]\n      priority: Medium\n'
                           '    - qa_epic: QA-456\n      branch: base\n'
                           '    - qa_epic: QA-789\n      repos: [pn-b2b-client, qe_suit]\n      branch: both\n')
        sources = active_source_specs(self.repo)
        self.assertEqual(set(sources), {'QA-456', 'QA-789'})
        self.assertEqual(sources['QA-456'], [('', 'base'), ('', 'both'), ('qe_suit', 'both')])
        self.assertNotIn('QA-123', active_source_specs(self.repo, primary_only=True))
        result = subprocess.run([sys.executable, '-m', 'pst_generator.cli', 'generate',
                                 '--repo', str(self.repo), '--qa-epic', 'QA-123', '--branch', 'base'],
                                cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('PST non previsto', result.stdout)
        self.assertFalse((self.repo / 'pst/pst_QA-123.md').exists())

    def test_changed_scenarios_only_and_inherited_traceability(self):
        from pst_generator.traceability import changed_findings
        path = self.repo / 'legacy.feature'
        old = '  Scenario: [OLD] Legacy\n    Then done\n'
        path.write_text('Feature: F\n' + old + '  Scenario: [EDIT] Existing\n    Then old\n')
        self.commit('legacy')
        base = self.git('rev-parse', 'HEAD')
        path.write_text('Feature: F\n Rule: New heading\n' + old + """
  Scenario: [EDIT] Existing
    Then changed
  @ignore
  Scenario: No identifier
    Then ignored
  @manual @work-item:/QA-123
  Scenario: [BAD] Wrong tag
    Then ok
  @work-item:QA-456
  Rule: Tagged
    Scenario Outline: [GOOD] Inherits
      Then <result>
      Examples:
        | result |
        | ok |
""")
        (self.repo / 'tagged.feature').write_text('@work-item:QA-456\nFeature: G\n' + old)
        self.commit('change')
        rows = list(changed_findings(self.collector(), base, self.git('rev-parse', 'HEAD')))
        self.assertEqual([(r['scenario'], r['reason'], r['manual']) for r in rows], [
            ('[EDIT] Existing', 'missing', False), ('No identifier', 'missing', False),
            ('[BAD] Wrong tag', 'malformed', True)])

    def test_shared_branch_limits_parse_failure_and_keeps_other_findings(self):
        from pst_generator.traceability import check_branches
        config = self.repo / 'config.yaml'
        config.write_text('{}')
        self.git('update-ref', 'refs/remotes/origin/develop', 'HEAD')
        (self.repo / 'bad.feature').write_text(
            'Feature: Broken\n  @work-item:QA-456\n  Given invalid\n')
        (self.repo / 'other.feature').write_text(
            'Feature: Other\n  Scenario: [NEW] Missing tag\n    Then done\n')
        self.commit('shared change')
        spec = ('', 'shared')
        resolved = {spec: ('shared', self.git('rev-parse', 'HEAD'), True)}
        issues = {}
        with patch('pst_generator.traceability.active_source_specs',
                   return_value={'QA-123': [spec], 'QA-456': [spec]}):
            trace = check_branches(self.repo, config, resolved, {}, issues)
        self.assertEqual(set(issues), {'QA-456'})
        self.assertIn('bad.feature', issues['QA-456'])
        self.assertEqual(trace['QA-123'][0]['scenario'], '[NEW] Missing tag')

    def test_zero_epic_is_a_valid_traceability_tag(self):
        from pst_generator.traceability import changed_findings
        base = self.git('rev-parse', 'HEAD')
        self.write_scenario('zero.feature', 'ZERO', 'done', epic='QA-0')
        self.commit('zero')
        self.assertEqual(list(changed_findings(self.collector(), base, self.git('rev-parse', 'HEAD'))), [])

    def test_phase_cache_is_discarded_after_exit(self):
        from pst_generator.run_cache import phase, read_yaml
        from pst_generator.collection import collector_for
        config = self.repo / 'settings.yaml'
        config.write_text('version: 1')
        with phase('one'):
            first = collector_for(self.repo, '')
            self.assertIs(first, collector_for(self.repo, ''))
            self.assertEqual(read_yaml(config)['version'], 1)
        config.write_text('version: 2')
        with phase('two'):
            self.assertIsNot(first, collector_for(self.repo, ''))
            self.assertEqual(read_yaml(config)['version'], 2)

    def test_legacy_empty_repo_defaults_to_primary_repository(self):
        release = self.repo / 'releases/product/1.yaml'
        release.parent.mkdir(parents=True)
        for field in ('', 'repo:', 'repo: null', 'repo: ""'):
            with self.subTest(field=field):
                release.write_text('release:\n  status: in-progress\n  work-items:\n'
                                   f'    - qa_epic: QA-123\n      {field}\n')
                self.assertEqual(active_source_specs(self.repo), {'QA-123': [('', 'feature/QA-123')]})

    def test_two_primary_repositories_one_epic(self):
        external = self.repo / 'source-repos/qe_suit'
        external.parent.mkdir()
        self.git('clone', '-q', str(self.repo), str(external))
        self.write_scenario('case.feature', 'CASE_2', 'local')
        self.git('add', 'case.feature')
        self.git('commit', '-qm', 'local')
        release = self.repo / 'releases/product/1.yaml'
        release.parent.mkdir(parents=True)
        release.write_text('release:\n  status: in-progress\n  work-items:\n'
                           '    - qa_epic: QA-123\n      repos: [pn-b2b-client, qe_suit]\n      branch: base\n')
        specs = active_source_specs(self.repo, primary_only=True)['QA-123']
        self.assertEqual(specs, [('', 'base'), ('qe_suit', 'base')])
        cases = collect_from_sources(self.repo, 'QA-123', specs, r'\[([^\]]+)\]')
        self.assertEqual({case.test_id for case in cases}, {'CASE_1', 'CASE_2'})

    def test_release_header_and_metadata_changes_invalidate_state(self):
        release = self.repo / 'releases/interop/1.yaml'
        release.parent.mkdir(parents=True)
        release.write_text('release:\n  version: 1.0\n  product: INTEROP\n'
                           '  status: in-progress\n  fix_version: release-1\n  work-items:\n'
                           '    - qa_epic: QA-123\n      branch: base\n')
        config = self.repo / 'config.yaml'
        config.write_text('{}')
        output = self.repo / 'pst'
        self.assertEqual(generate_active(self.repo, config, output, use_state=True), 0)
        pst = output / 'pst_QA-123.md'
        self.assertIn('| Release | INTEROP 1.0 | Stato: in-progress; Fix Version: release-1 |', pst.read_text())
        other = release.with_name('2.yaml')
        other.write_text(release.read_text().replace('version: 1.0', 'version: 2.0'))
        self.assertEqual(generate_active(self.repo, config, output, use_state=True), 0)
        self.assertIn('| Release | INTEROP 2.0 |', pst.read_text())
        self.assertEqual(len(version_history(output, 'QA-123')), 2)
        release.write_text(release.read_text().replace('release-1', 'release-updated'))
        self.assertEqual(generate_active(self.repo, config, output, use_state=True), 0)
        self.assertIn('Fix Version: release-updated', pst.read_text())
        self.assertEqual(len(version_history(output, 'QA-123')), 3)

    def test_epic_without_scenarios_does_not_block_the_batch(self):
        config = self.repo / 'config.yaml'
        config.write_text('{}')
        output = self.repo / 'pst'
        sources = {'QA-456': [('', 'base')], 'QA-123': [('', 'base')]}
        commit = subprocess.check_output(['git', '-C', str(self.repo), 'rev-parse', 'base'],
                                         text=True).strip()

        with contextlib.redirect_stdout(io.StringIO()) as log:
            self.assertEqual(generate_active(self.repo, config, output, selected_sources=sources,
                                             commits={('', 'base'): commit}), 0)

        self.assertIn('QA-456: PST non ancora disponibile', log.getvalue())
        self.assertFalse((output / 'pst_QA-456.md').exists())
        self.assertTrue((output / 'pst_QA-123.md').exists())

    def test_missing_other_branch_warns_and_recovery_updates_pst(self):
        release = self.repo / 'releases/product/1.yaml'
        release.parent.mkdir(parents=True)
        release.write_text('release:\n  status: in-progress\n  work-items:\n'
                           '    - qa_epic: QA-123\n      branch: base\n'
                           '    - qa_epic: QA-456\n      branch: absent\n')
        config = self.repo / 'config.yaml'
        config.write_text('{}')
        output = self.repo / 'pst'
        with contextlib.redirect_stdout(io.StringIO()) as log:
            self.assertEqual(generate_active(self.repo, config, output, use_state=True), 0)
        pst = output / 'pst_QA-123.md'
        self.assertIn('CASE_1', pst.read_text())
        self.assertIn('Warning: fonti mancanti', pst.read_text())
        self.assertIn('`pn-b2b-client` / `absent`', pst.read_text())
        self.assertIn('warning: branch mancanti', log.getvalue())
        with contextlib.redirect_stdout(io.StringIO()) as log:
            self.assertEqual(generate_active(self.repo, config, output, use_state=True), 0)
        self.assertIn('invariato; warning:', log.getvalue())
        self.git('branch', 'absent', 'base')
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(generate_active(self.repo, config, output, use_state=True), 1)
        self.assertNotIn('Warning: fonti mancanti', pst.read_text())
        self.assertEqual(len(version_history(output, 'QA-123')), 2)

    def test_default_branch_uses_manifest_repository(self):
        release = self.repo / 'releases/product/1.yaml'
        release.parent.mkdir(parents=True)
        release.write_text('release:\n  status: in-progress\n  work-items:\n'
                           '    - qa_epic: QA-123\n      repo: qe_suit\n      branch:\n')
        self.assertEqual(active_source_specs(self.repo)['QA-123'],
                         [('qe_suit', 'feature/QA-123')])

    def test_generate_without_state_reuse_persists_each_version(self):
        release = self.repo / 'releases/product/1.yaml'
        release.parent.mkdir(parents=True)
        release.write_text('release:\n  status: in-progress\n  work-items:\n'
                           '    - id: PN-1\n      qa_epic: QA-123\n      branch: base\n')
        config = self.repo / 'config.yaml'
        config.write_text('{}')
        output = self.repo / 'pst'
        self.assertEqual(generate_active(self.repo, config, output_dir=output), 0)
        self.assertEqual(generate_active(self.repo, config, output_dir=output), 0)
        document = (output / 'pst_QA-123.md').read_text()
        self.assertIn('| 1 |', document)
        self.assertIn('| 2 |', document)
        self.assertIn('Aggiornamento del PST', document)
        self.assertEqual(len(version_history(output, 'QA-123')), 2)

    def test_single_epic_command_preserves_jira_links_and_history(self):
        release = self.repo / 'releases/product/1.yaml'
        release.parent.mkdir(parents=True)
        release.write_text('release:\n  status: in-progress\n  work-items:\n'
                           '    - id: PN-1\n      qa_epic: QA-123\n      branch: base\n')
        config = self.repo / 'config.yaml'
        config.write_text('{}')
        output = self.repo / 'pst'
        jira_env = {'JIRA_BASE_URL': 'https://example.atlassian.net',
                    'JIRA_CLOUD_ID': '', 'JIRA_API_TOKEN': ''}
        with patch.dict(os.environ, jira_env):
            self.assertEqual(generate_active(self.repo, config, output_dir=output,
                                             use_state=True), 0)
        result = subprocess.run([
            sys.executable, '-m', 'pst_generator.cli', 'generate',
            '--repo', str(self.repo), '--qa-epic', 'QA-123', '--config', str(config),
            '--output-dir', str(output),
        ], cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True,
           env={**os.environ, **jira_env})
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        document = (output / 'pst_QA-123.md').read_text()
        self.assertIn('[QA-123](https://example.atlassian.net/browse/QA-123)', document)
        self.assertIn('Storico versioni', document)
        self.assertEqual(len(version_history(output, 'QA-123')), 2)
        missing = subprocess.run([
            sys.executable, '-m', 'pst_generator.cli', 'generate',
            '--repo', str(self.repo), '--qa-epic', 'QA-123', '--branch', 'removed',
            '--config', str(config), '--output-dir', str(output),
        ], cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True,
           env={**os.environ, **jira_env})
        self.assertEqual(missing.returncode, 1)
        self.assertEqual(len(version_history(output, 'QA-123')), 2)

    def test_missing_branch_preserves_pst_and_reports_skip(self):
        release = self.repo / 'releases/product/1.yaml'
        release.parent.mkdir(parents=True)
        release.write_text('release:\n  status: in-progress\n  work-items:\n'
                           '    - id: PN-1\n      qa_epic: QA-123\n      branch: removed\n')
        config = self.repo / 'config.yaml'
        config.write_text('{}')
        output = self.repo / 'pst'
        output.mkdir()
        existing = output / 'pst_QA-123.md'
        existing.write_text('previously approved')
        with contextlib.redirect_stdout(io.StringIO()) as log:
            self.assertEqual(generate_active(self.repo, config, output_dir=output,
                                             use_state=True), 0)
        self.assertEqual(existing.read_text(), 'previously approved')
        self.assertIn('PST esistente conservato, branch mancante', log.getvalue())

    def test_persistent_state_skips_unchanged_sources_and_repairs_output(self):
        release = self.repo / 'releases/product/1.yaml'
        release.parent.mkdir(parents=True)
        release.write_text('release:\n  status: in-progress\n  work-items:\n'
                           '    - id: PN-1\n      qa_epic: QA-123\n      branch: base\n')
        config = self.repo / 'config.yaml'
        config.write_text('{}')
        output = self.repo / 'pst'
        self.assertEqual(generate_active(self.repo, config, output, use_state=True), 0)
        self.assertTrue((output / '.state/QA-123.json').exists())
        with patch('pst_generator.cli.collect_from_sources', side_effect=AssertionError('recollected')):
            self.assertEqual(generate_active(self.repo, config, output, use_state=True), 0)
        (self.repo / 'unrelated.txt').write_text('unrelated change')
        self.commit('unrelated change')
        self.assertEqual(generate_active(self.repo, config, output, use_state=True), 0)
        (output / 'pst_QA-123.md').write_text('damaged')
        self.assertEqual(generate_active(self.repo, config, output, use_state=True), 0)
        self.assertNotEqual((output / 'pst_QA-123.md').read_text(), 'damaged')
        self.assertIn('CASE_1', (output / 'pst_QA-123.md').read_text())
        self.write_scenario('case.feature', 'CASE_1', 'changed')
        self.commit('changed scenario')
        self.assertEqual(generate_active(self.repo, config, output, use_state=True), 0)
        self.assertIn('changed', (output / 'pst_QA-123.md').read_text())

    def test_changed_branch_revision_with_same_scenarios_preserves_pst(self):
        release = self.repo / 'releases/product/1.yaml'
        release.parent.mkdir(parents=True)
        release.write_text('release:\n  status: in-progress\n  work-items:\n'
                           '    - id: PN-1\n      qa_epic: QA-123\n      branch: base\n')
        config = self.repo / 'config.yaml'
        config.write_text('{}')
        output = self.repo / 'pst'
        self.assertEqual(generate_active(self.repo, config, output_dir=output, use_state=True), 0)
        pst = output / 'pst_QA-123.md'
        original = pst.read_bytes()
        self.assertIn('Storico versioni', original.decode())
        self.assertIn('| 1 |', original.decode())
        (self.repo / 'unrelated.txt').write_text('new implementation')
        self.commit('implementation only')
        with contextlib.redirect_stdout(io.StringIO()) as log:
            self.assertEqual(generate_active(self.repo, config, output_dir=output,
                                             use_state=True), 0)
        self.assertEqual(pst.read_bytes(), original)
        self.assertEqual(pst.read_text().count('Prima generazione'), 1)
        self.assertIn('invariato (scenari invariati)', log.getvalue())
        with patch('pst_generator.cli.collect_from_sources', side_effect=AssertionError('recollected')):
            self.assertEqual(generate_active(self.repo, config, output_dir=output,
                                             use_state=True), 0)
        config.write_text('output:\n  layout: cards\n')
        with contextlib.redirect_stdout(io.StringIO()) as log:
            self.assertEqual(generate_active(self.repo, config, output_dir=output,
                                             use_state=True), 0)
        self.assertIn('generato (1 scenari)', log.getvalue())
        self.assertIn('| 2 |', pst.read_text())
        self.assertIn('Aggiornamento del PST', pst.read_text())

    def test_no_tagged_scenarios_do_not_create_empty_pst(self):
        config = self.repo / 'config.yaml'
        config.write_text('{}', encoding='utf-8')
        with self.assertRaisesRegex(CollectionError, '@work-item:QA-999'):
            generate_pst(self.repo, 'QA-999', ['base'], config)
        self.assertFalse((self.repo / 'pst' / 'pst_QA-999.md').exists())

    def test_invalid_epic_cannot_escape_output_directory(self):
        config = self.repo / 'config.yaml'
        config.write_text('{}', encoding='utf-8')
        cases = self.collector().collect('QA-123', ['base'])
        output = self.repo / 'pst'
        with self.assertRaisesRegex(CollectionError, 'Invalid QA Epic'):
            generate_pst(self.repo, 'QA-123/../../escaped', [], config,
                         output_dir=output, cases=cases)
        self.assertFalse(output.exists())
        self.assertFalse((self.repo / 'escaped.md').exists())

    def test_invalid_epic_in_release_is_rejected(self):
        release = self.repo / 'releases/product/1.yaml'
        release.parent.mkdir(parents=True, exist_ok=True)
        release.write_text('release:\n  status: in-progress\n  work-items:\n'
                           '    - qa_epic: QA-123/../../escaped\n'
                           '      branch: base\n', encoding='utf-8')
        with self.assertRaisesRegex(CollectionError, 'Invalid QA Epic'):
            active_source_specs(self.repo)

    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.repo = Path(self.temp.name)
        self.git('init', '-b', 'base')
        self.git('config', 'user.email', 'test@example.invalid')
        self.git('config', 'user.name', 'PST test')
        self.write_scenario('case.feature', 'CASE_1', 'base')
        self.commit('initial')
        self.git('branch', 'develop')

    def git(self, *args):
        return subprocess.run(['git', '-C', str(self.repo), *args], check=True,
                              capture_output=True, text=True).stdout.strip()

    def commit(self, message):
        self.git('add', '.')
        self.git('commit', '-m', message)

    def write_scenario(self, path, test_id, result, epic='QA-123'):
        (self.repo / path).write_text(
            f'Feature: Test\n  @work-item:{epic}\n  Scenario: [{test_id}] Example\n'
            f'    Given ready\n    Then {result}\n', encoding='utf-8')

    def collector(self):
        return ScenarioCollector(self.repo, r'\[([^\]]+)\]')

    def release(self):
        path = self.repo / 'releases' / 'product' / '1.yaml'
        path.parent.mkdir(parents=True)
        path.write_text('release:\n  status: in-progress\n  work-items:\n'
                        '    - qa_epic: QA-123\n      branch: feature/anna\n'
                        '    - qa_epic: QA-456\n      branch: feature/luca\n', encoding='utf-8')

    def test_recap_matches_generated_state_then_detects_secondary_change(self):
        import json
        with patch.object(sys, 'path', [str(Path(__file__).resolve().parents[3] / 'release_recap'), *sys.path]):
            from recap import Recap

        self.release()
        self.git('branch', 'feature/anna')
        self.git('checkout', '-b', 'feature/luca')
        self.write_scenario('second.feature', 'CASE_2', 'new')
        self.commit('secondary contribution')
        config = self.repo / 'tools/generators/pst/config.yaml'
        config.parent.mkdir(parents=True)
        config.write_text('{}')
        output = self.repo / 'pst'
        specs = active_source_specs(self.repo)['QA-123']

        def generate(sources, commits=None):
            with patch('pst_generator.cli.issue_metadata', return_value=('', {}, None)):
                self.assertEqual(generate_active(self.repo, config, output, use_state=True,
                                                 selected_sources={'QA-123': sources}, commits=commits), 0)
            return json.loads((output / '.state/QA-123.json').read_text())

        offline = Recap(self.repo, check_inputs=True)
        state = generate(specs)
        self.assertIn('input allineati', offline.input_status('QA-123', state))
        self.write_scenario('second.feature', 'CASE_2', 'updated')
        self.commit('change secondary contribution')
        self.assertIn('input cambiati', offline.input_status('QA-123', state))

        # Closed primary PR, open secondary PR. The deleted local primary
        # must not be reported as missing when the workflow used develop.
        self.git('branch', '-d', 'feature/anna')
        commits = {('', branch): self.git('rev-parse', branch) for branch in ('develop', 'feature/luca')}
        for (_, branch), sha in commits.items():
            self.git('update-ref', 'refs/remotes/origin/' + branch, sha)
        state = generate(sorted(commits), commits)
        online = Recap(self.repo, github=True, check_inputs=True)
        head = {'headRefOid': commits['', 'feature/luca']}
        online.pr_indexes['pn-b2b-client'] = ({'feature/luca': [head]}, False, None)
        self.assertIn('input allineati', online.input_status('QA-123', state))
        head['headRefOid'] = '0' * 40
        self.assertIn('NON DISPONIBILE', online.input_status('QA-123', state))
        online.pr_indexes['pn-b2b-client'] = ({}, True, None)
        self.assertIn('elenco PR limitato', online.input_status('QA-123', state))

    def test_cross_branch_correction_and_new_contribution_in_same_file(self):
        path = self.repo / 'case.feature'
        self.git('checkout', 'develop')
        original = path.read_text().replace('[CASE_1] ', '')
        path.write_text(original)
        self.commit('legacy missing ID')
        self.git('checkout', '-b', 'feature/anna')
        self.write_scenario('case.feature', 'CASE_1', 'base')
        self.commit('restore ID')
        self.git('checkout', '-b', 'feature/luca', 'develop')
        extra = '  @work-item:QA-123\n  Scenario: [CASE_2] New\n    Then ok\n'
        path.write_text(original + extra)
        self.commit('add a contribution while retaining the legacy scenario')
        self.release()
        specs = active_source_specs(self.repo)['QA-123']

        def collect():
            return collect_from_sources(self.repo, 'QA-123', specs, r'\[([^\]]+)\]')

        cases = collect()
        self.assertEqual([(case.test_id, case.sources[0]['branch']) for case in cases],
                         [('CASE_1', 'feature/anna'), ('CASE_2', 'feature/luca')])
        self.assertEqual(cases[0].last_change_authors, ['PST test'])
        path.write_text(original + extra.replace('[CASE_2] ', ''))
        self.commit('remove ID from new contribution')
        with self.assertRaisesRegex(CollectionError, 'test ID: New'):
            collect()
        path.write_text(original.replace('Then base', 'Then changed'))
        self.commit('change legacy scenario without fixing ID')
        with self.assertRaisesRegex(CollectionError, 'test ID: Example'):
            collect()

    def test_secondary_update_then_merge_and_branch_deletion(self):
        self.release()
        self.git('branch', 'feature/anna')
        self.git('checkout', '-b', 'feature/luca')
        self.write_scenario('case.feature', 'CASE_1', 'updated')
        self.commit('contribute from secondary PR')
        specs = active_source_specs(self.repo)['QA-123']
        cases = collect_from_sources(self.repo, 'QA-123', specs, r'\[([^\]]+)\]')
        self.assertEqual(cases[0].steps[-1].text, 'updated')
        self.assertEqual(cases[0].sources[0]['branch'], 'feature/luca')
        self.git('checkout', 'develop')
        self.git('merge', '--ff-only', 'feature/luca')
        self.git('branch', '-d', 'feature/luca', 'feature/anna')
        commits = {('', 'develop'): self.git('rev-parse', 'develop')}
        cases = collect_from_sources(self.repo, 'QA-123', list(commits), r'\[([^\]]+)\]', commits=commits)
        self.assertEqual(cases[0].steps[-1].text, 'updated')
        self.assertEqual(cases[0].sources[0]['branch'], 'develop')

    def test_secondary_inherited_copy_has_no_provenance_and_new_conflicts_still_fail(self):
        self.release()
        self.git('branch', 'feature/anna')
        self.git('checkout', '-b', 'feature/luca')
        self.write_scenario('other.feature', 'OTHER', 'another epic', 'QA-456')
        self.commit('unrelated change')
        specs = active_source_specs(self.repo)['QA-123']
        cases = collect_from_sources(self.repo, 'QA-123', specs, r'\[([^\]]+)\]')
        self.assertEqual([s['branch'] for s in cases[0].sources], ['feature/anna'])
        for branch in ['feature/luca', 'feature/anna']:
            self.git('checkout', branch)
            self.write_scenario('case.feature', 'CASE_1', branch)
            self.commit('change same scenario')
        with self.assertRaisesRegex(CollectionError, 'divergent scenario versions'):
            collect_from_sources(self.repo, 'QA-123', specs, r'\[([^\]]+)\]')

    def test_cross_epic_branch_pool_and_identical_deduplication(self):
        self.git('checkout', '-b', 'feature/anna')
        self.git('checkout', '-b', 'feature/luca')
        self.write_scenario('second.feature', 'CASE_2', 'second')
        self.commit('second scenario for QA-123 on QA-456 branch')
        self.release()
        sources = active_source_specs(self.repo)
        self.assertEqual(sources['QA-123'], [('', 'feature/anna'), ('', 'feature/luca')])
        cases = self.collector().collect('QA-123', [branch for _, branch in sources['QA-123']])
        self.assertEqual([case.test_id for case in cases], ['CASE_1', 'CASE_2'])
        self.assertEqual(len(cases[0].sources), 2)

    def test_descendant_scenario_wins_even_with_unrelated_newer_branch_commit(self):
        self.git('checkout', '-b', 'feature/anna')
        self.write_scenario('case.feature', 'CASE_1', 'updated')
        self.commit('update scenario')
        self.git('checkout', '-b', 'feature/luca', 'base')
        (self.repo / 'unrelated.txt').write_text('newer branch activity')
        self.commit('unrelated')
        cases = self.collector().collect('QA-123', ['feature/anna', 'feature/luca'])
        self.assertEqual(cases[0].steps[-1].text, 'updated')
        self.assertEqual(cases[0].sources[0]['branch'], 'feature/anna')

    def divergent(self):
        self.git('checkout', '-b', 'feature/anna')
        self.write_scenario('case.feature', 'CASE_1', 'anna')
        self.commit('anna independent edit')
        self.git('checkout', '-b', 'feature/luca', 'base')
        self.write_scenario('case.feature', 'CASE_1', 'luca')
        self.write_scenario('second.feature', 'CASE_2', 'ok', 'QA-456')
        self.commit('luca independent edit')

    def test_independent_edits_conflict_despite_commit_dates(self):
        self.divergent()
        with self.assertRaises(CollectionError) as raised:
            self.collector().collect('QA-123', ['feature/anna', 'feature/luca'])
        for text in ['QA-123', 'CASE_1', 'feature/anna', 'feature/luca', 'case.feature']:
            self.assertIn(text, str(raised.exception))

    def test_merge_carrying_older_copy_does_not_hide_conflict(self):
        self.divergent()
        self.git('merge', '-s', 'ours', '--no-edit', 'feature/anna')
        with self.assertRaises(CollectionError):
            self.collector().collect('QA-123', ['feature/anna', 'feature/luca'])

    def test_resolved_merge_version_wins(self):
        self.divergent()
        self.git('merge', '-s', 'ours', '--no-edit', 'feature/anna')
        self.write_scenario('case.feature', 'CASE_1', 'combined')
        self.commit('resolve combined behavior')
        cases = self.collector().collect('QA-123', ['feature/anna', 'feature/luca'])
        self.assertEqual(cases[0].steps[-1].text, 'combined')

    def test_batch_preserves_conflicted_pst_and_generates_other_epic_with_summary(self):
        self.divergent()
        self.release()
        output = self.repo / 'pst'
        output.mkdir()
        previous = output / 'pst_QA-123.md'
        previous.write_text('previous valid document')
        previous.with_suffix('.html').write_text('legacy HTML')
        config = self.repo / 'config.yaml'
        config.write_text('{}')
        summary = self.repo / 'summary.md'
        with patch.dict('os.environ', {'GITHUB_STEP_SUMMARY': str(summary)}):
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                status = generate_active(self.repo, config)
        self.assertEqual(status, 1)
        self.assertEqual(previous.read_text(), 'previous valid document')
        self.assertFalse(previous.with_suffix('.html').exists())
        self.assertIn('CASE_2', (output / 'pst_QA-456.md').read_text())
        self.assertIn('<summary>Fonti (1)</summary>', (output / 'pst_QA-456.md').read_text())
        self.assertIn(self.git('rev-parse', 'feature/luca'), (output / 'pst_QA-456.md').read_text())
        self.assertIn('QA-123: ERRORE', summary.read_text())
        self.assertIn('QA-456: generato', summary.read_text())

    def test_partial_run_keeps_old_pst_and_reports_only_conflicting_epic(self):
        self.divergent()
        self.release()
        config = self.repo / 'config.yaml'
        config.write_text('{}')
        previous = self.repo / 'pst/pst_QA-123.md'
        previous.parent.mkdir()
        previous.write_text('previous')
        issues = {}
        self.assertEqual(generate_active(self.repo, config, issues=issues), 0)
        self.assertEqual(list(issues), ['QA-123'])
        self.assertIn('divergent scenario versions', issues['QA-123'])
        self.assertEqual(previous.read_text(), 'previous')
        self.assertIn('CASE_2', (previous.parent / 'pst_QA-456.md').read_text())

    def test_mixed_rule_tags_backgrounds_and_sibling_fingerprints(self):
        source = """Feature: F
  Scenario: [A] Plain
    Then ok
  @work-item:QA-123
  Rule: R
    Background:
      Given setup
    Scenario: [B] Nested
      Then ok
    Scenario Outline: [C] Other
      Then <result>
      Examples:
        | result |
        | ok |
"""
        cases = parse_test_cases(source, r'\[([^\]]+)\]')
        self.assertEqual([case.test_id for case in cases], ['A', 'B', 'C'])
        self.assertEqual(cases[1].tags, ['@work-item:QA-123'])
        self.assertEqual(len(cases[1].semantic_content['backgrounds']), 1)
        self.assertEqual(cases[1].steps[0].text, 'setup')
        markdown = render_document([cases[1], cases[0], cases[2]])
        self.assertEqual(markdown.count('### Regola di business 01'), 1)
        self.assertEqual(markdown.count('> **R**'), 1)
        self.assertLess(markdown.index('### A\n'), markdown.index('### Regola di business 01'))
        self.assertIn('#### B\n', markdown)
        self.assertIn('#### C\n', markdown)
        changed = parse_test_cases(source.replace('Other', 'Changed'), r'\[([^\]]+)\]')
        self.assertEqual(cases[1].semantic_content, changed[1].semantic_content)
        only_rules = source.replace('  Scenario: [A] Plain\n    Then ok\n', '')
        self.assertEqual(len(parse_test_cases(only_rules, r'\[([^\]]+)\]')), 2)

    def test_multiple_branches_for_same_epic_and_release_isolation(self):
        self.release()
        path = self.repo / 'releases/product/1.yaml'
        path.write_text(path.read_text().replace('QA-456', 'QA-123'))
        other = path.with_name('2.yaml')
        other.write_text('release:\n  status: in-progress\n  work-items:\n    - qa_epic: QA-789\n')
        inactive = path.with_name('3.yaml')
        inactive.write_text('release:\n  status: done\n  work-items:\n    - qa_epic: QA-999\n')
        self.assertEqual(active_source_specs(self.repo), {
            'QA-123': [('', 'feature/anna'), ('', 'feature/luca')],
            'QA-789': [('', 'feature/QA-789')]})

    def test_ci_command_exports_only_current_successes(self):
        self.divergent()
        self.release()
        old = self.repo / 'pst'
        old.mkdir()
        (old / 'pst_QA-123.md').write_text('old document')
        config = self.repo / 'config.yaml'
        config.write_text('{}')
        artifacts = self.repo / 'artifacts' / 'generated'
        summary = self.repo / 'summary.md'
        result = subprocess.run([
            sys.executable, '-m', 'pst_generator.cli', 'generate-all',
            '--repo', str(self.repo), '--config', str(config),
            '--output-dir', str(artifacts),
        ], cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True,
           env={**os.environ, 'GITHUB_STEP_SUMMARY': str(summary)})
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertEqual(sorted(path.name for path in artifacts.iterdir()),
                         ['.state', 'pst_QA-456.md'])
        self.assertEqual([path.name for path in (artifacts / '.state').iterdir()],
                         ['QA-456.json'])
        self.assertEqual((old / 'pst_QA-123.md').read_text(), 'old document')
        self.assertIn('QA-123: ERRORE', summary.read_text())
        self.assertIn('QA-456: generato', summary.read_text())

    def test_remote_branch_and_missing_branch(self):
        self.git('update-ref', 'refs/remotes/origin/feature/remote', 'HEAD')
        self.assertEqual(len(self.collector().collect('QA-123', ['feature/remote'])), 1)
        with self.assertRaisesRegex(CollectionError, 'not found'):
            self.collector().collect('QA-123', ['feature/missing'])

    def test_named_repository_source_with_untagged_scenario_without_id(self):
        external = self.repo / 'source-repos' / 'qe_suit'
        external.parent.mkdir()
        subprocess.run(['git', 'clone', '-q', str(self.repo), str(external)], check=True)
        subprocess.run(['git', '-C', str(external), 'checkout', '-q', '-b', 'feature/external'], check=True)
        (external / 'case.feature').write_text(
            'Feature: Test\n  Scenario: temporary helper\n    Given ready\n'
            '  @work-item:QA-123\n  Scenario: [CASE_1] Example\n'
            '    Given ready\n    Then external\n', encoding='utf-8')
        subprocess.run(['git', '-C', str(external), 'add', '.'], check=True)
        subprocess.run(['git', '-C', str(external), '-c', 'user.email=test@example.invalid',
                        '-c', 'user.name=PST test', 'commit', '-qm', 'external'], check=True)
        release = self.repo / 'releases/product/1.yaml'
        release.parent.mkdir(parents=True, exist_ok=True)
        release.write_text('release:\n  status: in-progress\n  work-items:\n'
                           '    - qa_epic: QA-123\n      repo: qe_suit\n'
                           '      branch: feature/external\n', encoding='utf-8')
        specs = active_source_specs(self.repo)['QA-123']
        self.assertEqual(specs, [('qe_suit', 'feature/external')])
        cases = collect_from_sources(self.repo, 'QA-123', specs, r'\[([^\]]+)\]')
        self.assertEqual([case.test_id for case in cases], ['CASE_1'])
        self.assertEqual(cases[0].sources[0]['repo'], 'qe_suit')

    def test_default_repository_name_is_normalized(self):
        release = self.repo / 'releases/product/1.yaml'
        release.parent.mkdir(parents=True, exist_ok=True)
        release.write_text('release:\n  status: in-progress\n  work-items:\n'
                           '    - qa_epic: QA-123\n      repo: pn-b2b-client\n'
                           '      branch: base\n', encoding='utf-8')
        self.assertEqual(active_source_specs(self.repo)['QA-123'], [('', 'base')])

    def test_rejects_unlisted_repository_before_resolving_its_path(self):
        with self.assertRaisesRegex(CollectionError, 'Unsupported source repository'):
            collect_from_sources(self.repo, 'QA-123', [('../other', 'base')], r'\[([^\]]+)\]')
        release = self.repo / 'releases/product/1.yaml'
        release.parent.mkdir(parents=True, exist_ok=True)
        release.write_text('release:\n  status: in-progress\n  work-items:\n'
                           '    - qa_epic: QA-123\n      repo: ../other\n'
                           '      branch: base\n', encoding='utf-8')
        with self.assertRaisesRegex(CollectionError, 'Unsupported source repository'):
            active_source_specs(self.repo)

    def test_conflicting_duplicate_ids_in_same_branch_are_not_overwritten(self):
        self.write_scenario('duplicate.feature', 'CASE_1', 'different')
        self.commit('ambiguous ID')
        with self.assertRaisesRegex(CollectionError, 'CASE_1'):
            self.collector().collect('QA-123', ['base'])

    def test_docstring_changes_are_part_of_version_comparison(self):
        self.git('checkout', '-b', 'feature/anna')
        path = self.repo / 'case.feature'
        path.write_text(path.read_text() + '      """\n      anna\n      """\n')
        self.commit('anna docstring')
        self.git('checkout', '-b', 'feature/luca', 'base')
        path.write_text(path.read_text() + '      """\n      luca\n      """\n')
        self.commit('luca docstring')
        with self.assertRaises(CollectionError):
            self.collector().collect('QA-123', ['feature/anna', 'feature/luca'])

    def test_many_epics_share_branch_scan_and_identical_blob_parsing(self):
        source = 'Feature: Many epics\n'
        for index in range(30):
            source += (f'  @work-item:QA-{index}\n  Scenario: [CASE_{index}] Example\n'
                       '    Given ready\n    Then accepted\n')
        (self.repo / 'case.feature').write_text(source)
        self.commit('30 QA Epics')
        common = self.git('rev-parse', 'HEAD')
        branches = [f'feature/person-{index}' for index in range(4)]
        for branch in branches:
            self.git('checkout', '-b', branch, common)
            self.git('commit', '--allow-empty', '-m', f'unrelated work {branch}')
        collector = self.collector()
        with patch.object(collector, 'git', wraps=collector.git) as git_calls:
            with patch('pst_generator.collection.parse_test_cases', wraps=parse_test_cases) as parse:
                for index in range(30):
                    cases = collector.collect(f'QA-{index}', branches)
                    self.assertEqual([case.test_id for case in cases], [f'CASE_{index}'])
                    self.assertEqual(len(cases[0].sources), 4)
        counts = Counter(call.args[0] for call in git_calls.call_args_list)
        self.assertEqual(counts['grep'], 4)
        self.assertEqual(parse.call_count, 1)
        self.assertLess(sum(counts.values()), 25)

    def test_long_history_uses_batched_git_reads(self):
        self.git('checkout', '-b', 'feature/anna')
        self.write_scenario('case.feature', 'CASE_1', 'updated')
        self.commit('scenario updated')
        tree = self.git('rev-parse', 'base^{tree}')
        head = self.git('rev-parse', 'base')
        for index in range(120):
            head = self.git('commit-tree', tree, '-p', head, '-m', f'unrelated {index}')
        self.git('branch', 'feature/luca', head)
        collector = self.collector()
        with patch.object(collector, 'git', wraps=collector.git) as git_calls:
            with patch('pst_generator.collection.parse_test_cases', wraps=parse_test_cases) as parse:
                cases = collector.collect('QA-123', ['feature/anna', 'feature/luca'])
        self.assertEqual(cases[0].steps[-1].text, 'updated')
        self.assertEqual(parse.call_count, 2)
        self.assertLess(git_calls.call_count, 20)
        # Loading a later branch extends the cached graph without losing parents.
        self.write_scenario('case.feature', 'CASE_1', 'latest')
        self.commit('next scenario version')
        self.git('branch', 'feature/new')
        cases = collector.collect('QA-123', ['feature/luca', 'feature/new'])
        self.assertEqual(cases[0].steps[-1].text, 'latest')

    def test_invalid_file_for_another_epic_does_not_poison_shared_index(self):
        (self.repo / 'broken.feature').write_text('Feature: Broken\n  @work-item:QA-456\n  not Gherkin\n')
        self.commit('broken unrelated feature')
        collector = self.collector()
        self.assertEqual(len(collector.collect('QA-123', ['base'])), 1)
        with self.assertRaisesRegex(CollectionError, 'Cannot parse'):
            collector.collect('QA-456', ['base'])

    def test_people_links_and_review_only_updates(self):
        release = self.repo / 'releases/interop/1.yaml'
        release.parent.mkdir(parents=True)
        release.write_text("""release:
  status: in-progress
  work-items:
    - id: PIN-1
      qa_epic: QA-123
      branch: base
      resources: [{name: Anna}, {name: Luca}, {name: Anna}]
    - id: PIN-2
      qa_epic: QA-456
      branch: develop
      resources: [{name: Other}]
""")
        self.write_scenario('a #1.feature', 'CASE_2', 'new')
        self.commit('add scenario')
        config = self.repo / 'config.yaml'
        config.write_text('{}')
        output = self.repo / 'pst'
        pst = output / 'pst_QA-123.md'
        pull = ('pn-b2b-client', 42)

        def generate(names):
            with patch('pst_generator.cli.approved_reviewers', return_value=names) as lookup:
                self.assertEqual(generate_active(
                    self.repo, config, output, use_state=True,
                    selected_sources={'QA-123': [('', 'base')]},
                    commits={('', 'base'): self.git('rev-parse', 'base')},
                    pulls={('', 'base'): pull, ('', 'develop'): ('pn-b2b-client', 99)}), 0)
                lookup.assert_called_once_with(pull, {})
            return pst.read_text()

        first = generate([])
        self.assertIn('| Responsabile | Anna, Luca |', first)
        self.assertIn('| Contributor | PST test |', first)
        self.assertIn('| Reviewer | In attesa di approvazione |', first)
        sha = self.git('rev-parse', 'base')
        self.assertIn(f'https://github.com/pagopa/pn-b2b-client/blob/{sha}/a%20%231.feature)', first)
        self.assertIn('| Reviewer | Lia |', generate(['Lia']))
        self.assertIn('| Reviewer | In attesa di approvazione |', generate([]))
        release.write_text(release.read_text().replace('Luca', 'Maria'))
        self.assertIn('| Responsabile | Anna, Maria |', generate([]))
        self.assertEqual(len(version_history(output, 'QA-123')), 4)

    def test_last_author_ignores_committer_unrelated_changes_and_merge(self):
        self.git('checkout', '-b', 'feature/anna')
        self.write_scenario('case.feature', 'CASE_1', 'updated')
        self.git('add', '.')
        self.git('commit', '--author=Anna Example <anna@example.invalid>', '-m', 'scenario update')
        # Another scenario in the same file must not change CASE_1 attribution.
        path = self.repo / 'case.feature'
        path.write_text(path.read_text() + '\n  @work-item:QA-456\n  Scenario: [CASE_2] Other\n    Then ok\n')
        self.git('add', '.')
        self.git('commit', '--author=Other <other@example.invalid>', '-m', 'another scenario')
        self.git('checkout', '-b', 'feature/merged', 'base')
        self.git('merge', '--no-ff', '--no-edit', 'feature/anna')
        collector = self.collector()
        cases = collector.with_last_change_authors(collector.collect('QA-123', ['feature/merged']))
        self.assertEqual(cases[0].last_change_authors, ['Anna Example'])
        self.assertIn('| Contributor | Anna Example, PST test |', render_document(cases))
        self.assertIn('**Autori dell’ultima modifica:** Anna Example', render_document(cases))
        with patch.object(collector, 'git', wraps=collector.git) as git_calls:
            collector.with_last_change_authors(cases)
        self.assertEqual(git_calls.call_count, 0)

    def test_deletion_is_an_effective_modification(self):
        path = self.repo / 'case.feature'
        path.write_text(path.read_text().replace('    Given ready\n', ''))
        self.git('add', '.')
        self.git('commit', '--author=Anna Example <anna@example.invalid>', '-m', 'remove precondition')
        collector = self.collector()
        cases = collector.with_last_change_authors(collector.collect('QA-123', ['base']))
        self.assertEqual(cases[0].last_change_authors, ['Anna Example'])

    def test_identical_independent_versions_keep_both_authors(self):
        for branch, author in [('feature/anna', 'Anna'), ('feature/luca', 'Luca')]:
            self.git('checkout', '-b', branch, 'base')
            self.write_scenario('case.feature', 'CASE_1', 'same update')
            self.git('add', '.')
            self.git('commit', f'--author={author} <{author.lower()}@example.invalid>', '-m', 'update')
        collector = self.collector()
        cases = collector.with_last_change_authors(collector.collect('QA-123', ['feature/anna', 'feature/luca']))
        self.assertEqual(len(cases), 1)
        self.assertEqual(cases[0].last_change_authors, ['Anna', 'Luca'])
