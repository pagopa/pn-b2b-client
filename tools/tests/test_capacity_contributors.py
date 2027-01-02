import unittest

from tools.generators.management.contributors import contributors_from_calendar
from tools.qe_core.allocation_calendar import AllocationCalendar


class CapacityContributorsTest(unittest.TestCase):
    def test_only_sheet_people_including_empty_and_absent_rows(self):
        calendar = AllocationCalendar([
            ['Risorsa', '04/01/2027', '05/01/2027'],
            ['Ada Esempio', 'PN-101'],
            ['Luca Rossi'],
            ['Marta Verdi', 'ASSENTE', 'ASSENTE'],
            ['', 'QA-12'],
        ], known_people=['Solo Manifest'])
        self.assertEqual(contributors_from_calendar(calendar), [
            {'id': 'ada esempio', 'name': 'Ada Esempio'},
            {'id': 'luca rossi', 'name': 'Luca Rossi'},
            {'id': 'marta verdi', 'name': 'Marta Verdi'},
        ])

    def test_shared_calendar_identity(self):
        calendar = AllocationCalendar([
            ['Risorsa', '04/01/2027', '05/01/2027'],
            ['  Niccolò Rossi  ', 'PN-101'],
            ['NICCOLO  ROSSI', '', 'QA-12'],
        ])
        self.assertEqual(contributors_from_calendar(calendar),
                         [{'id': 'niccolo rossi', 'name': 'Niccolò Rossi'}])
