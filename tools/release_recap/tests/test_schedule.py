import base64
from datetime import date
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from schedule import Schedule, read_credentials, parse_date, read_rows


class ScheduleTest(unittest.TestCase):
    def test_expected_auth_and_transport_failures_are_sanitized(self):
        from google.auth.exceptions import RefreshError
        from requests.exceptions import ConnectionError
        for error in (RefreshError('private details'), ConnectionError('private details')):
            with self.subTest(error=type(error).__name__), patch('schedule.read_credentials', return_value={}), \
                    patch('google.oauth2.service_account.Credentials.from_service_account_info', side_effect=error):
                with self.assertRaises(ValueError) as caught:
                    read_rows()
                self.assertIn('Lettura Google Sheets non riuscita', str(caught.exception))
                self.assertNotIn('private details', str(caught.exception))

    def test_programming_errors_are_not_hidden(self):
        with patch('schedule.read_credentials', return_value={}), \
                patch('google.oauth2.service_account.Credentials.from_service_account_info', side_effect=RuntimeError('bug')):
            with self.assertRaisesRegex(RuntimeError, 'bug'):
                read_rows()

    def test_review_savings_are_potential_and_replace_the_warning(self):
        rows = self.rows('PIN-1 PIN-2 PIN-3', 'EX-PIN-1')
        schedule = Schedule(rows, today=date(2026, 12, 4))
        options = dict(phase='in-progress', formatted=True, category='indeterminate')
        text = schedule.summary(self.item(size=3), past_preparation=True, **options)
        self.assertIn('0,33 gg/uomo', text)
        self.assertIn('🔵 Efficienza potenziale', text)
        self.assertIn('2,67 gg/uomo in meno rispetto alla stima iniziale (−88,9%)', text)
        self.assertNotIn('🟠', text)
        self.assertNotIn('Scostamento dalla stima', text)
        self.assertIn('🟠', schedule.summary(self.item(size=3), **options))
        self.assertNotIn('🔵', schedule.summary(self.item(size=1), past_preparation=True, **options))

    def test_no_efficiency_note_for_future_filtered_or_unattributed_work(self):
        today = date(2026, 12, 3)
        rows = self.rows('PIN-1', '')
        for schedule in (Schedule(self.rows('PIN-1', 'PIN-1'), today=today),
                         Schedule(rows, today=today, end=today),
                         Schedule(rows + [['Bob Example', 'PIN-1', '']], today=today)):
            text = schedule.summary(self.item(size=5), phase='in-progress', past_preparation=True)
            self.assertNotIn('🔵', text)

    def test_review_checks_only_future_preparation_for_assigned_people(self):
        item = self.item(size=2)
        item['resources'].append({'name': 'Bob Example'})
        rows = self.rows('PIN-1', 'PIN-1 4h EX-PIN-2 4h')
        rows.extend([['Bob Example', 'PIN-1', 'EX-PIN-1'], ['Other', '', 'PIN-1']])
        options = dict(phase='in-progress', formatted=True, in_review=True, past_preparation=True)
        schedule = Schedule(rows, today=date(2026, 12, 3))
        text = schedule.summary(item, **options)
        self.assertIn('ancora 0,5 gg/uomo', text)
        self.assertIn('Alice Example deve verificare', text)
        self.assertNotIn('Bob Example', text)
        self.assertNotIn('🔵', text)
        self.assertNotIn('liberare', schedule.summary(item, ambiguous=True, **options))
        self.assertNotIn('liberare', schedule.summary(self.item(size=0), **options))
        self.assertNotIn('liberare', Schedule(rows, today=date(2026, 12, 4)).summary(item, **options))
        rows[2][-1] = 'PIN-1'
        text = Schedule(rows, today=date(2026, 12, 3)).summary(item, **options)
        self.assertIn('ancora 1,5 gg/uomo', text)
        self.assertIn('Alice Example e Bob Example devono verificare', text)

    def test_formatted_single_day_and_deadline_are_compact(self):
        schedule = Schedule(self.rows('PIN-1', ''), today=date(2026, 12, 3))
        text = schedule.summary(self.item(), formatted=True)
        self.assertIn('il **03/12**.', text)
        self.assertNotIn('03/12 al 03/12', text)
        self.assertIn('**Termine pianificato oggi.**', text)

    def test_other_people_are_only_named_in_separate_details(self):
        rows = self.rows()
        rows.append(['Bob Example', 'PIN-1', ''])
        schedule = Schedule(rows)
        self.assertNotIn('Bob Example', schedule.summary(self.item(), formatted=True))
        self.assertIn('Sono presenti allocazioni di altre persone', schedule.summary(self.item(), formatted=True))
        self.assertIn('Bob Example', ' '.join(schedule.other_details(self.item())))

    def test_dates_follow_gateboard_century_and_reject_invalid_days(self):
        self.assertEqual(parse_date('03/12/99'), date(2099, 12, 3))
        self.assertIsNone(parse_date('31/02/26'))
        self.assertIsNone(parse_date('03/12/1999'))
    def rows(self, cell1='PIN-1', cell2='PIN-1'):
        return [['Risorsa', '03/12/2026', '04/12/2026'], ['Alice Example', cell1, cell2]]

    def item(self, size=1):
        return {'id': 'PIN-1', 'size': size, 'resources': [{'name': 'Alice Example'}]}

    def test_missing_allocation_severity_and_exclusions(self):
        schedule = Schedule(self.rows('', ''))
        for phase, marker in [('planned', '🟠'), ('in-progress', '🔴')]:
            self.assertIn(marker + ' Pianificazione', schedule.summary(self.item(), phase=phase))
        for options in [dict(phase='execution'), dict(phase='in-progress', category='done'),
                        dict(phase='planned', ambiguous=True)]:
            self.assertNotIn('Pianificazione ·', schedule.summary(self.item(), **options))

    def test_threshold_is_strict_and_uses_preparation_only(self):
        schedule = Schedule(self.rows('PIN-1', 'EX-PIN-1'), today=date(2026, 12, 3))
        for size in (1, 1.25, 0):
            self.assertNotIn('🟠', schedule.summary(self.item(size), phase='in-progress'))
        for size, percent in [(2, '-50.0%'), (0.5, '+100.0%')]:
            text = schedule.summary(self.item(size), phase='planned')
            self.assertIn('🟠 Pianificazione', text)
            self.assertIn(percent, text)

    def test_chiara_seven_items_show_effort_without_variance_or_warning(self):
        cell = ' '.join(f'PIN-{i}' for i in range(1, 8))
        schedule = Schedule(self.rows(cell, ''), today=date(2026, 12, 3))
        text = schedule.summary(self.item(), formatted=True, phase='in-progress')
        self.assertIn('**0,14 gg/uomo**', text)
        self.assertNotIn('scostamento', text.lower())
        self.assertNotIn('🟠', text)
        self.assertIn('Termine pianificato oggi', text)

    def test_one_day_tolerance_only_applies_below_estimate(self):
        for size, planned, show_delta, alert in [
                (1, 0.5, False, False), (1, 1.5, True, True),
                (2, 1, True, True), (5, 4, True, False), (5, 3, True, True),
                (1, 1.2, True, False), (1, 1.201, True, True)]:
            with self.subTest(size=size, planned=planned):
                schedule = Schedule(self.rows(f'PIN-1 {planned} gg', ''), today=date(2026, 12, 3))
                text = schedule.summary(self.item(size), phase='in-progress', formatted=True)
                self.assertEqual('Scostamento dalla stima' in text, show_delta)
                self.assertEqual('🟠 Pianificazione' in text, alert)

    def test_deadline_requires_open_jira_and_complete_period(self):
        schedule = Schedule(self.rows(), today=date(2026, 12, 5))
        for status in ('new', 'indeterminate', 'done', None):
            text = schedule.summary(self.item(2), phase='in-progress', category=status)
            self.assertEqual('🔴 Avanzamento' in text, status in ('new', 'indeterminate'))
        partial = Schedule(self.rows(), end=date(2026, 12, 3), today=date(2026, 12, 5))
        text = partial.summary(self.item(2), phase='in-progress', category='new')
        self.assertNotIn('🔴', text)
        self.assertNotIn('🟠', text)

    def test_gate_conflict_only_after_validation_start(self):
        schedule = Schedule(self.rows(), today=date(2026, 12, 3))
        for gate in (None, date(2026, 12, 4), date(2026, 12, 5)):
            self.assertNotIn('🔴', schedule.summary(self.item(2), phase='planned', validation=gate))
        self.assertIn('🔴 Pianificazione', schedule.summary(self.item(2), phase='planned',
                                                           validation=date(2026, 12, 3)))
        for phase, category in [('execution', 'new'), ('in-progress', 'done')]:
            text = schedule.summary(self.item(1), phase=phase, category=category, validation=date(2026, 12, 3))
            self.assertNotIn('🔴', text)
            self.assertNotIn('🟠', text)

    def test_calendar_effort_is_compared_to_estimate_without_actuals(self):
        schedule = Schedule(self.rows(), today=date(2026, 12, 3))
        text = schedule.summary(self.item())
        self.assertIn('realizzazione dei test pianificata: 2 gg/uomo', text)
        self.assertIn('scostamento dal previsto: +1 gg/uomo', text)
        self.assertIn('termine pianificato domani', text)
        self.assertNotIn('completato', text)

    def test_execution_is_excluded_from_preparation_estimate(self):
        schedule = Schedule(self.rows('PIN-1', 'EX-PIN-1'), today=date(2026, 12, 5))
        text = schedule.summary(self.item())
        self.assertIn('realizzazione dei test pianificata: 1 gg/uomo', text)
        self.assertIn('effort pianificato coerente', text)
        self.assertIn('esecuzione pianificata: 1 gg/uomo', text)
        self.assertIn('completamento da verificare', text)

    def test_shared_cells_split_eight_hours_and_match_full_references(self):
        schedule = Schedule(self.rows('PIN-1 / PIN-10', ''), today=date(2026, 12, 1))
        self.assertEqual(sum(row[2] for row in schedule.allocations['PIN-1']), 4)
        self.assertEqual(sum(row[2] for row in schedule.allocations['PIN-10']), 4)
        self.assertNotIn('PIN-100', schedule.allocations)

    def test_chiara_shared_cell(self):
        keys = ['PN-15846', 'PN-16906', 'PN-21782', 'PN-21992', 'PN-22257']
        rows = [['Risorsa', '22/12/26', '23/12/26'], ['Chiara Tomei', '\n'.join('- ' + key for key in keys)]]
        schedule = Schedule(rows)
        for key in keys:
            item = {'id': key, 'size': 1, 'resources': [{'name': 'Chiara Tomei'}]}
            self.assertIn('0,2 gg/uomo', schedule.summary(item))

    def test_partial_absence_before_equal_shares_and_explicit_effort(self):
        schedule = Schedule(self.rows('ASSENTE(2)\nQA-1 QA-2 QA-3',
                                      'ASSENTE(2)\nPIN-1 25% EX-PN-2'))
        self.assertEqual([rows[0][2] for rows in schedule.allocations.values()], [2, 2, 2, 2, 4])
        self.assertTrue(schedule.allocations['PN-2'][0][3])
        self.assertIn('0,25 gg/uomo', schedule.summary(self.item()))
        self.assertFalse(schedule.warnings)

    def test_equal_shares_and_explicit_effort(self):
        for cell, expected in [('PIN-1 PIN-2 PIN-3', [8 / 3] * 3),
                               ('PIN-1 (2h) PIN-2 Ex-PIN-3', [2, 3, 3]),
                               ('PIN-1 25% PIN-2 0,5 gg Ex-PIN-3', [2, 4, 2])]:
            schedule = Schedule(self.rows(cell, ''))
            self.assertEqual([entries[0][2] for entries in schedule.allocations.values()], expected)

    def test_execution_only_requires_assigned_execution(self):
        for size in (None, 0):
            item = self.item(size)
            preparation = 'PIN-1' if size == 0 else ''
            schedule = Schedule(self.rows(preparation, 'Ex-PIN-1'))
            self.assertEqual(schedule.planned_start(item), date(2026, 12, 4))
            self.assertIsNone(schedule.preparation_start(item))
            text = schedule.summary(item, phase='in-progress')
            self.assertIn('esecuzione pianificata: 1 gg/uomo il 04/12/2026', text)
            self.assertNotIn('realizzazione dei test', text)
            self.assertNotIn('scostamento', text)
            rows = self.rows(preparation, '')
            rows.append(['Bob Example', 'Ex-PIN-1', 'PIN-1'])
            self.assertIn('🔴 Pianificazione · esecuzione Ex-PIN-1 assente',
                          Schedule(rows).summary(item, phase='in-progress'))

    def test_missing_estimate_preserves_assigned_preparation_with_or_without_execution(self):
        for second in ('', 'Ex-PIN-1'):
            schedule = Schedule(self.rows('PIN-1', second), today=date(2026, 12, 3))
            item = self.item(None)
            self.assertEqual(schedule.planned_start(item), date(2026, 12, 3))
            text = schedule.summary(item, phase='in-progress')
            self.assertIn('realizzazione dei test pianificata: 1 gg/uomo', text)
            self.assertIn('Il PL deve aggiungere la stima', text)
            self.assertNotIn('scostamento', text)
            self.assertNotIn('Il PL deve aggiungere la stima', schedule.summary(item, phase='in-progress', category='done'))

    def test_execution_marker_takes_precedence_for_same_reference(self):
        schedule = Schedule(self.rows('PIN-1 EX-PIN-1', ''))
        self.assertEqual(len(schedule.allocations['PIN-1']), 1)
        self.assertTrue(schedule.allocations['PIN-1'][0][3])

    def test_execution_keeps_explicit_quota_and_splits_only_the_remainder(self):
        for execution, hours in [('EX-PIN-1', 2), ('Ex-PIN-1 (3h)', 3)]:
            for cell in (f'PIN-1 (2h) {execution}', f'{execution} PIN-1 (2h)'):
                with self.subTest(cell=cell):
                    for suffix in ('', ' PIN-2'):
                        schedule = Schedule(self.rows(cell + suffix, ''))
                        self.assertEqual([row[2:] for row in schedule.allocations['PIN-1']], [(hours, True)])
                        if suffix:
                            self.assertEqual(schedule.allocations['PIN-2'][0][2], 8 - hours)

    def test_duplicate_rows_are_flagged_not_double_counted(self):
        rows = self.rows()
        rows.append(rows[1].copy())
        schedule = Schedule(rows)
        self.assertEqual(sum(row[2] for row in schedule.allocations['PIN-1']), 16)
        self.assertTrue(schedule.warnings)

    def test_date_window_and_ambiguous_work_item(self):
        schedule = Schedule(self.rows(), start=date(2026, 12, 4))
        self.assertEqual(len(schedule.allocations['PIN-1']), 1)
        self.assertIn('non attribuite', schedule.summary(self.item(), ambiguous=True))

    def test_missing_plan_is_not_zero_effort_or_completed_work(self):
        schedule = Schedule(self.rows('', ''))
        self.assertEqual(schedule.summary(self.item()), 'nessuna allocazione trovata nel periodo del foglio')

    def test_names_are_normalized_without_fuzzy_identity_matching(self):
        rows = self.rows()
        rows[1][0] = '  ÀLICE   Example '
        self.assertNotIn('assegnazioni diverse', Schedule(rows).summary(self.item()))
        rows[1][0] = 'Bob Example'
        self.assertIn('altre allocazioni, escluse dal confronto: Bob Example', Schedule(rows).summary(self.item()))

    def test_other_people_do_not_inflate_current_estimate_or_dates(self):
        rows = [['Risorsa', '30/09/26', '03/12/26', '04/12/26'],
                ['Other Person', 'PIN-1', '', 'EX-PIN-1'],
                ['Alice Example', '', 'PIN-1', 'PIN-1']]
        text = Schedule(rows, today=date(2026, 12, 3)).summary(self.item(size=2))
        self.assertIn('realizzazione dei test pianificata: 2 gg/uomo sulle risorse assegnate (03/12/2026–04/12/2026)', text)
        self.assertIn('effort pianificato coerente con la stima', text)
        self.assertNotIn('scostamento dal previsto: +1', text)
        self.assertNotIn('termine pianificato superato', text)
        self.assertIn('Other Person: 1 gg/uomo di realizzazione dei test (30/09/2026', text)
        self.assertIn('Other Person: 1 gg/uomo esecuzione (04/12/2026', text)

    def test_unassigned_resources_do_not_produce_estimate_comparison(self):
        item = self.item()
        item['resources'] = []
        text = Schedule(self.rows()).summary(item)
        self.assertIn('confronto con la stima non disponibile', text)
        self.assertIn('allocazioni nel foglio, non attribuite', text)
        self.assertNotIn('scostamento dal previsto', text)

    def test_missing_one_assigned_person_does_not_compare_partial_total(self):
        item = self.item(size=3)
        item['resources'].append({'name': 'Bob Example'})
        text = Schedule(self.rows()).summary(item)
        self.assertIn('Il confronto con la stima è incompleto', text)
        self.assertNotIn('scostamento dal previsto', text)

    def test_headerless_person_column_uses_known_names(self):
        rows = [['Team', '', '03/12/26', '04/12/26'], ['QA', 'Alice Example', 'PIN-1', '']]
        schedule = Schedule(rows, known_people=['Alice Example'])
        self.assertEqual(schedule.allocations['PIN-1'][0][0], 'Alice Example')

    def test_unrecognized_headers_and_dates_are_reported(self):
        with self.assertRaisesRegex(ValueError, 'date riconoscibili'):
            Schedule([['not a date']])
        with self.assertRaisesRegex(ValueError, 'Colonna persone'):
            Schedule([['', '03/12/26', '04/12/26'], ['Alice', 'PIN-1', '']])

    def test_gateboard_credential_format_is_read_without_exposing_key(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'drive.env'
            account = {'type': 'service_account', 'token_uri': 'https://oauth2.googleapis.com/token',
                       'client_email': 'reader@example.invalid', 'private_key': 'test-only'}
            path.write_text('GOOGLE_SERVICE_ACCOUNT_JSON_BASE64=' + base64.b64encode(json.dumps(account).encode()).decode())
            self.assertEqual(read_credentials(path)['client_email'], 'reader@example.invalid')
            path.write_text('invalid-test-only-secret')
            with self.assertRaises(ValueError) as caught:
                read_credentials(path)
            self.assertNotIn('invalid-test-only-secret', str(caught.exception))
