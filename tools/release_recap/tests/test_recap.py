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
        self.assertIn('Pianificate con avvio futuro, fuori dal recap: **2**.', pl)
        self.assertIn('Nel recap di oggi: **4** (2 nella sezione degli assegnatari e 2 da pianificare).', pl)
        self.assertIn('**Solo esecuzione: 3 su 7**', pl)
        self.assertIn('QA-1 · PN-1', main)
        self.assertIn('QA-2 · PN-2', main)
        self.assertIn('solo esecuzione', main)
        self.assertNotIn('il calendario non prevede la realizzazione dei test', main)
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

    def started_recap(self, first='02/12/26', next_day=''):
        from datetime import date
        from schedule import Schedule
        schedule = Schedule([['Risorsa', first, '04/12/26'], ['Alice Example', 'PIN-1', next_day]], today=date(2026, 12, 3))
        return Recap(self.repo, schedule=schedule), {'id': 'PIN-1', 'size': 1, 'qa_epic': 'QA-123', 'resources': [{'name': 'Alice Example'}]}

    def test_reused_branch_reports_latest_merge_across_pages(self):
        recap, _ = self.started_recap()
        branch = 'feature/QA-123'
        head = {'ref': branch, 'repo': {'full_name': 'pagopa/qe_suit'}}
        first = dict(head=head, merged_at='2026-12-20T10:00:00Z', html_url='old')
        latest = dict(first, merged_at='2026-12-22T23:30:00Z', html_url='latest')
        newer = dict(first, merged_at='2026-12-24T10:00:00Z')
        pages = [[first], [latest, dict(first, merged_at=None),
                           dict(newer, head=dict(head, ref='feature/QA-999')),
                           dict(newer, head=dict(head, repo={'full_name': 'fork/qe_suit'}))]]
        with patch('recap.run', return_value=json.dumps(pages)) as run:
            for _ in range(2):
                self.assertEqual(recap.merged_status('qe_suit', branch),
                                 'PR integrata su `develop` il 23/12/2026. [Leggi PR](latest)')
            run.assert_called_once()
            self.assertEqual(run.call_args.args[:4], ('gh', 'api', '--paginate', '--slurp'))
            self.assertIn('head=pagopa%3Afeature%2FQA-123', run.call_args.args[-1])

    def test_empty_and_malformed_pages_are_distinct(self):
        for result, expected in [([[]], 'PR non presente'), ([], 'NON DISPONIBILE'), ([{}], 'NON DISPONIBILE'),
                                 ([[{'head': None}]], 'NON DISPONIBILE')]:
            recap, _ = self.started_recap()
            with patch('recap.run', return_value=json.dumps(result)):
                self.assertIn(expected, recap.merged_status('qe_suit', 'feature/QA-123'))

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

    def test_repository_mismatch_is_visible_twice_but_counted_once(self):
        from slack_payload import release_threads
        for category in ('done', 'indeterminate'):
            recap, item = self.started_recap(first='03/12/26')
            recap.github = True
            item.update(repo='qe_suit', branch='feature/QA-123')
            recap.jira_statuses['QA-123'] = {'name': 'Jira', 'category': category}
            release = {'status': 'in-progress', 'version': '1', 'work-items': [item]}
            url = 'https://github.com/pagopa/pn-b2b-client/pull/1449'
            proof = recap.merged_label({'html_url': url, 'merged_at': '2026-12-17T17:34:39Z'})
            opened = f'PR in Draft. [Leggi PR]({url})'
            with (patch.object(recap, 'branch_status', return_value='ATTENZIONE: branch assente'),
                  patch.object(recap, 'pst_summary', return_value='PST non disponibile'),
                  patch.object(recap, 'pr_status', side_effect=['PR non presente',
                               'PR non presente' if category == 'done' else opened]),
                  patch.object(recap, 'merged_status', side_effect=['PR non presente', proof])):
                report = '\n'.join(recap.release_lines('interop', Path('1.yaml'), release))
            detail, pl = report.split('**Principal Lead · Riepilogo release**')
            for section in (detail, pl):
                self.assertIn('qe_suit', section)
                self.assertIn('pn-b2b-client', section)
                self.assertIn(proof if category == 'done' else opened, section)
                self.assertNotIn('PR non presente', section)
            if category == 'done':
                self.assertIn('17/12/2026', report)
                self.assertNotIn('PST non disponibile', report)
            thread, = release_threads(report)
            progress = int(category == 'indeterminate')
            self.assertIn(f'Warning: **{1 + progress}**', thread['root'])
            self.assertIn('Repository da verificare nel manifest: **1**', thread['root'])
            self.assertIn(f'Avvisi di avanzamento: **{progress}**', thread['root'])

    def test_repository_check_requires_reliable_evidence(self):
        recap, item = self.started_recap()
        recap.github = True
        item['repo'] = 'qe_suit'
        def check():
            return recap.repository_mismatch(item, 'QA-123', 'feature/QA-123', ('qe_suit',))
        with (patch.object(recap, 'branch_status', return_value='ATTENZIONE: branch assente'),
              patch.object(recap, 'pr_status', return_value='PR non presente'),
              patch.object(recap, 'merged_status', return_value='NON DISPONIBILE: GitHub') as merged):
            self.assertIsNone(check())
            merged.assert_called_once_with('qe_suit', 'feature/QA-123')
            merged.return_value = 'PR non presente'
            self.assertIsNone(check())
            self.assertIsNone(recap.repository_mismatch(item, 'QA-123', 'feature/QA-1234', ('qe_suit',)))
            self.assertIsNone(recap.repository_mismatch(item, 'QA-123', 'feature/QA-123',
                                                        ('qe_suit', 'pn-b2b-client')))
            self.assertEqual(merged.call_count, 3)

    def test_done_checks_merge_in_declared_repository(self):
        recap, item = self.started_recap()
        recap.github = True
        item['repo'] = 'qe_suit'
        recap.jira_statuses['QA-123'] = {'name': 'Completata', 'category': 'done'}
        with (patch.object(recap, 'branch_status', return_value='ATTENZIONE: branch assente'),
              patch.object(recap, 'pr_status', return_value='PR non presente'),
              patch.object(recap, 'pst_summary', return_value='PST non disponibile'),
              patch.object(recap, 'merged_status', return_value='PR integrata') as merged):
            report = '\n'.join(recap.release_lines('interop', Path('1.yaml'),
                             {'status': 'in-progress', 'work-items': [item]}))
        self.assertIn('PR integrata', report)
        self.assertNotIn('Repository da verificare', report)
        self.assertNotIn('non trovato', report)
        self.assertTrue(all(call.args[0] == 'qe_suit' for call in merged.call_args_list))

    def test_missing_pst_diagnoses_draft_once(self):
        from slack_payload import release_threads
        recap, item = self.started_recap()
        recap.github = True
        item['repo'] = 'pn-b2b-client'
        self.git('update-ref', 'refs/remotes/origin/develop', 'HEAD')
        self.git('switch', 'feature/QA-123')
        (self.repo / 'template.feature').write_text(
            'Feature: test\n' + '@manual @work-item:/QA-123\nScenario: test\n Given x\n' * 2)
        self.git('add', 'template.feature')
        self.git('commit', '-qm', 'draft')
        pr = dict(isDraft=True, url='https://example.org/1', headRefOid=self.git('rev-parse', 'HEAD').strip())
        recap.pr_indexes['pn-b2b-client'] = ({'feature/QA-123': [pr]}, False, None)
        release = {'status': 'in-progress', 'version': '1', 'work-items': [item]}
        with (patch.object(recap, 'pst_summary', return_value='PST non disponibile'),
              patch.object(recap, 'pst_presence', return_value=False)):
            report = '\n'.join(recap.release_lines('interop', Path('1.yaml'), release))
        self.assertIn('PR in Draft', report)
        self.assertIn('`template.feature` · 2 scenari. Sostituisci `@work-item:/QA-123` con `@work-item:QA-123`', report)
        self.assertEqual(report.count('PST non disponibile'), 1)
        offline = Recap(self.repo, github=True)
        offline.pr_indexes = recap.pr_indexes
        offline.branch_activity = None
        with patch.object(offline, 'pst_summary', return_value='PST non disponibile'):
            text = '\n'.join(offline.release_lines('interop', Path('1.yaml'), release))
        self.assertIn('Avvisi di avanzamento su GitHub: **1**', release_threads(text)[0]['root'])
        self.assertIn('Criticità: **1**', release_threads(report)[0]['root'])

    def test_tag_diagnosis_respects_inheritance_and_changed_lines(self):
        from pst_diagnostics import tag_errors
        source = 'Feature: test\n@manual\nScenario: x\n Given x\n'
        self.assertFalse(tag_errors('@work-item:QA-123\n' + source, [range(1, 6)], 'QA-123'))
        self.assertFalse(tag_errors(source, [range(4, 5)], 'QA-123'))
        self.assertEqual(sum(tag_errors(source, [range(1, 5)], 'QA-123').values()), 1)
        other = source.replace('@manual', '@manual @work-item:/QA-1234')
        self.assertFalse(tag_errors(other, [range(1, 5)], 'QA-123'))

    def test_review_with_only_future_work_remains_visible_and_counts_once(self):
        from slack_payload import release_threads
        recap, item = self.started_recap(first='02/12/26', next_day='PIN-1')
        schedule = recap.calendar('interop')[0]
        schedule.allocations['PIN-1'] = [row for row in schedule.allocations['PIN-1'] if row[1] > schedule.today]
        recap.jira_statuses['QA-123'] = dict(name='Pronto per la revisione', category='indeterminate')
        release = {'status': 'in-progress', 'version': '1', 'work-items': [item]}
        report = '\n'.join(recap.release_lines('interop', Path('1.yaml'), release))
        self.assertIn('Alice Example deve verificare', report)
        self.assertIn('Pianificate con avvio futuro, fuori dal recap: **0**', report)
        self.assertIn('Nel recap di oggi: **1**', report)
        self.assertIn('Avvisi di pianificazione: **1**', release_threads(report)[0]['root'])
        recap.jira_statuses['QA-123']['name'] = 'Da completare'
        report = '\n'.join(recap.release_lines('interop', Path('1.yaml'), release))
        self.assertIn('Pianificate con avvio futuro, fuori dal recap: **1**', report)

    def test_review_and_execution_do_not_imply_late_preparation(self):
        for state, draft, decision, expected in [
            ('Pronto per la revisione', True, None, 'Ready for review'),
            ('Pronta per la revisione', False, 'CHANGES_REQUESTED', 'ripianificare'),
            ('READY FOR REVIEW', False, 'REVIEW_REQUIRED', None),
            ('READY FOR EXECUTION', False, 'APPROVED', None),
            ('IN EXECUTION', False, 'APPROVED', None),
            ('In corso', True, None, 'superato con QE Epic aperta'),
        ]:
            with self.subTest(state=state):
                recap, item = self.started_recap()
                item['repo'] = 'pn-b2b-client'
                recap.github = True
                recap.jira_statuses['QA-123'] = dict(name=state, category='indeterminate')
                pr = dict(isDraft=draft, reviewDecision=decision, url='https://example.org/1')
                recap.pr_indexes['pn-b2b-client'] = ({'feature/QA-123': [pr]}, False, None)
                release = {'status': 'in-progress', 'version': '1', 'work-items': [item]}
                with (patch.object(recap, 'pst_status', return_value='[PST disponibile](https://example.org/pst)'),
                      patch.object(recap, 'pst_presence', return_value=True)):
                    report = '\n'.join(recap.release_lines('interop', Path('1.yaml'), release))
                self.assertIn('[Leggi PR]', report)
                self.assertIn('[Leggi PST]', report)
                self.assertIn('02/12', report)
                self.assertEqual('superato' in report, state == 'In corso')
                self.assertEqual(report.count('Avanzamento ·'), int(expected is not None))
                if expected:
                    self.assertIn(expected, report)

    def test_missing_repo_uses_actual_branch_for_daily_check(self):
        from branch_activity import CREATED_ONLY
        from slack_payload import release_threads
        recap, item = self.started_recap(first='03/12/26')
        recap.github = True
        recap.jira_statuses['QA-123'] = {'name': 'In corso', 'category': 'indeterminate'}
        release = {'status': 'in-progress', 'version': '1', 'work-items': [item]}
        with (patch.object(recap, 'branch_activity') as activity,
              patch.object(recap, 'branch_status', side_effect=lambda name, branch:
                           'Presente' if name == 'qe_suit' else 'ATTENZIONE: branch assente'),
              patch.object(recap, 'pr_status', return_value='PR non presente'),
              patch.object(recap, 'merged_status', return_value='PR non presente')):
            activity.summarize.return_value = CREATED_ONLY
            report = '\n'.join(recap.release_lines('interop', Path('1.yaml'), release))
            activity.summarize.assert_called_once_with('qe_suit', 'feature/QA-123')
        self.assertIn('Repository non specificato', report)
        self.assertIn('repo: qe_suit', report)
        self.assertIn('deve pubblicare le modifiche locali', report)
        self.assertNotIn('non trovato in', report)
        thread, = release_threads(report)
        self.assertIn('Warning: **2**', thread['root'])
        self.assertIn('Avvisi di avanzamento: **1**', thread['root'])

    def test_deadline_uses_jira_category_and_distinguishes_pst_from_push(self):
        from branch_activity import NO_PUSH
        for state, category, has_pst, expected in (
                ('Open', 'new', False, '🔴'),
                ('Doing', 'indeterminate', False, '🔴'),
                ('Da completare', 'new', True, '🟠'),
                ('Open', 'new', True, '🟠'),
                ('Ready for review', 'indeterminate', False, None),
                ('IN EXECUTION', 'indeterminate', False, None),
                ('Unknown', None, False, None)):
            with self.subTest(state=state, has_pst=has_pst):
                recap, item = self.started_recap('03/12/26')
                recap.github = True
                item['repo'] = 'pn-b2b-client'
                recap.jira_statuses['QA-123'] = dict(name=state, category=category)
                pst = 'PST disponibile. [Leggi PST](https://example.org)' if has_pst else 'PST non disponibile'
                with (patch.object(recap, 'branch_activity') as activity,
                      patch.object(recap, 'pr_status', return_value='PR non presente'),
                      patch.object(recap, 'merged_status', return_value='PR non presente'),
                      patch.object(recap, 'pst_summary', return_value=pst)):
                    activity.summarize.return_value = NO_PUSH
                    report = '\n'.join(recap.release_lines('send', Path('1.yaml'),
                                         {'status': 'in-progress', 'version': '1', 'work-items': [item]}))
                self.assertEqual(report.count('Avanzamento ·'), int(bool(expected)))
                if expected:
                    self.assertIn(f'{expected} Avanzamento · La realizzazione dei test', report)
                if has_pst:
                    self.assertIn('il PST è disponibile', report)
                    self.assertNotIn('GitHub mostra attività', report)
                    self.assertIn(NO_PUSH, report)

    def test_deadline_today_distinguishes_missing_evidence_from_unavailable_data(self):
        from branch_activity import NO_PUSH, UNAVAILABLE
        from slack_payload import release_threads
        for category, activity_text, pr, pst, expected in (
                ('new', NO_PUSH, 'PR non presente', 'PST non disponibile', '🔴'),
                ('indeterminate', NO_PUSH, 'PR non presente', 'PST non disponibile', '🔴'),
                ('new', UNAVAILABLE, 'PR non presente', 'PST non disponibile', None),
                ('new', NO_PUSH, 'NON DISPONIBILE', 'PST non disponibile', None),
                ('new', NO_PUSH, 'PR non presente', 'NON DISPONIBILE', None),
                ('new', NO_PUSH, 'PR in Draft. [Leggi PR](https://example.org)', 'PST non disponibile', '🟠'),
                ('indeterminate', NO_PUSH, 'PR in Draft. [Leggi PR](https://example.org)', 'PST non disponibile', '🟠'),
                ('indeterminate', NO_PUSH, 'PR non presente', 'PST disponibile. [Leggi PST](https://example.org)', '🟠'),
                ('new', 'Push oggi · 2 commit di giorni precedenti · +0 / −0 righe oggi',
                 'PR non presente', 'PST non disponibile', '🟠'),
                ('new', 'Push oggi · 1 commit di oggi, 1 precedente · Gherkin oggi sì',
                 'PR non presente', 'PST non disponibile', '🟠'),
                ('new', 'Push oggi · dettaglio dei commit non verificabile',
                 'PR non presente', 'PST non disponibile', None),
                ('new', 'Push oggi · 1 commit di oggi', 'PR non presente', 'PST non disponibile', '🟠'),
                ('indeterminate', 'Push oggi · 1 commit di oggi', 'PR non presente', 'PST non disponibile', '🟠')):
            with self.subTest(category=category, activity=activity_text, pr=pr, pst=pst):
                recap, item = self.started_recap('03/12/26')
                recap.github = True
                item['repo'] = 'pn-b2b-client'
                recap.pr_indexes['pn-b2b-client'] = ({}, False, None)
                state = 'Da completare' if category == 'new' else 'In corso'
                recap.jira_statuses['QA-123'] = dict(name=state, category=category)
                with (patch.object(recap, 'branch_activity') as activity,
                      patch.object(recap, 'pr_status', return_value=pr),
                      patch.object(recap, 'merged_status', return_value='PR non presente'),
                      patch.object(recap, 'pst_summary', return_value=pst)):
                    activity.summarize.return_value = activity_text
                    report = '\n'.join(recap.release_lines('send', Path('1.yaml'),
                                         {'status': 'in-progress', 'version': '1', 'work-items': [item]}))
                self.assertEqual(report.count('Avanzamento ·'), int(bool(expected)))
                if expected:
                    self.assertIn(f'{expected} Avanzamento · La realizzazione dei test', report)
                if 'commit di giorni precedenti' in activity_text:
                    self.assertIn('oggi GitHub ha ricevuto commit creati nei giorni precedenti', report)
                    self.assertNotIn('commit creati oggi', report)
                if category == 'new' and 'commit di oggi' in activity_text:
                    self.assertIn('GitHub mostra commit creati oggi', report)
                if expected == '🟠' and category == 'indeterminate':
                    self.assertIn('verificare il completamento e aggiornare Jira', report)
                    self.assertNotIn('deve pubblicare le modifiche locali', report)
                    if activity_text == NO_PUSH:
                        self.assertIn(NO_PUSH, report)
                if expected == '🔴':
                    self.assertIn('Il PL deve verificare eventuali impedimenti', report)
                    self.assertIn('Criticità: **1**', release_threads(report)[0]['root'])

    def test_daily_warning_requires_all_repositories_to_be_verified(self):
        from branch_activity import NO_PUSH, UNAVAILABLE
        for second, warn in ((NO_PUSH, True), (UNAVAILABLE, False), ('Push oggi · 1 commit di oggi', False)):
            recap, item = self.started_recap(first='03/12/26')
            recap.github = True
            item['repos'] = ['pn-b2b-client', 'qe_suit']
            recap.jira_statuses['QA-123'] = {'name': 'In corso', 'category': 'indeterminate'}
            with (patch.object(recap, 'branch_activity') as activity,
                  patch.object(recap, 'branch_status', return_value='Presente'),
                  patch.object(recap, 'pr_status', return_value='PR in Draft')):
                activity.summarize.side_effect = [NO_PUSH, second]
                report = '\n'.join(recap.release_lines('interop', Path('1.yaml'),
                                 {'status': 'in-progress', 'work-items': [item]}))
            self.assertEqual(report.count('deve pubblicare le modifiche locali'), int(warn))

    def test_daily_warning_only_for_verified_absence_on_a_planned_day(self):
        from branch_activity import NO_PUSH, MERGE_ONLY, UNAVAILABLE
        for first, category, activity_text, expected in (
                ('03/12/26', 'indeterminate', NO_PUSH, True),
                ('03/12/26', 'indeterminate', MERGE_ONLY, True),
                ('03/12/26', 'indeterminate', UNAVAILABLE, False),
                ('03/12/26', 'indeterminate', 'Push oggi · 1 commit di giorni precedenti', False),
                ('03/12/26', 'new', NO_PUSH, False),
                ('03/12/26', 'done', NO_PUSH, False),
                ('02/12/26', 'indeterminate', NO_PUSH, False)):
            with self.subTest(first=first, category=category, activity=activity_text):
                # Keep the daily push reminder independent of the deadline alert.
                recap, item = self.started_recap(first, next_day='PIN-1')
                recap.github = True
                recap.jira_statuses['QA-123'] = {'name': 'Jira', 'category': category}
                with (patch.object(recap, 'branch_activity') as activity,
                      patch.object(recap, 'pr_status', return_value='PR in Draft. [Leggi PR](https://example.com)')):
                    activity.summarize.return_value = activity_text
                    report = '\n'.join(recap.release_lines('interop', Path('1.yaml'),
                                     {'status': 'in-progress', 'work-items': [item]}))
                self.assertEqual('deve pubblicare le modifiche locali' in report, expected)
                self.assertEqual('PR ancora aperta' in report, category == 'done')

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
        self.assertIn('il calendario prevedeva l’avvio il 02/12 (un giorno fa)', warning)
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
        self.assertNotIn('realizzazione dei test pianificata: 2', text)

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
                         'Alice Example (TA), Bob Example (TM) · effort previsto: 2,5 gg/uomo')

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
        self.git('branch', 'feature/custom-title')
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

    def test_generation_diagnostic_cannot_add_slack_links_or_mentions(self):
        from slack_payload import payload
        recap = Recap(self.repo)
        recap.generation_issues['QA-123'] = {
            'stage': 'Validazione Xray', 'run': '42',
            'message': ('Login.feature [LOGIN_01] @manual @work-item:QA-123 (Given)\n'
                        '[reset](https://example.invalid/path) HTTP://example.invalid '
                        'www.example.invalid <@U123> <!channel> @here @everyone '
                        '`[nested]([https://example.invalid](https://example.invalid))'),
        }
        result = payload(recap.generation_alert('QA-123'), 'C12345678')
        trusted = '<https://github.com/pagopa/pn-b2b-client/actions/runs/42|Dettagli run>'
        for text in (result['text'], result['blocks'][0]['text']['text']):
            self.assertIn('Login.feature [LOGIN_01] @manual @work-item:QA-123 (Given)', text)
            self.assertIn(trusted, text)
            self.assertEqual(text.count('<'), 1)
            for unwanted in ('example.invalid', '@U123', '@here', '@everyone', '@channel'):
                self.assertNotIn(unwanted, text)

    def test_trace_only_has_own_counter_and_safe_diagnostic(self):
        from slack_payload import release_threads, slack_text
        self.output()
        self.git('switch', '-q', 'output')
        row = dict(path='file.feature', scenario='[CASE_A] [reset](https://example.invalid)',
                   reason='missing', manual=False, repository='qe_suit', branch='feature/QA-123')
        (self.repo / 'generation-issues.json').write_text(json.dumps({
            'QA-123': {'run': '42', 'trace': [row]}}))
        self.git('add', 'generation-issues.json')
        self.git('commit', '-qm', 'trace')
        self.git('update-ref', 'refs/remotes/origin/pst-output', 'HEAD')
        self.git('switch', '-q', 'develop')
        recap = Recap(self.repo)
        text = recap.render()
        thread, = release_threads(text)
        self.assertIn('🟠 Tracciabilità · **1** scenario su **1** Epic', thread['root'])
        self.assertNotIn('Anomalie PST', text)
        self.assertNotIn('example.invalid', slack_text(text))
        self.assertIn('file.feature · [CASE_A]', text)
        self.assertIn('actions/runs/42', text)
        self.assertEqual(text.count('CASE_A'), 1)
        recap.trace_issues['QA-123']['trace'][0]['reason'] = 'malformed'
        self.assertIn('🔴 Tracciabilità', recap.render())

    def test_pst_conflicts_and_missing_tag_in_slack_thread(self):
        from slack_payload import release_threads
        recap = Recap(self.repo)
        row = dict(path='creazione-comunicazione-bonaria.feature', scenario='[COMBO] Creazione',
                   reason='missing', manual=False, repository='qe_suit', branch='feature/QA-123')
        issue = dict(run='42', stage='PST', trace=[row], message=(
            'creazione-comunicazione-bonaria.feature · Versioni discordanti. '
            'Verifica gli ID PN_CAMPAIGN_CLOSE, PN_CAMPAIGN_UPDATE_OPEN'))
        recap.generation_issues['QA-123'] = recap.trace_issues['QA-123'] = issue
        thread, = release_threads(recap.render())
        reply = '\n'.join(thread['replies'])
        self.assertIn('Anomalie PST · **1** Epic', thread['root'])
        self.assertIn('🟠 Tracciabilità · **1** scenario', thread['root'])
        self.assertIn('Generazione PST bloccata per questa Epic', reply)
        self.assertIn('Lo stesso ID compare con contenuti diversi.', reply)
        self.assertIn('ID da verificare · `PN_CAMPAIGN_CLOSE, PN_CAMPAIGN_UPDATE_OPEN`', reply)
        self.assertIn('assegnare un ID univoco', reply)
        self.assertIn('Aggiungere il tag', reply)
        self.assertIn('`@work-item:QA-123`', reply)
        self.assertEqual(reply.count('actions/runs/42'), 1)

    def test_pst_conflicts_accept_ids_with_spaces_and_punctuation(self):
        from slack_payload import slack_text
        recap = Recap(self.repo)
        recap.generation_issues['QA-123'] = {
            'stage': 'PST', 'run': '42',
            'message': 'Versioni discordanti. Verifica gli ID LOGIN happy path, Login (A/B): 02',
        }
        text = slack_text(recap.generation_alert('QA-123'))
        self.assertIn('ID da verificare · `LOGIN happy path, Login (A/B): 02`', text)
        self.assertIn('assegnare un ID univoco', text)

    def test_pst_conflict_does_not_infer_id_boundaries_or_cause(self):
        recap = Recap(self.repo)
        for identifier in ('LOGIN', 'LOGIN, happy path'):
            with self.subTest(identifier=identifier):
                recap.generation_issues['QA-123'] = {
                    'stage': 'PST', 'run': '42',
                    'message': f'Versioni discordanti. Verifica gli ID {identifier}',
                }
                text = recap.generation_alert('QA-123')
                self.assertIn(f'ID da verificare · `{identifier}`', text)
                self.assertIn('Lo stesso ID compare con contenuti diversi.', text)
                self.assertIn('Se si tratta dello stesso scenario', text)
                self.assertNotIn('ID scenario duplicati', text)

    def test_pst_conflicts_never_present_sanitized_or_truncated_ids_as_exact(self):
        from slack_payload import slack_text
        recap = Recap(self.repo)
        prefix = 'Versioni discordanti. Verifica gli ID '
        for identifier in ('LOGIN#1', 'LOGIN  happy path', '@here https://example.invalid',
                           'X' * (500 - len(prefix))):
            with self.subTest(identifier=identifier):
                recap.generation_issues['QA-123'] = {
                    'stage': 'PST', 'run': '42', 'message': prefix + identifier,
                }
                text = slack_text(recap.generation_alert('QA-123'))
                self.assertIn('Consultare i dettagli della run', text)
                self.assertIn('actions/runs/42', text)
                for unwanted in ('ID da verificare', 'LOGIN 1', 'LOGIN happy path', '@here', 'example.invalid'):
                    self.assertNotIn(unwanted, text)

    def test_manual_malformed_tag_blocks_xray_for_one_epic(self):
        from slack_payload import release_threads
        recap = Recap(self.repo)
        row = dict(path='recapiti.feature', scenario='[VERIFICA_RECAPITI_1] Verifica recapiti',
                   reason='malformed', manual=True, repository='qe_suit', branch='feature/QA-123')
        issue = dict(run='43', stage='Validazione Xray', trace=[row],
                     message='Verifica i tag @work-item degli scenari manuali')
        recap.generation_issues['QA-123'] = recap.trace_issues['QA-123'] = issue
        thread, = release_threads(recap.render())
        reply = '\n'.join(thread['replies'])
        self.assertIn('Anomalie Xray · **1** Epic', thread['root'])
        self.assertIn('🔴 Tracciabilità · **1** scenario', thread['root'])
        self.assertIn('Sincronizzazione Xray bloccata per questa Epic', reply)
        self.assertIn('Il tag @work-item non rispetta il formato previsto', reply)
        self.assertIn('Correggere il tag', reply)
        self.assertIn('`@work-item:QA-123`', reply)
        self.assertEqual(reply.count('actions/runs/43'), 1)

    def test_generation_alert_in_thread_and_summary(self):
        from slack_payload import release_threads
        self.output()
        self.git('switch', '-q', 'output')
        (self.repo / 'generation-issues.json').write_text(json.dumps({
            'QA-123': {'run': '42', 'stage': 'PST', 'message': 'Duplicate ID CASE_A'},
            'QA-999': {'run': '43', 'stage': 'Xray', 'message': 'other release'}}))
        self.git('add', 'generation-issues.json')
        self.git('commit', '-qm', 'diagnostics')
        self.git('update-ref', 'refs/remotes/origin/pst-output', 'HEAD')
        self.git('switch', '-q', 'develop')
        text = Recap(self.repo).render()
        thread, = release_threads(text)
        self.assertIn('Anomalie PST · **1** Epic', thread['root'])
        self.assertIn('Generazione · PST non aggiornato**', text)
        self.assertNotIn('Xray sospeso', text)
        recap = Recap(self.repo)
        recap.generation_issues['QA-123']['stage'] = 'Validazione Xray'
        xray = recap.render()
        self.assertIn('Anomalie Xray · **1** Epic', xray)
        self.assertIn('Validazione Xray fallita', xray)
        self.assertIn('PST precedente', text)
        self.assertIn('actions/runs/42', text)
        self.assertEqual(text.count('Duplicate ID CASE_A'), 1)
        self.assertNotIn('other release', text)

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
        self.assertIn('[Leggi PST]', text)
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

    def test_duplicate_status_warns_without_polluting_schedule_or_other_releases(self):
        path = self.repo / 'releases/interop/broken.yml'
        path.write_text('release:\n  status: draft\n  status: in-progress\n'
                        '  work-items:\n    - id: PIN-1\n      qa_epic: QA-999\n')
        recap = Recap(self.repo, load_calendar=lambda product: (None, None, None))
        text = recap.render()
        self.assertIn('releases/interop/broken.yml', text)
        self.assertIn('Chiave YAML duplicata: status', text)
        self.assertIn('QA-123', text)
        self.assertNotIn('QA-999', text)
        self.assertEqual(recap.schedule_counts['interop', 'PIN-1'], 1)

    def test_zero_and_padded_keys_survive_reporting(self):
        from contributor_activity import branch_epic
        from jira_status import read_statuses, read_issue_statuses
        import os
        path = self.manifest()
        path.write_text(path.read_text().replace('PIN-1', 'PIN-001').replace('QA-123', 'QA-0002'))
        text = Recap(self.repo).render()
        self.assertIn('QA-0002', text)
        self.assertIn('PIN-001', text)
        self.assertNotIn('QA Epic da definire', text)
        self.assertEqual(branch_epic('qe_suit', 'feature/QA-0002', {}), 'QA-0002')
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(read_statuses(['QA-0002', 'QA-0', 'PN-0']), {'QA-0002': None, 'QA-0': None})
            self.assertEqual(read_issue_statuses(['PN-0', 'PIN-001']), {'PN-0': None, 'PIN-001': None})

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
            self.assertIn('PR approvata. [Leggi PR]', recap.pr_status('qe_suit', 'feature/QA-123'))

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
