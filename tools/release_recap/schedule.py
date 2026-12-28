"""Read Google scheduling allocations, keeping preparation and execution separate."""

import base64
from collections import defaultdict
from datetime import date, datetime
import json
import math
import os
from pathlib import Path
import re
import sys
import unicodedata
from urllib.parse import quote

sys.path.append(str(Path(__file__).resolve().parents[1]))
from qe_core.validation import ISSUE_KEY


DEFAULT_SPREADSHEET = '1_-IBpQp31oOWhu9NLKD-Z7tEwTemR9z2ac1P2wCu1EE'
SPREADSHEETS = {
    'interop': DEFAULT_SPREADSHEET,
    'send': '1h7MANsnZb33BxX7YlyU-wP5Q2OgqkZBOvQuLL18sHXI',
}
DEFAULT_SHEET = '2026 Allocazione risorse'
REFERENCE = re.compile(rf'(?<![A-Z0-9_-])(?P<execution>EX-)?(?P<reference>{ISSUE_KEY.pattern})(?![A-Z0-9_-])', re.I)


EFFORT = re.compile(r'[ \t]*[:=]?[ \t]*[(\[]?[ \t]*(\d+(?:[.,]\d+)?)[ \t]*(%|h\b|ore\b|gg\b)', re.I)


def format_days(value, *, signed=False):
    """Round only the displayed effort, never the threshold comparison."""
    number = f'{value:+.2f}' if signed else f'{value:.2f}'
    return number.rstrip('0').rstrip('.').replace('.', ',')


def explicit_zero(item):
    size = item.get('size')
    return type(size) in (int, float) and size == 0


def execution_only(item, schedule=None):
    """Recap convention only. An assigned preparation overrides a missing estimate."""
    if item.get('size') is None:
        return schedule is None or schedule.preparation_start(item) is None
    return explicit_zero(item)


def cell_allocations(value, prefixes):
    """Keep distinct keys, reserve explicit hours and share the remaining day."""
    by_reference = {}
    for match in REFERENCE.finditer(value):
        reference = match['reference'].upper()
        if reference.rsplit('-', 1)[0] not in prefixes:
            continue
        execution = bool(match['execution'])
        hours = None
        effort = EFFORT.match(value, match.end())
        if effort:
            amount, unit = effort.groups()
            hours = float(amount.replace(',', '.')) * {'%': 0.08, 'gg': 8}.get(unit.lower(), 1)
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
    share = max(0, 8 - reserved) / implicit if implicit else 0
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


def read_credentials(path=None):
    try:
        text = Path(path).expanduser().read_text(encoding='utf-8') if path else os.environ.get('GOOGLE_SERVICE_ACCOUNT_JSON', '')
        if not text:
            raise ValueError()
        prefix = 'GOOGLE_SERVICE_ACCOUNT_JSON_BASE64='
        if text.strip().startswith(prefix):
            text = base64.b64decode(text.strip()[len(prefix):], validate=True).decode('utf-8')
        account = json.loads(text)
        if (not isinstance(account, dict) or account.get('type') != 'service_account'
                or account.get('token_uri') != 'https://oauth2.googleapis.com/token'):
            raise ValueError()
        return account
    except (OSError, ValueError, UnicodeError, TypeError):
        raise ValueError('Credenziale Google assente o non valida: usare il JSON service account o il file drive-….env di Gateboard.') from None


