"""Generate the three-month Capacity Data snapshot from one sheet read."""
from collections import defaultdict
from datetime import datetime, timedelta
import json
from pathlib import Path
from zoneinfo import ZoneInfo

from jsonschema import Draft202012Validator, FormatChecker

from tools.qe_core.allocation_calendar import (
    AllocationCalendar, DAY_HOURS, day_type, normalized_name,
)
from tools.qe_core.manifest import read_manifest
from tools.qe_core.validation import ISSUE_KEY, QE_EPIC_KEY
from .contributors import contributors_from_calendar

ROME = ZoneInfo('Europe/Rome')
SCHEMA = Path(__file__).with_name('contract') / 'capacity-data.schema.json'
VALIDATOR = Draft202012Validator(json.loads(SCHEMA.read_text(encoding='utf-8')), format_checker=FormatChecker())


def window(today):
    first = today.replace(day=1)
    start = (first - timedelta(days=1)).replace(day=1)
    following = (first + timedelta(days=32)).replace(day=1)
    end = (following + timedelta(days=32)).replace(day=1) - timedelta(days=1)
    return [start + timedelta(days=i) for i in range((end - start).days + 1)]


def manifest_index(root):
    index = defaultdict(list)
    for folder in ('send', 'interop'):
        paths = sorted(p for p in (root / folder).iterdir() if p.suffix in ('.yaml', '.yml'))
        if not paths:
            raise ValueError('Manifest di prodotto mancanti')
        for path in paths:
            release = read_manifest(path)['release']
            if release.get('status') == 'draft':
                continue
            product = folder.upper()
            version = release['version']
            if release.get('product', product) != product or version != path.stem:
                raise ValueError('Identità manifest incoerente')
            for item in release['work-items']:
                key = item['id']
                epic = item.get('qa_epic') or None
                if not ISSUE_KEY.fullmatch(key) or (epic and not QE_EPIC_KEY.fullmatch(epic)):
                    raise ValueError('Riferimento Jira non valido')
                strategies = item.get('strategies') or []
                if not isinstance(strategies, list):
                    raise ValueError('Strategie non valide')
                roles = defaultdict(set)
                for resource in item.get('resources') or []:
                    if resource.get('name'):
                        roles[normalized_name(resource['name'])].add(resource.get('role'))
                record = (dict(product=product, release=version, qa_epic=epic,
                               strategies=sorted(set(strategies))), roles)
                for alias in {key, epic} - {None}:
                    index[alias].append(record)
    return index


def classify(key, candidates, warnings):
    if len(candidates) == 1:
        return candidates[0]
    if not candidates:
        product = {'PN': 'SEND', 'PIN': 'INTEROP', 'QA': 'Trasversale'}.get(key.split('-')[0], 'Altri progetti')
        warnings.append(dict(code='UNMAPPED_WORK_ITEM', work_item=key, message='Riferimento fuori manifest.'))
        return dict(product=product, release=None, qa_epic=None, strategies=[]), {}
    records = [item for item, _ in candidates]
    common = {field: value for field, value in records[0].items() if all(r[field] == value for r in records)}
    ambiguous = not {'product', 'release'} <= common.keys()
    warnings.append(dict(code='AMBIGUOUS_RELEASE' if ambiguous else 'AMBIGUOUS_WORK_ITEM',
                         work_item=key, message='Più corrispondenze nei manifest. Ore conteggiate una volta.'))
    return dict(product=common.get('product', 'UNKNOWN'), release=None if ambiguous else common['release'],
                qa_epic=common.get('qa_epic'), strategies=common.get('strategies', [])), {}


def strategy(options, roles):
    if not options:
        return 'UNKNOWN'
    if len(options) == 1:
        return options[0]
    if len(roles) == 1 and roles <= {'TA', 'TM'}:
        # Keep untyped activities (e.g. load tests) as possible alternatives.
        opposite = 'TM' if 'TA' in roles else 'TA'
        possible = [s for s in options if opposite not in s.split()]
        if len(possible) == 1:
            return possible[0]
    return 'MIXED'


