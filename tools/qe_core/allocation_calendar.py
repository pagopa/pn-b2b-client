"""Shared interpretation of the Allocazione risorse sheet, independent of Google and Jira."""

from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from functools import lru_cache
import re
import unicodedata
from zoneinfo import ZoneInfo

from .validation import ISSUE_KEY

DAY_HOURS = 8
FIXED_HOLIDAYS = {(1, 1), (1, 6), (4, 25), (5, 1), (6, 2), (8, 15),
                  (11, 1), (12, 8), (12, 25), (12, 26)}
ABSENCE = re.compile(r'(?:ASSENTE|ASSENZA)(?:\s*\(\s*(\d+(?:[.,]\d+)?)\s*\))?', re.I)
REFERENCE = re.compile(rf'(?<![A-Z0-9_-])(?P<execution>EX-)?(?P<reference>{ISSUE_KEY.pattern})(?![A-Z0-9_-])', re.I)
EFFORT = re.compile(r'[ \t]*[:=]?[ \t]*[(\[]?[ \t]*(\d+(?:[.,]\d+)?)[ \t]*(%|h\b|ore\b|gg\b)', re.I)


@lru_cache(maxsize=128)
def easter_monday(year):
    # Gregorian computus (Meeus/Jones/Butcher).
    a = year % 19
    b, c = divmod(year, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    correction = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * correction) // 451
    month, offset = divmod(h + correction - 7 * m + 114, 31)
    return date(year, month, offset + 1) + timedelta(days=1)


def day_type(day):
    if ((day.month, day.day) in FIXED_HOLIDAYS
            or (day.year >= 2026 and (day.month, day.day) == (10, 4))
            or day == easter_monday(day.year)):
        return 'NATIONAL_HOLIDAY'
    return 'WEEKEND' if day.weekday() >= 5 else 'WORKING_DAY'


def is_workday(day):
    return day_type(day) == 'WORKING_DAY'


@dataclass(frozen=True)
class DailyCapacity:
    person: str
    day: date
    available: float
    allocated: float
    past: bool

    @property
    def unused(self):
        return max(0, self.available - self.allocated) if self.past else 0

    @property
    def assignable(self):
        return 0 if self.past else max(0, self.available - self.allocated)

    @property
    def excess(self):
        return max(0, self.allocated - self.available)


def split_absences(value):
    hours = 0
    activities = []
    for line in value.splitlines():
        match = ABSENCE.fullmatch(line.strip())
        if match:
            hours += float(match[1].replace(',', '.')) if match[1] else DAY_HOURS
        elif line.strip():
            activities.append(line.strip())
    return hours, '\n'.join(activities)


def cell_allocations(value, available):
    """Keep distinct keys, reserve explicit hours and share the remaining day."""
    by_reference = {}
    for match in REFERENCE.finditer(value):
        reference = match['reference'].upper()
        execution = bool(match['execution'])
        hours = None
        effort = EFFORT.match(value, match.end())
        if effort:
            amount, unit = effort.groups()
            hours = float(amount.replace(',', '.')) * {'%': 0.08, 'gg': DAY_HOURS}.get(unit.lower(), 1)
        phases = by_reference.setdefault(reference, {})
        if phases.get(execution) is None:
            phases[execution] = hours

    # EX- selects the phase. Only an explicit EX- quota overrides a preparation quota.
    matches = {}
    for reference, phases in by_reference.items():
        hours = phases.get(True)
        matches[reference] = (True in phases, hours if hours is not None else phases.get(False))
    reserved = sum(hours for _, hours in matches.values() if hours is not None)
    implicit = sum(hours is None for _, hours in matches.values())
    share = max(0, available - reserved) / implicit if implicit else 0
    return [(key, execution, share if hours is None else hours)
            for key, (execution, hours) in matches.items()]


def normalized_name(value):
    value = unicodedata.normalize('NFKD', value.strip().casefold())
    return ' '.join(''.join(c for c in value if not unicodedata.combining(c)).split())


def parse_date(value):
    for pattern in ('%d/%m/%Y', '%d/%m/%y', '%Y-%m-%d'):
        try:
            parsed = datetime.strptime(value.strip(), pattern).date()
            if pattern == '%d/%m/%y' and parsed.year < 2000:
                parsed = parsed.replace(year=parsed.year + 100)
            if 2000 <= parsed.year <= 2100:
                return parsed
        except ValueError:
            pass
    return None