def read_rows(credentials_path=None, spreadsheet=DEFAULT_SPREADSHEET, sheet=DEFAULT_SHEET):
    account = read_credentials(credentials_path)
    if not re.fullmatch(r'[A-Za-z0-9_-]+', spreadsheet) or not sheet.strip():
        raise ValueError('Spreadsheet o nome scheda non valido.')
    try:
        from google.oauth2.service_account import Credentials
        from google.auth.transport.requests import AuthorizedSession
        from google.auth.exceptions import GoogleAuthError
        from requests.exceptions import RequestException
    except ImportError:
        raise ValueError('Installare le dipendenze in tools/release_recap/requirements.txt per leggere Google Sheets.') from None
    try:
        credentials = Credentials.from_service_account_info(
            account, scopes=['https://www.googleapis.com/auth/spreadsheets.readonly'])
        escaped = quote("'" + sheet.replace("'", "''") + "'", safe='')
        url = f'https://sheets.googleapis.com/v4/spreadsheets/{spreadsheet}/values/{escaped}'
        with AuthorizedSession(credentials, refresh_timeout=20, max_refresh_attempts=1) as session:
            response = session.get(url, params={'majorDimension': 'ROWS', 'valueRenderOption': 'FORMATTED_VALUE'},
                                   timeout=30, allow_redirects=False)
            if response.status_code != 200:
                raise ValueError(f'Google Sheets: HTTP {response.status_code}; verificare nome scheda e accesso del service account.')
            data = response.json()
            rows = data.get('values') if isinstance(data, dict) else None
            if not isinstance(rows, list) or not all(isinstance(row, list) for row in rows):
                raise ValueError('Google Sheets: righe non leggibili.')
            return [[str(value) for value in row] for row in rows]
    except ValueError as exc:
        if str(exc).startswith('Google Sheets:'):
            raise
        raise ValueError('Autenticazione o risposta Google non valida; verificare la credenziale.') from None
    except (GoogleAuthError, RequestException):
        # Authentication libraries may include response/credential details in
        # exceptions. Do not copy them into the console or the Slack recap.
        raise ValueError('Lettura Google Sheets non riuscita: verificare rete, credenziale e permessi.') from None


