import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from recap import Recap, main, planning_summary


class RecapTest(unittest.TestCase):
    def test_without_branch_keeps_planning_and_jira_without_technical_alerts(self):
        recap, item = self.started_recap()
        item.update(sequence=1, strategies=['NRT TM STANDARD', 'TM VERTICALE'], priority='Medium', size=2)
        recap.jira_statuses['QA-123'] = {'name': 'In corso', 'category': 'indeterminate'}
        release = {'status': 'in-progress', 'version': '1', 'work-items': [item]}
        with (patch.object(recap, 'pst_summary') as pst, patch.object(recap, 'branch_status') as branch,
              patch.object(recap, 'progress_warning') as warning, patch.object(recap, 'pr_status') as pr):
            report = '\n'.join(recap.release_lines('interop', Path('1.yaml'), release))
        for check in (pst, branch, warning, pr):
            check.assert_not_called()
        for value in ('QA-123', 'PIN-1', 'Alice Example', 'In corso', 'Effort previsto', 'senza branch'):
            self.assertIn(value, report)

    def test_daily_filters_and_pl_section(self):
        from datetime import date
        from schedule import Schedule
        from slack_payload import visual_blocks
        schedule = Schedule([['Risorsa', '22/12/26', '23/12/26'],
                             ['Michele Dario Scalia', 'PN-1 Ex-PN-2 PN-3', 'PN-4 Ex-PN-5']],
                            today=date(2026, 12, 22))
        items = [dict(id=f'PN-{i}', qa_epic=f'QA-{i}', size=0 if i in (2, 3, 5) else 1,
                      resources=[{'name': 'Michele Dario Scalia'}], sequence=i,
                      strategies=['TM VERTICALE'], priority='Medium') for i in range(1, 8)]
        items[-1]['strategies'] = ['NRT TM AD-HOC', 'NRT TA STANDARD']
        release = {'status': 'in-progress', 'version': '1', 'work-items': items}
        report = '\n'.join(Recap(self.repo, schedule=schedule).release_lines('send', Path('1.yaml'), release))
        main, pl = report.split('**Principal Lead · Riepilogo release**')
        self.assertIn('Work item: **4**', main)
        self.assertIn('**Attività da pianificare: 2**', pl)
        self.assertIn('**Attività in release: 7**', pl)
        self.assertIn('(NRT), fuori dal recap: **1**', pl)
        self.assertIn('Inizio già pianificato dopo oggi, fuori dal recap: **2**.', pl)
        self.assertIn('Nel recap di oggi: **4** (2 nella sezione degli assegnatari e 2 da pianificare).', pl)
        self.assertIn('**Solo esecuzione: 3 su 7**', pl)
        self.assertIn('QA-1 · PN-1', main)
        self.assertIn('QA-2 · PN-2', main)
        self.assertIn('solo esecuzione', main)
        self.assertNotIn('nessuna preparazione', main)
        for number in (4, 5, 7):
            self.assertNotIn(f'QA-{number}', report)
        for number in (3, 6):
            self.assertNotIn(f'QA-{number}', main)
            self.assertIn(f'QA-{number}', pl)
        self.assertIn('Ex-PN-3', pl)
        self.assertTrue(any(block['type'] == 'header' and 'Principal Lead' in block['text']['text']
                            for block in visual_blocks(report)))

    def test_unestimated_preparation_is_visible_and_excluded_from_execution_count(self):
        from datetime import date
        from schedule import Schedule
        from slack_payload import release_threads
        schedule = Schedule([['Risorsa', '22/12/26', '23/12/26'],
                             ['Alice Example', 'PIN-1', 'Ex-PIN-1 PIN-2']],
                            today=date(2026, 12, 22))
        items = [dict(id=f'PIN-{n}', qa_epic=f'QA-{n}', resources=[{'name': 'Alice Example'}],
                      sequence=n, strategies=['TM VERTICALE'], priority='Medium') for n in range(1, 4)]
        release = {'status': 'in-progress', 'version': '1', 'work-items': items}
        report = '\n'.join(Recap(self.repo, schedule=schedule).release_lines('interop', Path('1.yaml'), release))
        main, pl = report.split('**Principal Lead · Riepilogo release**')
        self.assertIn('Effort previsto: **stima mancante**', main)
        self.assertIn('QA-1 · PIN-1', main)
        self.assertNotIn('QA-2', report)
        self.assertIn('Ex-PIN-3', pl)
        self.assertIn('**Solo esecuzione: 1 su 3**', pl)
        self.assertIn('**Attività da pianificare: 1**', pl)
        thread, = release_threads(report)
        self.assertIn('Warning: **1**', thread['root'])
        self.assertIn('Criticità: **1**', thread['root'])

    def test_pl_counts_overlap_even_without_calendar_or_unplanned_items(self):
        from slack_payload import release_threads
        release = {'status': 'in-progress', 'version': '1', 'work-items': [
            {'id': 'PN-1', 'strategies': ['NRT TM STANDARD'], 'size': 0},
            {'id': 'PN-2', 'strategies': ['NRT TA AD-HOC'], 'size': 2},
            {'id': 'PN-3', 'strategies': ['NRT TA STANDARD', 'TA VERTICALE']},
        ]}
        report = '\n'.join(Recap(self.repo).release_lines('send', Path('1.yaml'), release))
        thread, = release_threads(report)
        self.assertIn('Work item: **1**', thread['root'])
        detail = thread['replies'][0]
        self.assertIn('(NRT), fuori dal recap: **2**', detail)
        self.assertIn('**Solo esecuzione: 2 su 3** (1 con stima zero, 1 senza stima)', detail)
        self.assertIn('Quelle con soli test NRT sono **1**', detail)
        self.assertIn('Nel recap di oggi: **1**.', detail)
        self.assertIn('Calendario non verificato', detail)
        self.assertNotIn('Attività da pianificare', detail)
        self.assertNotIn('PN-1', detail)

    def test_two_repos_one_pst_and_one_effort(self):
        path = self.manifest()
        path.write_text(path.read_text().replace('repo: pn-b2b-client', 'repos: [pn-b2b-client, qe_suit]'))
        recap = Recap(self.repo, github=True)
        with (patch.object(recap, 'workflow_status', return_value=[]),
              patch.object(recap, 'pr_status', side_effect=['PR in Draft', 'PR non presente']),
              patch.object(recap, 'merged_status', return_value='PR integrata'),
              patch.object(recap, 'pst_summary', return_value='PST disponibile') as pst):
            text = recap.render()
        pst.assert_called_once()
        self.assertEqual(text.count('**QA-123 · PIN-1'), 1)
        self.assertIn('`pn-b2b-client` · branch presente; PR in Draft', text)
        self.assertIn('`qe_suit` · PR integrata', text)

    def test_non_string_status_warns_without_blocking_valid_releases(self):
        for status in ('[in-progress]', '{state: in-progress}', 'null', '123'):
            with self.subTest(status=status):
                self.manifest(status, 'invalid.yaml')
                text = Recap(self.repo).render()
                self.assertIn('release.status deve essere una stringa', text)
                self.assertIn('**INTEROP 1 — elementi da verificare**', text)
                selected = Recap(self.repo).render('interop', 'invalid')
                self.assertIn('release.status deve essere una stringa', selected)

    def test_done_category_suppresses_missing_progress_alert(self):
        recap, item = self.started_recap()
        recap.jira_statuses['QA-123'] = {'name': 'Conclusa', 'category': 'done'}
        self.assertIsNone(recap.progress_warning(item, 'in-progress', 'PR non presente'))

    def test_done_name_without_done_category_does_not_suppress_alert(self):
        recap, item = self.started_recap()
        recap.jira_statuses['QA-123'] = {'name': 'Done', 'category': None}
        with patch.object(recap, 'pst_presence', return_value=False):
            self.assertIsNotNone(recap.progress_warning(item, 'in-progress', 'PR non presente'))

    def started_recap(self, first='02/12/26'):
        from datetime import date
        from schedule import Schedule
        schedule = Schedule([['Risorsa', first, '04/12/26'], ['Alice Example', 'PIN-1', '']], today=date(2026, 12, 3))
        return Recap(self.repo, schedule=schedule), {'id': 'PIN-1', 'size': 1, 'qa_epic': 'QA-123', 'resources': [{'name': 'Alice Example'}]}

    def test_validation_gate_follows_checklist_order(self):
        from recap import validation_start
        from datetime import date
        for env in ('test', 'qa'):
            delivery = {'dev': None, env: '2027-02-02', 'uat': '2027-02-17', 'prod': None}
            self.assertEqual(validation_start({'delivery': delivery}), date(2027, 2, 2))
            delivery[env] = None
            self.assertIsNone(validation_start({'delivery': delivery}))
        self.assertIsNone(validation_start({}))

    def test_alert_counts_and_jira_categories_per_thread(self):
        from slack_payload import release_threads
        recap, item = self.started_recap()
        recap.jira_statuses['QA-123'] = {'name': 'In corso', 'category': 'indeterminate'}
        release = {'status': 'in-progress', 'work-items': [dict(item, size=2), {'id': 'PIN-2'}]}
        with patch.object(recap, 'pst_presence', return_value=False):
            text = '\n'.join(recap.release_lines('interop', Path('1.yaml'), release))
        thread, = release_threads(text)
        for expected in ('Work item: **2**', 'In corso 1', 'Stato non disponibile 1',
                         'Criticità: **3**', 'Warning: **1**', 'Avvisi di pianificazione: **2**',
                         'Avvisi di avanzamento: **2**'):
            self.assertIn(expected, thread['root'])
        self.assertIn('esecuzione Ex-PIN-2 assente', thread['replies'][0])

    def test_single_repo_merged_pr_does_not_trigger_missing_pr(self):
        recap, item = self.started_recap()
        recap.github = True
        with (patch.object(recap, 'pr_status', return_value='PR non presente'),
              patch.object(recap, 'merged_status', return_value='PR integrata'),
              patch.object(recap, 'pst_presence', return_value=True)):
            text = '\n'.join(recap.release_lines('interop', Path('1.yaml'),
                             {'status': 'in-progress', 'work-items': [item]}))
        self.assertIn('PR integrata', text)
        self.assertNotIn('Avanzamento ·', text)

    def test_missing_pr_and_pst_after_planned_start_get_attention(self):
        recap, item = self.started_recap()
        with patch.object(recap, 'pst_presence', return_value=False):
            warning = recap.progress_warning(item, 'in-progress', 'PR non presente')
        self.assertIn('attività iniziata il 02/12, da un giorno', warning)
        self.assertIn('🔴 Avanzamento', warning)
        self.assertIn('PR non presente e PST non disponibile', warning)

    def test_not_started_today_or_future_does_not_get_attention(self):
        for day in ('03/12/26', '05/12/26'):
            recap, item = self.started_recap(day)
            with patch.object(recap, 'pst_presence', return_value=False):
                self.assertIsNone(recap.progress_warning(item, 'in-progress', 'PR non presente'))

    def test_unavailable_data_is_not_treated_as_missing_evidence(self):
        recap, item = self.started_recap()
        with patch.object(recap, 'pst_presence', return_value=None):
            self.assertIsNone(recap.progress_warning(item, 'in-progress', 'NON DISPONIBILE: GitHub'))

    def test_each_missing_evidence_is_reported_individually(self):
        recap, item = self.started_recap()
        with patch.object(recap, 'pst_presence', return_value=True):
            warning = recap.progress_warning(item, 'in-progress', 'PR non presente')
            self.assertIn('PR non presente', warning)
            self.assertIn('🟠 Avanzamento', warning)
            self.assertNotIn('PST non disponibile', warning)
        with patch.object(recap, 'pst_presence', return_value=False):
            warning = recap.progress_warning(item, 'in-progress', 'PR in Draft')
            self.assertIn('PST non disponibile', warning)
            self.assertNotIn('PR non presente', warning)

    def test_non_active_preparation_or_ambiguous_allocation_is_not_alerted(self):
        recap, item = self.started_recap()
        self.assertIsNone(recap.progress_warning(item, 'execution', 'PR non presente'))
        self.assertIsNone(recap.progress_warning(item, 'in-progress', 'PR non presente', ambiguous=True))

    def test_activity_block_matches_requested_readable_format(self):
        from datetime import date
        from schedule import Schedule
        path = self.manifest()
        path.write_text(path.read_text().replace('branch: feature/QA-123',
                        'branch: feature/QA-123\n      size: 2\n      resources:\n'
                        '        - name: Alice Example\n          role: TA'))
        schedule = Schedule([['Risorsa', '01/12/26', '02/12/26'], ['Alice Example', 'PIN-1', 'PIN-1']], today=date(2026, 12, 1))
        text = Recap(self.repo, schedule=schedule).render()
        expected = ('**QA-123 · PIN-1 — Alice Example**\n'
                    'Stato Jira non disponibile.\n'
                    'Effort previsto: **2 gg/uomo** · pianificato sulla risorsa assegnata: **2 gg/uomo**, dal **01/12 al 02/12**.\n'
                    '**Allocazione coerente con la stima.**')
        self.assertIn(expected, text)

    def test_schedule_is_included_and_shared_product_is_not_double_attributed(self):
        from datetime import date
        from schedule import Schedule
        self.manifest(extra='    - id: PIN-1\n      qa_epic: QA-456\n      branch: feature/QA-456\n')
        schedule = Schedule([['Risorsa', '01/12/26', '02/12/26'], ['Alice', 'PIN-1', 'PIN-1']], today=date(2026, 12, 3))
        text = Recap(self.repo, schedule=schedule).render()
        self.assertIn('Periodo non limitato', text)
        self.assertEqual(text.count('allocazioni non attribuite alla singola QA Epic'), 2)
        self.assertNotIn('preparazione pianificata: 2', text)

    def send_manifest(self):
        path = self.repo / 'releases/send/GA27Q1.A.yaml'
        path.write_text("""release:
  version: GA27Q1.A
  product: SEND
  status: in-progress
  work-items:
    - id: PN-22516
      qa_epic: QA-20157
      repos: [pn-b2b-client, qe_suit]
      resources: [{name: Tullio Ranieri, role: TA}]
      size: 10
""")
        return path

    def calendar_report(self, responses, *args):
        with (patch('schedule.read_rows', side_effect=responses) as read,
              patch('recap.sdp_link', return_value='SDP: non disponibile.'),
              patch('builtins.print') as output):
            self.assertEqual(main(['--repo', str(self.repo), '--schedule', *args]), 0)
        return read, output.call_args.args[0]

    def test_separate_calendars_and_threads(self):
        from slack_payload import release_threads
        self.send_manifest()
        self.manifest(name='2.yaml').write_text('release: {version: "2", status: planned, work-items: []}')
        header = ['Risorsa', '21/12/26', '22/12/26']
        read, text = self.calendar_report([
            [header, ['Tullio Ranieri', 'PN-22516', 'PN-22516']],
            [header, ['Tullio Ranieri', 'PN-22516', '']],
        ])
        interop = '1_-IBpQp31oOWhu9NLKD-Z7tEwTemR9z2ac1P2wCu1EE'
        send = '1h7MANsnZb33BxX7YlyU-wP5Q2OgqkZBOvQuLL18sHXI'
        self.assertEqual([call.args for call in read.call_args_list],
                         [(None, key, '2026 Allocazione risorse') for key in (interop, send)])
        threads = release_threads(text)
        self.assertEqual(len(threads), 3)
        for thread in threads:
            detail = '\n'.join(thread['replies'])
            if 'SEND' in thread['root']:
                self.assertIn(send, detail)
                self.assertNotIn(interop, detail)
                self.assertIn('QA-20157 · PN-22516', detail)
                self.assertIn('pianificato sulla risorsa assegnata: **1 gg/uomo**', detail)
            else:
                self.assertIn(interop, detail)
                self.assertNotIn(send, detail)

    def test_send_error_is_local_and_cached(self):
        from slack_payload import release_threads
        self.send_manifest()
        (self.repo / 'releases/send/2.yaml').write_text('release: {version: "2", status: planned}')
        rows = [['Risorsa', '21/12/26', '22/12/26'], ['Alice', 'PIN-1', '']]
        read, text = self.calendar_report([rows, ValueError('Errore SEND')])
        self.assertEqual(read.call_count, 2)
        for thread in release_threads(text):
            detail = '\n'.join(thread['replies'])
            self.assertEqual('Calendario NON DISPONIBILE: Errore SEND' in detail, 'SEND' in thread['root'])
            self.assertEqual('Controlli di pianificazione e avanzamento non eseguiti' in thread['root'],
                             'SEND' in thread['root'])
            self.assertEqual('Calendario letto:' in detail, 'INTEROP' in thread['root'])

    def test_send_only_with_override(self):
        self.send_manifest()
        rows = [['Risorsa', '21/12/26', '22/12/26'], ['Tullio Ranieri', 'PN-22516', '']]
        read, text = self.calendar_report([rows], '--product', 'send', '--spreadsheet', 'alternate',
                                          '--sheet', 'Test')
        read.assert_called_once_with(None, 'alternate', 'Test')
        self.assertIn('spreadsheets/d/alternate/edit', text)
        self.assertNotIn('INTEROP', text)

    def test_calendar_access_failure_does_not_stop_recap(self):
        with patch('schedule.read_rows', side_effect=ValueError('Permessi mancanti')), patch('builtins.print') as output:
            self.assertEqual(main(['--repo', str(self.repo), '--schedule']), 0)
        text = output.call_args.args[0]
        self.assertIn('Calendario NON DISPONIBILE: Permessi mancanti', text)
        self.assertIn('QA-123', text)

    def test_planning_displays_resources_roles_and_estimate(self):
        item = {'resources': [{'name': 'Alice Example', 'role': 'TA'},
                              {'name': 'Bob Example', 'role': 'TM'}], 'size': 2.5}
        self.assertEqual(planning_summary(item),
                         'Alice Example (TA), Bob Example (TM) · effort previsto: 2.5 gg/uomo')

    def test_missing_and_invalid_estimates_are_not_zero(self):
        self.assertIn('risorse da definire · effort previsto: solo esecuzione', planning_summary({}))
        for value in (True, -1, float('nan'), float('inf'), 'S'):
            self.assertIn('effort non valido', planning_summary({'size': value}))
        self.assertIn('effort previsto: solo esecuzione', planning_summary({'size': 0}))

    def test_requested_wording_and_resources_in_release_report(self):
        path = self.manifest()
        path.write_text(path.read_text().replace('branch: feature/QA-123',
                        'branch: feature/missing\n      size: 3\n      resources:\n'
                        '        - name: Alice Example\n          role: TA'))
        activity_line = 'Push oggi · 1 commit di oggi · Gherkin oggi sì · +2 / −1 righe oggi'
        real_run = subprocess.run

        def run_without_github(args, **kwargs):
            self.assertNotEqual(args[0], 'gh', 'Il rendering di test non deve invocare GitHub')
            return real_run(args, **kwargs)

        with (patch('recap.BranchActivity') as activity,
              patch('recap.sdp_link', return_value=''),
              patch('recap.subprocess.run', side_effect=run_without_github)):
            activity.return_value.summarize.return_value = activity_line
            recap = Recap(self.repo, github=True)
            with (patch.object(recap, 'pr_status', return_value='PR non presente'),
                  patch.object(recap, 'workflow_status', return_value=[])):
                text = recap.render()
            activity.return_value.summarize.assert_called_once_with('pn-b2b-client', 'feature/missing')
            activity.return_value.close.assert_called_once_with()
        self.assertIn('**QA-123 · PIN-1 — Alice Example**', text)
        self.assertIn('Effort previsto: **3 gg/uomo**', text)
        self.assertIn('branch `feature/missing` non trovato in `pn-b2b-client`', text)
        self.assertIn('PR non presente', text)
        self.assertIn(activity_line, text)
        self.assertNotIn('branch QA `', text)

    def test_activity_is_limited_to_dedicated_branches_across_active_releases(self):
        self.manifest(extra=(
            '    - id: PIN-2\n      qa_epic: QA-124\n      branch: develop\n'
            '    - id: PIN-3\n      qa_epic: QA-125\n      branch: custom-default\n'
            '    - id: PIN-4\n      qa_epic: QA-126\n      branch: feature/custom-title\n'
        ))
        other = self.manifest(name='2.yaml')
        other.write_text(other.read_text().replace('QA-123', 'QA-127', 1))
        self.git('symbolic-ref', 'refs/remotes/origin/HEAD', 'refs/remotes/origin/custom-default')

        with (patch('recap.BranchActivity') as activity,
              patch('recap.sdp_link', return_value=''),
              patch.object(Recap, 'pr_status', return_value='PR non presente'),
              patch.object(Recap, 'workflow_status', return_value=[])):
            activity.return_value.summarize.return_value = 'Nessun push oggi sul branch'
            text = Recap(self.repo, github=True).render('interop', '1')

        activity.return_value.summarize.assert_called_once_with('pn-b2b-client', 'feature/custom-title')
        self.assertEqual(text.count('Nessun push oggi sul branch'), 1)

    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.repo = Path(self.temp.name)
        self.git('init', '-q', '-b', 'develop')
        self.git('config', 'user.name', 'Test')
        self.git('config', 'user.email', 'test@example.invalid')
        (self.repo / 'releases/interop').mkdir(parents=True)
        (self.repo / 'releases/send').mkdir()
        (self.repo / 'base').write_text('base')
        self.git('add', '.')
        self.git('commit', '-qm', 'base')
        self.git('branch', 'feature/QA-123')
        self.manifest()

    def git(self, *args):
        return subprocess.check_output(['git', '-C', str(self.repo), *args], stderr=subprocess.PIPE, text=True)

    def manifest(self, status='in-progress', name='1.yaml', extra=''):
        path = self.repo / 'releases/interop' / name
        path.write_text('release:\n  version: "1"\n  product: INTEROP\n'
                        f'  status: {status}\n  work-items:\n'
                        '    - id: PIN-1\n      qa_epic: QA-123\n      repo: pn-b2b-client\n'
                        '      branch: feature/QA-123\n' + extra)
        return path

    def output(self, text='# PST\n', valid=True):
        self.git('switch', '-qc', 'output')
        (self.repo / 'pst_QA-123.md').write_text(text)
        (self.repo / '.state').mkdir()
        state = {'outputs': {'pst_QA-123.md': hashlib.sha256(text.encode()).hexdigest() if valid else 'wrong'}}
        (self.repo / '.state/QA-123.json').write_text(json.dumps(state))
        self.git('add', 'pst_QA-123.md', '.state')
        self.git('commit', '-qm', 'PST')
        self.git('update-ref', 'refs/remotes/origin/pst-output', 'HEAD')
        self.git('switch', '-q', 'develop')

    def test_selects_active_releases_and_excludes_closed_and_draft(self):
        self.manifest('closed', 'closed.yaml')
        self.manifest('draft', 'draft.yaml')
        self.manifest('execution', 'execution.yaml')
        text = Recap(self.repo).render()
        self.assertIn('in-progress', text)
        self.assertIn('execution', text)
        self.assertNotIn('Manifest: `releases/interop/closed.yaml`', text)
        self.assertNotIn('Manifest: `releases/interop/draft.yaml`', text)

    def test_pst_warning_and_integrity_read_from_git_not_workspace(self):
        self.output('# PST\n<details><summary>Warning: fonti mancanti</summary></details>')
        text = Recap(self.repo).render()
        self.assertIn('PST con warning da verificare', text)
        self.assertIn('[Apri PST]', text)
        self.assertNotIn('| Work item |', text)
        self.assertNotIn('; integrità verificata', text)
        self.assertIn('integrità verificata', Recap(self.repo).pst_status('QA-123', 'in-progress'))
        self.assertNotIn('scenari assenti', text)

    def test_corrupted_output_is_informational(self):
        self.output(valid=False)
        self.assertIn('integrità diversa', Recap(self.repo).render())

    def test_missing_pst_is_not_missing_scenarios(self):
        self.output()
        self.git('update-ref', 'refs/remotes/origin/pst-output', 'develop')
        text = Recap(self.repo).render()
        self.assertIn('PST non disponibile', text)
        self.assertNotIn('nessuno scenario', text)

    def test_repository_override_and_fallback_branch(self):
        path = self.manifest()
        path.write_text(path.read_text().replace('repo: pn-b2b-client', 'repo: qe_suit').replace('branch: feature/QA-123', 'branch:'))
        recap = Recap(self.repo, {'qe_suit': self.repo})
        with patch.object(recap, 'branch_status', wraps=recap.branch_status) as branch_status:
            recap.render()
        branch_status.assert_called_with('qe_suit', 'feature/QA-123')

    def test_missing_epic_and_duplicate_identity(self):
        self.manifest(extra='    - id: PIN-1\n      qa_epic: QA-123\n'
                            '    - id: PIN-2\n      qa_epic:\n')
        text = Recap(self.repo).render()
        self.assertIn('coppia work item / QA Epic duplicata', text)
        self.assertIn('QA Epic da definire', text)

    def test_invalid_manifest_does_not_stop_other_release(self):
        (self.repo / 'releases/interop/broken.yaml').write_text('release: [bad')
        text = Recap(self.repo).render()
        self.assertIn('impossibile leggere il manifest', text)
        self.assertIn('QA-123', text)

    def test_offline_never_calls_github(self):
        with patch('recap.run', wraps=__import__('recap').run) as run:
            Recap(self.repo).render()
        self.assertTrue(all(call.args[0] == 'git' for call in run.call_args_list))

    def test_github_failure_is_unavailable_not_no_pr(self):
        recap = Recap(self.repo, github=True)
        with patch('recap.run', side_effect=ValueError('network unavailable')):
            text = recap.pr_status('qe_suit', 'feature/QA-123')
        self.assertIn('NON DISPONIBILE', text)
        self.assertNotIn('Nessuna PR', text)

    def test_approved_pr_does_not_approve_pst(self):
        recap = Recap(self.repo, github=True)
        with patch('recap.run', return_value=json.dumps([{'url': 'https://example/pr/1', 'isDraft': False, 'reviewDecision': 'APPROVED', 'headRefName': 'feature/QA-123', 'isCrossRepository': False}])):
            self.assertIn('PR approvata. [Apri PR]', recap.pr_status('qe_suit', 'feature/QA-123'))

    def test_many_branches_require_one_pr_query_per_repository(self):
        recap = Recap(self.repo, github=True)
        prs = [{'url': 'https://example/pr/1', 'isDraft': True, 'reviewDecision': '',
                'headRefName': 'feature/QA-123', 'isCrossRepository': False}]
        with patch('recap.run', return_value=json.dumps(prs)) as run:
            self.assertIn('PR in Draft', recap.pr_status('qe_suit', 'feature/QA-123'))
            for number in range(124, 150):
                self.assertEqual(recap.pr_status('qe_suit', f'feature/QA-{number}'), 'PR non presente')
            run.assert_called_once()

    def test_network_failure_is_cached_for_other_branches(self):
        recap = Recap(self.repo, github=True)
        with patch('recap.run', side_effect=ValueError('network unavailable')) as run:
            for number in range(10):
                self.assertIn('NON DISPONIBILE', recap.pr_status('qe_suit', f'feature/QA-{number}'))
            run.assert_called_once()

    def test_limited_list_does_not_claim_missing_pr(self):
        recap = Recap(self.repo, github=True)
        prs = [{'url': 'https://example/pr/1', 'isDraft': True, 'headRefName': 'other',
                'isCrossRepository': True}] * 1000
        with patch('recap.run', return_value=json.dumps(prs)):
            self.assertIn('elenco PR limitato', recap.pr_status('qe_suit', 'feature/QA-123'))

    def test_duplicate_items_render_epic_once_and_keep_duplicate_warning(self):
        self.manifest(extra='    - id: PIN-1\n      qa_epic: QA-123\n      branch: feature/QA-123\n')
        text = Recap(self.repo).render()
        self.assertEqual(text.count('**QA-123 · PIN-1 — '), 1)
        self.assertIn('coppia work item / QA Epic duplicata', text)

    def test_workflow_summary_uses_readable_labels_and_does_not_infer_success(self):
        recap = Recap(self.repo, github=True)
        response = [{'status': 'in_progress', 'conclusion': '', 'url': 'https://example/run', 'createdAt': '2026-12-03T05:00:00Z'}]
        with patch('recap.run', return_value=json.dumps(response)):
            text = '\n'.join(recap.workflow_status())
        self.assertIn('**Generate PST:** esecuzione in corso', text)
        self.assertIn('**Generate SDP:**', text)
        self.assertNotIn('riuscita', text)

    def test_informational_cli_returns_success_for_findings(self):
        with patch('builtins.print') as output:
            self.assertEqual(main(['--repo', str(self.repo)]), 0)
        self.assertIn('origin/pst-output assente', output.call_args.args[0])

    def test_read_only_does_not_change_git_or_workspace(self):
        before = self.git('status', '--porcelain')
        head = self.git('rev-parse', 'HEAD')
        Recap(self.repo).render()
        self.assertEqual(self.git('status', '--porcelain'), before)
        self.assertEqual(self.git('rev-parse', 'HEAD'), head)


if __name__ == '__main__':
    unittest.main()
