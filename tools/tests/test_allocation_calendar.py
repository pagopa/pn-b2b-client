from datetime import date
import unittest

from tools.qe_core.allocation_calendar import AllocationCalendar, is_workday


class AllocationCalendarTest(unittest.TestCase):
    def calendar(self, *values):
        return AllocationCalendar([['Risorsa', '04/01/2027', '05/01/2027', '06/01/2027'],
                                   ['Ada', *values]], today=date(2027, 1, 5))

    def test_calendar(self):
        for day in ('2027-01-01', '2027-01-02', '2027-01-03', '2027-01-06', '2027-03-29',
                    '2026-04-06', '2025-04-25', '2026-05-01', '2027-06-02', '2025-08-15',
                    '2027-10-04', '2027-11-01', '2027-12-08', '2025-12-25', '2025-12-26'):
            self.assertFalse(is_workday(date.fromisoformat(day)), day)
        for day in ('2024-10-04', '2027-03-26', '2027-03-30'):
            self.assertTrue(is_workday(date.fromisoformat(day)), day)

    def test_trailing_blanks_and_today(self):
        yesterday, today, holiday = self.calendar().daily.values()
        self.assertEqual((yesterday.unused, yesterday.assignable), (8, 0))
        self.assertEqual((today.unused, today.assignable), (0, 8))
        self.assertEqual((holiday.available, holiday.assignable), (0, 0))

    def test_absences_without_work(self):
        calendar = self.calendar('ASSENZA', 'assente(1,5)', 'ASSENTE')
        self.assertFalse(calendar.warnings)
        self.assertEqual([d.available for d in calendar.daily.values()], [0, 6.5, 0])
        self.assertFalse(calendar.allocations)

    def test_non_working_dates_exclude_even_explicit_effort(self):
        calendar = AllocationCalendar([['Persona', '02/01/27', '03/01/27', '29/03/27'],
                                       ['Ada', 'PN-1 2h', 'ASSENTE', 'ASSENTE\nEX-PIN-2']])
        self.assertFalse(calendar.allocations)
        self.assertEqual(len(calendar.warnings), 2)
        self.assertIn('Ada, 02/01/2027: PN-1', calendar.warnings[0])
        self.assertIn('Ada, 29/03/2027: EX-PIN-2', calendar.warnings[1])

    def test_absence_conflicts_and_daily_excess(self):
        calendar = self.calendar('ASSENTE\nQA-1', 'ASSENTE(2)\nQA-2 7h\nPN-1')
        self.assertEqual(list(calendar.allocations), ['QA-2'])
        self.assertEqual(len(calendar.warnings), 2)
        self.assertEqual(calendar.daily['ada', calendar.today].excess, 1)

    def test_notes_and_other_projects(self):
        calendar = self.calendar('ASSENTE(3)\nFormazione', 'QA-1\nOPS-2\nNota')
        self.assertEqual({key: rows[0][2] for key, rows in calendar.allocations.items()},
                         {'Altre attività': 5, 'QA-1': 4, 'OPS-2': 4})

    def test_duplicate_rows_share_only_one_day(self):
        calendar = AllocationCalendar([['Persona', '04/01/27', '05/01/27'],
                                       ['Ada', 'PN-1'], ['ADA', 'QA-1']])
        self.assertEqual(len(calendar.daily), 2)
        self.assertEqual([rows[0][2] for rows in calendar.allocations.values()], [4, 4])
        self.assertTrue(calendar.warnings)