def generate(rows, index, run_id, now=None):
    now = (now or datetime.now(ROME)).astimezone(ROME)
    dates = window(now.date())
    cal = AllocationCalendar(rows, start=dates[0], end=dates[-1], today=now.date())
    people = contributors_from_calendar(cal)
    if not people:
        raise ValueError('Nessuna risorsa nel foglio')
    covered = set(cal.covered)
    missing = [d.isoformat() for d in dates if d not in covered]
    warnings = list(cal.issues)
    catalog = {}
    allocations = defaultdict(list)
    for key, entries in cal.allocations.items():
        other = key == 'Altre attività'
        if not other:
            item, roles = classify(key, index.get(key, []), warnings)
            catalog[key] = item
        for person, day, hours, execution in entries:
            who = normalized_name(person)
            allocations[who, day].append(dict(
                work_item=None if other else key,
                phase='OTHER' if other else ('EXECUTION' if execution else 'PREPARATION'),
                strategy=None if other else strategy(item['strategies'], roles.get(who, set())),
                hours=hours))
    calendar = []
    for person in people:
        who = person['id']
        for day in dates:
            kind = day_type(day) if day in covered else 'MISSING'
            available = cal.daily[who, day].available if day in covered else None
            absence = None if day not in covered else (DAY_HOURS - available if kind == 'WORKING_DAY' else 0)
            calendar.append(dict(date=day.isoformat(), contributor_id=who, day_type=kind,
                                 absence_hours=absence, available_hours=available,
                                 allocations=allocations.get((who, day), [])))
    return dict(metadata=dict(schema_version='1.0', generated_at=now.isoformat(timespec='seconds'),
                              timezone=ROME.key, generator='capacity-data-generator',
                              run_id=run_id, hours_per_day=DAY_HOURS),
                coverage=dict(requested_from=dates[0].isoformat(), requested_to=dates[-1].isoformat(),
                              available_from=cal.covered[0].isoformat(), available_to=cal.covered[-1].isoformat(),
                              complete=not missing, missing_dates=missing),
                contributors=people, work_items=catalog, calendar=calendar, warnings=warnings)


def validate(data):
    VALIDATOR.validate(data)
    ids = {p['id'] for p in data['contributors']}
    if len(ids) != len(data['contributors']) or any(p['id'] != normalized_name(p['name']) for p in data['contributors']):
        raise ValueError('Identificativi contributor incoerenti')
    dates = window(datetime.fromisoformat(data['metadata']['generated_at']).astimezone(ROME).date())
    coverage = data['coverage']
    missing = set(coverage['missing_dates'])
    expected = {d.isoformat(): 'MISSING' if d.isoformat() in missing else day_type(d) for d in dates}
    present = [d for d in expected if d not in missing]
    if (not present or missing - expected.keys()
            or [coverage['requested_from'], coverage['requested_to']] != [min(expected), max(expected)]
            or [coverage['available_from'], coverage['available_to']] != [present[0], present[-1]]):
        raise ValueError('Copertura incoerente')
    seen = set()
    for row in data['calendar']:
        key = row['contributor_id'], row['date']
        if key in seen or key[0] not in ids or expected.get(key[1]) != row['day_type']:
            raise ValueError('Calendario incoerente')
        seen.add(key)
        if row['day_type'] == 'WORKING_DAY' and abs(row['available_hours'] + row['absence_hours'] - DAY_HOURS) > 1e-9:
            raise ValueError('Disponibilità incoerente')
        for entry in row['allocations']:
            if entry['work_item'] and entry['work_item'] not in data['work_items']:
                raise ValueError('Attività fuori catalogo')
    if len(seen) != len(ids) * len(dates):
        raise ValueError('Calendario incompleto')
