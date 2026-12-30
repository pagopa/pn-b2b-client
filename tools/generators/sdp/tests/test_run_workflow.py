import io
import json
import os
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from run_workflow import run
from sdp_generator import load_manifest

ROOT = Path(__file__).resolve().parents[4]


class WorkflowTests(unittest.TestCase):
    def test_manual_all_active_uses_schedule_selection_and_honors_dry_run(self):
        self.manifest('draft', 'draft')
        active = self.manifest('active', 'in-progress')
        closed = self.manifest('closed', 'closed', 'send')
        env = {'GITHUB_EVENT_NAME': 'workflow_dispatch', 'SDP_SCOPE': 'all-active',
               'SDP_PRODUCT': '', 'SDP_RELEASE': '', 'SDP_DRY_RUN': 'true'}
        with patch.dict(os.environ, env), patch('run_workflow.generate', return_value=0) as generate, redirect_stdout(io.StringIO()):
            self.assertEqual(run(), 0)
        self.assertEqual([call.args[0] for call in generate.call_args_list],
                         [[active, '--dry-run'], [closed, '--dry-run']])

    def test_unknown_scope_is_rejected(self):
        with patch.dict(os.environ, {'GITHUB_EVENT_NAME': 'workflow_dispatch', 'SDP_SCOPE': 'invalid'}), patch('run_workflow.generate') as generate, redirect_stderr(io.StringIO()):
            self.assertEqual(run(), 1)
        generate.assert_not_called()

    def test_closed_legacy_manifest_is_excluded_before_validation(self):
        Path('releases/interop/legacy.yaml').write_text(
            'release:\n  version: legacy\n  status: closed\n  work-items: []\n')
        active = self.manifest('current', 'in-progress')
        with patch.dict(os.environ, {'GITHUB_EVENT_NAME': 'schedule'}), patch('run_workflow.generate', return_value=0) as generate, redirect_stdout(io.StringIO()) as log:
            self.assertEqual(run(), 0)
        generate.assert_called_once_with([active])
        self.assertIn('manifest legacy closed, elaborazione esclusa', log.getvalue())

    def setUp(self):
        self.release = load_manifest(ROOT / 'releases/template.yaml')
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        previous = Path.cwd()
        os.chdir(self.temp.name)
        self.addCleanup(os.chdir, previous)
        for product in ('send', 'interop'):
            Path('releases', product).mkdir(parents=True)

    def manifest(self, name, status='planned', product='interop'):
        data = dict(self.release, product=product.upper(), status=status)
        path = Path('releases', product, name + '.yaml')
        path.write_text(yaml.safe_dump({'release': data}))
        return str(path)

    def test_scheduled_run_with_only_excluded_manifests_writes_empty_report(self):
        self.manifest('draft', 'draft')
        Path('releases/interop/legacy.yaml').write_text('release: {version: legacy, status: closed}\n')
        report = Path('sdp-results.jsonl')
        with (patch.dict(os.environ, GITHUB_EVENT_NAME='schedule', SDP_REPORT=str(report)),
              patch('run_workflow.generate') as generate, redirect_stdout(io.StringIO())):
            self.assertEqual(run(), 0)
        generate.assert_not_called()
        self.assertEqual(report.read_text(), '')

    def test_invalid_manifest_is_not_an_empty_scheduled_run(self):
        Path('releases/send/bad.yaml').write_text('invalid')
        report = Path('sdp-results.jsonl')
        with (patch.dict(os.environ, GITHUB_EVENT_NAME='schedule', SDP_REPORT=str(report)),
              redirect_stderr(io.StringIO())):
            self.assertEqual(run(), 1)
        self.assertTrue(json.loads(report.read_text())['failed'])

    def test_schedule_skips_drafts_and_continues_after_failure(self):
        self.manifest('a-draft', 'draft')
        active = self.manifest('b-active', 'in-progress')
        closed = self.manifest('c-closed', 'closed', 'send')
        Path('releases/template.yaml').write_text('invalid template ignored')
        with patch.dict(os.environ, {'GITHUB_EVENT_NAME': 'schedule', 'SDP_DRY_RUN': 'true'}), patch('run_workflow.generate', side_effect=[1, 0]) as generate, redirect_stdout(io.StringIO()):
            self.assertEqual(run(), 1)
        self.assertEqual([call.args[0] for call in generate.call_args_list], [[active], [closed]])

    def test_invalid_manifest_does_not_block_remaining_releases(self):
        Path('releases/interop/a.yaml').write_text('invalid')
        valid = self.manifest('b')
        with patch.dict(os.environ, {'GITHUB_EVENT_NAME': 'schedule'}), patch('run_workflow.generate', return_value=0) as generate, redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(run(), 1)
        generate.assert_called_once_with([valid])

    def test_all_missing_repositories_are_logged_before_skipping_invalid_release(self):
        valid = self.manifest('valid', 'in-progress', 'send')
        item = self.release['work-items'][0]
        del item['repo']
        self.release['work-items'] = [dict(item, id=f'PN-{n}', qa_epic=f'QA-{n}', branch=f'feature/QA-{n}')
                                      for n in range(1, 6)]
        invalid = self.manifest('invalid', 'in-progress')
        with (patch.dict(os.environ, GITHUB_EVENT_NAME='schedule'),
              patch('run_workflow.generate', return_value=0) as generate,
              redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as errors):
            self.assertEqual(run(), 1)
        generate.assert_called_once_with([valid])
        log = errors.getvalue()
        self.assertIn(invalid, log)
        self.assertIn('Errori: 5 · Pubblicazione bloccata', log)
        for n in range(1, 6):
            self.assertIn(f'QA-{n} · PN-{n} · work-items[{n}].repo/repos', log)

    def test_manual_selection_and_dry_run(self):
        selected = self.manifest('2.26.0')
        self.manifest('another')
        env = {'GITHUB_EVENT_NAME': 'workflow_dispatch', 'SDP_PRODUCT': 'interop', 'SDP_RELEASE': '2.26.0', 'SDP_DRY_RUN': 'true'}
        with patch.dict(os.environ, env), patch('run_workflow.generate', return_value=0) as generate, redirect_stdout(io.StringIO()):
            self.assertEqual(run(), 0)
        generate.assert_called_once_with([selected, '--dry-run'])

    def test_manual_path_traversal_is_rejected(self):
        env = {'GITHUB_EVENT_NAME': 'workflow_dispatch', 'SDP_PRODUCT': 'interop', 'SDP_RELEASE': '../template'}
        with patch.dict(os.environ, env), patch('run_workflow.generate') as generate, redirect_stderr(io.StringIO()):
            self.assertEqual(run(), 1)
        generate.assert_not_called()

    def test_manifest_product_must_match_directory(self):
        path = self.manifest('wrong', product='send')
        Path(path).rename('releases/interop/wrong.yaml')
        with patch.dict(os.environ, {'GITHUB_EVENT_NAME': 'schedule'}), patch('run_workflow.generate') as generate, redirect_stderr(io.StringIO()):
            self.assertEqual(run(), 1)
        generate.assert_not_called()

    def test_workflow_schedule_matches_documented_configuration(self):
        workflow = yaml.load((ROOT / '.github/workflows/sdp-generator.yml').read_text(), Loader=yaml.BaseLoader)
        config = yaml.safe_load((ROOT / 'tools/generators/sdp/config.yaml').read_text())
        hour, minute = config['schedule']['time'].split(':')
        self.assertEqual(workflow['on']['schedule'], [{'cron': f'{int(minute)} {int(hour)} * * *', 'timezone': config['schedule']['timezone']}])
        self.assertIn('workflow_dispatch', workflow['on'])


if __name__ == '__main__':
    unittest.main()
