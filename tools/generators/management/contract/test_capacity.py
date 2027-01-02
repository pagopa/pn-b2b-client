"""Capacity generation from a synthetic worksheet. No network or user credentials."""
from datetime import datetime
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools.generators.management import generate as cli
from tools.generators.management.capacity import generate, manifest_index, validate, window, ROME
from tools.generators.management.drive import ACCOUNT


NOW = datetime(2027, 1, 15, 23, tzinfo=ROME)
ROWS = [['Risorsa', '01/01/27', '04/01/27', '05/01/27', '09/01/27'],
        ['Ada Test', 'PN-1', 'ASSENTE(2)\nEX-QA-1\nPIN-2', 'Nota riservata', 'ASSENTE'],
        ['Luca Test']]


class GenerationTest(unittest.TestCase):
    def setUp(self):
        self.enterContext(redirect_stdout(StringIO()))
        root = Path(self.enterContext(TemporaryDirectory()))
        for folder, key in [('send', 'PN-1'), ('interop', 'PIN-2')]:
            (root / folder).mkdir()
            item = dict(id=key, qa_epic=key.replace('PIN-', 'QA-').replace('PN-', 'QA-'),
                        strategies=['TA VERTICALE', 'TM VERTICALE'] if folder == 'send' else ['NRT TM STANDARD'],
                        resources=[dict(name='ADA TEST', role='TA')])
            release = dict(version='v1', status='closed')
            release['work-items'] = [item]
            (root / folder / 'v1.yaml').write_text(json.dumps(dict(release=release)))
        self.index = manifest_index(root)
        self.data = generate(ROWS, self.index, '123', NOW)

    def test_calendar(self):
        validate(self.data)
        self.assertEqual(len(self.data['calendar']), 180)
        self.assertEqual(len(self.data['coverage']['missing_dates']), 86)
        days = {r['date']: r for r in self.data['calendar'] if r['contributor_id'] == 'ada test'}
        self.assertIsNone(days['2027-01-02']['available_hours'])
        self.assertEqual(days['2027-01-01']['day_type'], 'NATIONAL_HOLIDAY')
        self.assertEqual(days['2027-01-09']['day_type'], 'WEEKEND')
        self.assertEqual(days['2027-01-05']['allocations'][0]['phase'], 'OTHER')
        self.assertNotIn('Nota riservata', json.dumps(self.data))
        self.assertEqual(self.data['warnings'][0]['code'], 'NON_WORKING_DAY_ALLOCATION')
        self.assertEqual(self.data['warnings'][0]['work_item'], 'PN-1')
        self.assertEqual(len(self.data['warnings']), 1)
        self.assertEqual(days['2027-01-04']['absence_hours'], 2)
        self.assertEqual(days['2027-01-04']['allocations'], [
            dict(work_item='QA-1', phase='EXECUTION', strategy='TA VERTICALE', hours=3),
            dict(work_item='PIN-2', phase='PREPARATION', strategy='NRT TM STANDARD', hours=3)])
        self.assertEqual(self.data['work_items']['QA-1']['product'], 'SEND')

    def test_unknown_ambiguous_and_mixed(self):
        item, roles = self.index['PN-1'][0]
        self.index['PN-1'].append((dict(item, release='v2'), roles))
        rows = [ROWS[0], ['Luca Test', '', 'EX-PN-1 QA-1 PN-99']]
        data = generate(rows, self.index, '124', NOW)
        validate(data)
        self.assertEqual({w['code'] for w in data['warnings']}, {'AMBIGUOUS_RELEASE', 'UNMAPPED_WORK_ITEM'})
        self.assertIsNone(data['work_items']['PN-1']['release'])
        self.assertEqual(data['work_items']['PN-99']['product'], 'SEND')
        entries = next(d['allocations'] for d in data['calendar'] if d['allocations'])
        self.assertEqual([x['strategy'] for x in entries], ['MIXED', 'MIXED', 'UNKNOWN'])
        self.assertEqual(sum(x['hours'] for x in entries), 8)

    def test_boundary_and_leap_year(self):
        dates = window(datetime(2028, 2, 29).date())
        self.assertEqual((dates[0].isoformat(), dates[-1].isoformat()), ('2028-01-01', '2028-03-31'))
        data = generate(ROWS, self.index, '123', datetime.fromisoformat('2026-12-31T23:45:00+00:00'))
        self.assertEqual(data['coverage']['requested_from'], '2026-12-01')
        self.assertEqual(data['coverage']['requested_to'], '2027-02-28')

    def test_reject_incomplete_calendar_and_no_coverage(self):
        self.data['calendar'].pop()
        self.assertRaises(ValueError, validate, self.data)
        self.assertRaises(ValueError, generate, ROWS, self.index, '123', NOW.replace(year=2028))
        self.assertRaises(ValueError, generate, ROWS[:1], self.index, '123', NOW)

    def test_manual_defaults_to_no_write(self):
        with patch.object(cli, 'read_credentials', return_value={'client_email': ACCOUNT}), \
                patch.object(cli, 'read_rows', return_value=ROWS) as read, \
                patch.object(cli, 'manifest_index', return_value=self.index), \
                patch.object(cli, 'generate', return_value=self.data), \
                patch.object(cli, 'publish_data') as publish, patch.dict('os.environ', {}, clear=True):
            cli.main()
            read.assert_called_once_with()
            self.assertFalse(publish.call_args.args[-1])