class Schedule:
    def __init__(self, rows, known_people=(), start=None, end=None, today=None, prefixes=('PN', 'PIN')):
        self.today = today or date.today()
        self.start, self.end = start, end
        self.allocations = defaultdict(list)
        self.warnings = []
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
        seen = set()
        for row_index, row in enumerate(rows[header_index + 1:], header_index + 2):
            person = row[person_column].strip() if len(row) > person_column else ''
            for column, day in columns:
                if day not in covered or len(row) <= column:
                    continue
                matches = cell_allocations(row[column], prefixes)
                if not matches:
                    continue
                if not person:
                    self.warnings.append(f'Riga {row_index}: allocazione senza persona, non conteggiata.')
                    continue
                if sum(hours for _, _, hours in matches) > 8 + 1e-9 or any(hours <= 0 for _, _, hours in matches):
                    self.warnings.append(f'Riga {row_index}, {day:%d/%m/%Y}: oltre 8 ore o quota nulla nella cella.')
                for reference, execution, hours in matches:
                    if hours <= 0:
                        continue
                    key = (normalized_name(person), day, reference, execution)
                    if key in seen:
                        self.warnings.append(f'{reference}, {day:%d/%m/%Y}: allocazione duplicata per {person}, non ricontata.')
                        continue
                    seen.add(key)
                    self.allocations[reference].append((person, day, hours, execution))

    def assigned_allocations(self, item):
        resources = item.get('resources')
        names = {normalized_name(person['name']) for person in resources
                 if isinstance(person, dict) and isinstance(person.get('name'), str)
                 and person['name'].strip()} if isinstance(resources, list) else set()
        reference = item.get('id')
        entries = self.allocations.get(reference.upper(), []) if isinstance(reference, str) else []
        current = [entry for entry in entries if normalized_name(entry[0]) in names]
        other = [entry for entry in entries if normalized_name(entry[0]) not in names]
        return names, current, other

    def planned_start(self, item):
        _, current, _ = self.assigned_allocations(item)
        execution = execution_only(item, self)
        return min((entry[1] for entry in current if entry[3] == execution), default=None)

    def preparation_start(self, item):
        if explicit_zero(item):
            return None
        _, current, _ = self.assigned_allocations(item)
        return min((entry[1] for entry in current if not entry[3]), default=None)

    def preparation_today(self, item):
        if explicit_zero(item):
            return False
        _, current, _ = self.assigned_allocations(item)
        return any(day == self.today and not execution for _, day, _, execution in current)

    def preparation_due_today(self, item):
        if self.end or explicit_zero(item):
            return False
        names, current, _ = self.assigned_allocations(item)
        days = [(normalized_name(person), day) for person, day, _, execution in current if not execution]
        return (max((day for _, day in days), default=None) == self.today
                and names == {person for person, _ in days})

    def other_details(self, item):
        _, _, other = self.assigned_allocations(item)
        grouped = defaultdict(list)
        for entry in other:
            grouped[normalized_name(entry[0]), entry[3]].append(entry)
        details = []
        for (_, is_execution), entries in grouped.items():
            first, last = min(entry[1] for entry in entries), max(entry[1] for entry in entries)
            days = sum(entry[2] for entry in entries) / 8
            phase = 'esecuzione' if is_execution else 'di realizzazione dei test'
            details.append(f'{entries[0][0]}: {format_days(days)} gg/uomo {phase} ({first:%d/%m/%Y}–{last:%d/%m/%Y})')
        return details

    def summary(self, item, ambiguous=False, formatted=False, *, phase=None, category=None, validation=None,
                past_preparation=False, in_review=False):
        reference = item.get('id')
        if not isinstance(reference, str) or not ISSUE_KEY.fullmatch(reference.upper()):
            return 'calendario non associabile: riferimento Prodotto non valido'
        if ambiguous:
            return f'calendario {reference} condiviso da più attività: allocazioni non attribuite alla singola QA Epic'
        allocations = self.allocations.get(reference.upper(), [])
        active = phase in ('planned', 'in-progress') and category != 'done'
        planned, current, other = self.assigned_allocations(item)
        preparation = [entry for entry in current if not entry[3]]
        execution = [entry for entry in current if entry[3]]
        only_execution = execution_only(item, self)
        if only_execution:
            preparation = []
        if not (execution if only_execution else preparation):
            if only_execution:
                message = f'esecuzione Ex-{reference} assente sulle risorse assegnate nel periodo del foglio'
            elif not allocations:
                message = 'nessuna allocazione trovata nel periodo del foglio'
            else:
                message = 'il calendario non prevede la realizzazione dei test per le risorse assegnate nel periodo'
            if active:
                severity = '🔴' if phase == 'in-progress' else '🟠'
                message = f'**{severity} Pianificazione · {message}.**'
            if not allocations:
                return message
            parts = [message]
        else:
            parts = []
        if not planned:
            parts.append('risorse non definite: confronto con la stima non disponibile')
        if preparation:
            hours = sum(entry[2] for entry in preparation)
            first, last = min(entry[1] for entry in preparation), max(entry[1] for entry in preparation)
            if formatted:
                dates = f'{first:%d/%m} al {last:%d/%m}' if first.year == last.year else f'{first:%d/%m/%Y} al {last:%d/%m/%Y}'
                label = 'sulla risorsa assegnata' if len(planned) == 1 else 'sulle risorse assegnate'
                period = f'il **{first:%d/%m}**' if first == last else f'dal **{dates}**'
                parts.append(f'pianificato {label}: **{format_days(hours / 8)} gg/uomo**, {period}.')
            else:
                parts.append(f'realizzazione dei test pianificata: {format_days(hours / 8)} gg/uomo sulle risorse assegnate ({first:%d/%m/%Y}–{last:%d/%m/%Y})')
            estimate = item.get('size')
            if estimate is None and active:
                parts.append('**🟠 Pianificazione · Il calendario prevede la realizzazione dei test. Il PL deve aggiungere la stima nel manifest.**')
            missing = planned - {normalized_name(entry[0]) for entry in preparation}
            if missing:
                parts.append('Il confronto con la stima è incompleto perché il calendario non prevede la realizzazione dei test per alcune risorse assegnate')
            elif type(estimate) in (int, float) and math.isfinite(estimate) and estimate >= 0:
                delta = round(hours / 8 - estimate, 12)
                if delta == 0:
                    parts.append('**Allocazione coerente con la stima.**' if formatted else
                                 'effort pianificato coerente con la stima')
                elif delta <= -1 or delta > 0:
                    significant = (not (self.start or self.end) and estimate > 0
                                   and abs(delta) > estimate * 0.2)
                    if (past_preparation and significant and delta < 0 and last <= self.today
                            and phase in ('in-progress', 'execution') and not any(not row[3] for row in other)):
                        percent = f'{-delta / estimate:.1%}'.replace('.', ',')
                        message = (f'🔵 Efficienza potenziale · Per la realizzazione dei test il calendario prevede '
                                   f'{format_days(-delta)} gg/uomo in meno rispetto alla stima iniziale (−{percent}).')
                        parts.append(f'**{message}**' if formatted else message)
                    else:
                        difference = format_days(delta, signed=True)
                        parts.append(f'**Scostamento dalla stima: {difference} gg/uomo.**' if formatted else
                                     f'scostamento dal previsto: {difference} gg/uomo')
                        if active and significant:
                            parts.append(f'**🟠 Pianificazione · scostamento oltre il 20% ({delta / estimate:+.1%}).**')
            if in_review and last > self.today:
                future = defaultdict(float)
                for person, day, allocated, _ in preparation:
                    if day > self.today:
                        future[normalized_name(person)] += allocated
                owners = {normalized_name(r['name']): r['name'].strip() for r in item['resources']
                          if isinstance(r, dict) and isinstance(r.get('name'), str)}
                names = ' e '.join(owners[key] for key in sorted(future))
                verb = 'deve' if len(future) == 1 else 'devono'
                days = format_days(sum(future.values()) / 8)
                parts.append(f'**🟠 Pianificazione · La QE Epic è pronta per la revisione, ma il calendario '
                             f'prevede ancora {days} gg/uomo per la realizzazione dei test dopo oggi. '
                             f'{names} {verb} verificare il piano e liberare solo il tempo che non serve più.**')
            if active and validation and last > validation:
                parts.append(f'**🔴 Pianificazione · Il calendario prevede che la realizzazione dei test termini il {last:%d/%m/%Y}, '
                             f'dopo l’inizio della validazione del {validation:%d/%m/%Y}.**')
            if (phase is None or active) and not past_preparation:
                if (last < self.today and phase == 'in-progress' and not missing
                      and category in ('new', 'indeterminate') and not self.end):
                    parts.append(f'**🔴 Avanzamento · termine del {last:%d/%m/%Y} superato con QE Epic aperta.**')
                elif last < self.today:
                    parts.append('**Termine pianificato superato: completamento da verificare.**' if formatted else
                                 'termine pianificato superato: completamento da verificare')
                elif (last - self.today).days <= 3:
                    days = (last - self.today).days
                    message = ('termine pianificato oggi' if days == 0 else
                               'termine pianificato domani' if days == 1 else
                               f'termine pianificato tra {days} giorni')
                    parts.append(f'**{message.capitalize()}.**' if formatted else message)
        if execution:
            first, last = min(entry[1] for entry in execution), max(entry[1] for entry in execution)
            period = f'il {first:%d/%m/%Y}' if first == last else f'dal {first:%d/%m/%Y} al {last:%d/%m/%Y}'
            suffix = period if only_execution else '(separata dalla stima)'
            parts.append(f'esecuzione pianificata: {format_days(sum(entry[2] for entry in execution) / 8)} gg/uomo {suffix}')
        if other:
            if formatted:
                parts.append('Sono presenti allocazioni di altre persone, escluse dal confronto.' if planned else
                             'Sono presenti allocazioni nel foglio, non attribuite: vedere il dettaglio.')
            else:
                parts.append(('altre allocazioni, escluse dal confronto: ' if planned else 'allocazioni nel foglio, non attribuite: ') + ', '.join(self.other_details(item)))
        return ('\n' if formatted else '; ').join(parts)
