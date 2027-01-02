"""Offline checks for the data exchange between the generator and QE Dashboard."""
import json
from pathlib import Path
import unittest

from jsonschema import Draft202012Validator, FormatChecker, ValidationError

ROOT = Path(__file__).parent
SCHEMA = json.loads((ROOT / 'capacity-data.schema.json').read_text())
VALIDATOR = Draft202012Validator(SCHEMA, format_checker=FormatChecker())


class ContractTest(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / 'capacity-data.example.json').read_text())
        self.days = {item['date']: item for item in self.data['calendar']}

    def test_example(self):
        Draft202012Validator.check_schema(SCHEMA)
        VALIDATOR.validate(self.data)
        self.assertEqual(len(self.days), 90)
        self.assertEqual([k for k, v in self.days.items() if v['day_type'] == 'MISSING'],
                         self.data['coverage']['missing_dates'])
        for day in self.days.values():
            if day['day_type'] == 'WORKING_DAY':
                self.assertEqual(day['available_hours'] + day['absence_hours'], 8)
            for allocation in day['allocations']:
                if allocation['phase'] != 'OTHER':
                    self.assertIn(allocation['work_item'], self.data['work_items'])

    def test_contributors_match_sheet(self):
        from tools.generators.management.contributors import contributors_from_calendar
        from tools.qe_core.allocation_calendar import AllocationCalendar

        calendar = AllocationCalendar([['Risorsa', '14/01/27', '15/01/27'], ['Ada Esempio']])
        self.assertEqual(self.data['contributors'], contributors_from_calendar(calendar))
        ids = {person['id'] for person in self.data['contributors']}
        for row in self.data['calendar'] + self.data['warnings']:
            if 'contributor_id' in row:
                self.assertIn(row['contributor_id'], ids)

    def test_missing_is_unknown(self):
        for value in (0, 8):
            self.days['2027-01-18']['available_hours'] = value
            self.assertRaises(ValidationError, VALIDATOR.validate, self.data)

    def test_incomplete_coverage(self):
        self.data['coverage']['complete'] = True
        self.assertRaises(ValidationError, VALIDATOR.validate, self.data)

    def test_no_allocations_on_blocked_days(self):
        for d in ['2027-01-01', '2027-01-16', '2027-01-18', '2027-01-19']:
            with self.subTest(d=d):
                self.days[d]['allocations'] = self.days['2027-01-15']['allocations']
                self.assertRaises(ValidationError, VALIDATOR.validate, self.data)
                self.days[d]['allocations'] = []

    def test_unallocated_workday(self):
        day = self.days['2027-01-14']
        self.assertEqual((day['available_hours'], day['allocations']), (8, []))
        day['available_hours'] = None
        self.assertRaises(ValidationError, VALIDATOR.validate, self.data)