class AllocationCalendar:
    def __init__(self, rows, known_people=(), start=None, end=None, today=None):
        self.today = today or datetime.now(ZoneInfo('Europe/Rome')).date()
        self.start, self.end = start, end
        self.allocations = defaultdict(list)
        self.warnings = []
        self.issues = []
        candidates = [(index, [(column, parsed) for column, value in enumerate(row)
                              if (parsed := parse_date(value)) is not None])
                      for index, row in enumerate(rows[:10])]
        if not candidates or max(len(columns) for _, columns in candidates) < 2:
            raise ValueError('Nessuna intestazione con almeno due date riconoscibili nel foglio.')
        header_index, columns = max(candidates, key=lambda value: len(value[1]))
        first_column = min(column for column, _ in columns)
        person_column = None
        for row in rows[:header_index + 1]:
            for index, value in enumerate(row[:first_column]):
                if any(word in value.upper() for word in ('RISORSA', 'RESOURCE', 'PERSONA')):
                    person_column = index
                    break
            if person_column is not None:
                break
        if person_column is None:
            people = {normalized_name(person) for person in known_people}
            scores = [(sum(normalized_name(row[index]) in people for row in rows[header_index + 1:]
                           if len(row) > index and row[index].strip()), index) for index in range(first_column)]
            if scores and max(score for score, _ in scores) > 0:
                person_column = max(scores)[1]
            else:
                raise ValueError('Colonna persone non riconosciuta: verificare intestazione o corrispondenza dei nomi nel manifest.')
        covered = sorted({day for _, day in columns if (not start or day >= start) and (not end or day <= end)})
        if not covered:
            raise ValueError('Nessuna data del foglio rientra nel periodo selezionato.')
        self.covered = covered
        included = set(covered)
        columns = [(col, day) for col, day in columns if day in included]
        self.daily = {}
        # Sheets omits trailing empty cells. Keep those dates, and combine duplicate
        # rows/columns before splitting so each person has just one daily budget.
        cells = defaultdict(list)
        names = {}
        for row_index, row in enumerate(rows[header_index + 1:], header_index + 2):
            person = row[person_column].strip() if len(row) > person_column else ''
            if not person:
                if any(col < len(row) and REFERENCE.search(row[col]) for col, _ in columns):
                    self._warn('MISSING_PERSON', f'Riga {row_index}: allocazione senza persona, non conteggiata.')
                continue
            name = normalized_name(person)
            names.setdefault(name, person)
            for column, day in columns:
                cells[name, day].append(row[column].strip() if column < len(row) else '')

        for (name, day), values in cells.items():
            person = names[name]
            nonempty = [v for v in values if v]
            if len(nonempty) > 1:
                self._warn('DUPLICATE_DAY', f'{person}, {day:%d/%m/%Y}: giornata duplicata, dati unificati.', name, day)
            self._add_day(name, person, day, '\n'.join(dict.fromkeys(nonempty)))

    def _warn(self, code, message, name=None, day=None, matches=()):
        self.warnings.append(message)
        issue = dict(code=code, message=message)
        if name and day:
            issue.update(contributor_id=name, date=day.isoformat())
        if len(matches) == 1:
            issue['work_item'] = matches[0][0]
        self.issues.append(issue)

    def _add_day(self, name, person, day, value):
        absence, work = split_absences(value)
        working = is_workday(day)
        available = max(0, DAY_HOURS - absence) if working else 0
        matches = cell_allocations(work, available)
        labels = ', '.join(('EX-' if execution else '') + key for key, execution, _ in matches)
        context = f'{person}, {day:%d/%m/%Y}'
        allocated = 0
        if working and absence > DAY_HOURS:
            self._warn('EXCESS_ABSENCE', f'{context}: assenza superiore a 8 ore.', name, day)
        if work and not available:
            reason = 'in giorno non lavorativo' if not working else 'durante assenza totale'
            self._warn('NON_WORKING_DAY_ALLOCATION' if not working else 'ABSENCE_ALLOCATION',
                       f'Allocazione {reason} per {context}: {labels or "Altre attività"}.', name, day, matches)
        elif matches:
            allocated = sum(hours for _, _, hours in matches)
            if allocated > available + 1e-9 or any(hours <= 0 for _, _, hours in matches):
                self._warn('ALLOCATION_CONFLICT', f'{context}: oltre {available:g} ore o quota nulla nella cella ({labels}).',
                           name, day, matches)
            for reference, execution, hours in matches:
                if hours > 0:
                    self.allocations[reference].append((person, day, hours, execution))
        elif work:
            allocated = available
            self.allocations['Altre attività'].append((person, day, allocated, False))
        self.daily[name, day] = DailyCapacity(person, day, available, allocated, day < self.today)
