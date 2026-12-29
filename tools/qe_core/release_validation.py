"""Collect release schema errors without loading any integration or publishing data."""
from datetime import date
import math
import re

from .validation import ISSUE_KEY, QE_EPIC_KEY, branch_has_epic, standard_nrt_only, valid_priority, valid_strategies
if __package__ == "tools.qe_core":
    from ..release_repositories import repositories, without_branch
else:
    from release_repositories import repositories, without_branch


STATES = {'draft', 'planned', 'in-progress', 'execution', 'closed'}


def standard_nrt_warnings(item, status, where):
    """Advisory only. Preserve existing behavior for generators and closed releases."""
    if status == 'closed' or not standard_nrt_only(item.get('strategies')):
        return []
    prefix = f'{where} · Solo NRT STANDARD'
    warnings = [f'{prefix}: omettere il campo {field}'
                for field in ('repo', 'repos', 'branch') if field in item]
    size = item.get('size')
    if status in ('planned', 'in-progress', 'execution') and not (
            type(size) in (int, float) and size == 0):
        warnings.append(f'{prefix}: indicare esplicitamente size: 0')
    return warnings


def release_errors(release, *, warnings=None):
    """Validate the new release template, with field-specific errors."""
    errors = []

    def require(condition, message):
        if not condition:
            errors.append(message)
        return bool(condition)

    def text(value):
        return isinstance(value, str) and bool(value.strip())

    def choice(value, choices):
        return isinstance(value, str) and value in choices

    if not isinstance(release, dict):
        return ['release deve essere una mappa']
    for key in ('version', 'description', 'product', 'quarter'):
        require(text(release.get(key)), f'release.{key} obbligatorio e non vuoto')
    require(choice(release.get('status'), STATES), 'release.status non valido')
    if text(release.get('product')):
        require(choice(release['product'], {'SEND', 'INTEROP'}), 'release.product non valido')
    if text(release.get('quarter')):
        require(re.fullmatch(r'\d{4}-Q[1-4]', release['quarter']), 'release.quarter: usare AAAA-QN')
    delivery = release.get('delivery', {})
    if not require(isinstance(delivery, dict), 'delivery deve essere una mappa'):
        delivery = {}
    for environment, value in delivery.items():
        require(environment in {'dev', 'test', 'qa', 'uat', 'prod'}, f'Ambiente sconosciuto: {environment}')
        if value is not None:
            if not require(isinstance(value, (str, date)) and re.fullmatch(r'\d{4}-\d{2}-\d{2}', str(value)),
                           f'delivery.{environment}: usare AAAA-MM-GG'):
                continue
            try:
                date.fromisoformat(str(value))
            except ValueError:
                errors.append(f'delivery.{environment}: data non valida')

    items = release.get('work-items')
    if not require(isinstance(items, list), 'work-items deve essere una lista (anche vuota)'):
        items = []
    identities, epics, included = set(), set(), set()
    for index, item in enumerate(items, 1):
        where = f'work-items[{index}]'
        if not require(isinstance(item, dict), f'{where} deve essere una mappa'):
            continue
        key = item.get('id')
        epic = item.get('qa_epic')
        valid_key = text(key) and ISSUE_KEY.fullmatch(key)
        valid_epic = text(epic) and QE_EPIC_KEY.fullmatch(epic)
        labels = [value for value, valid in ((epic, valid_epic), (key, valid_key)) if valid]
        if labels:
            where = ' · '.join([*labels, where])
        if warnings is not None:
            warnings.extend(standard_nrt_warnings(item, release.get('status'), where))
        require(valid_key, f'{where}.id: chiave Jira non valida')
        if valid_key:
            included.add(key)
        sequence = item.get('sequence')
        if require(type(sequence) is int and sequence > 0, f'{where}.sequence: intero positivo richiesto') and valid_key:
            require((key, sequence) not in identities, f'{where}: coppia (id, sequence) duplicata')
            identities.add((key, sequence))
        if not without_branch(item):
            try:
                repositories(item)
            except ValueError as exc:
                reason = str(exc) if 'repo' in item or 'repos' in item else (
                    'indicare repo (qe_suit o pn-b2b-client) oppure repos per più repository')
                errors.append(f'{where}.repo/repos: {reason}')
            if require('branch' in item, f'{where}.branch deve essere presente, anche vuoto'):
                require(item['branch'] is None or isinstance(item['branch'], str), f'{where}.branch: testo richiesto')
        require('qa_epic' in item, f'{where}.qa_epic deve essere presente, anche vuoto')
        require(epic is None or epic == '' or valid_epic, f'{where}.qa_epic non valida')
        if isinstance(item.get('branch'), str) and 'qa_epic' in item:
            require(branch_has_epic(item), f'{where}.branch: valorizzare qa_epic prima del branch')
        if valid_key and valid_epic:
            require((key, epic) not in epics, f'{where}: coppia (id, qa_epic) duplicata')
            epics.add((key, epic))
        require('status' not in item, f'{where}.status: lo stato QA proviene da Jira, rimuovere il campo')
        strategies = item.get('strategies')
        if require(isinstance(strategies, list) and strategies, f'{where}.strategies: lista non vuota richiesta'):
            if not valid_strategies(strategies):
                invalid = next(s for s in strategies if not valid_strategies([s]))
                errors.append(f'{where}.strategies: strategia non valida ({invalid!r})')
        require(valid_priority(item.get('priority')), f"{where}.priority non valida ({item.get('priority')!r})")
        size = item.get('size')
        require(size is None or (type(size) is int and size >= 0) or
                (type(size) is float and math.isfinite(size) and size >= 0), f'{where}.size: numero non negativo richiesto')
        for field in ('title', 'notes', 'risks'):
            require(item.get(field) is None or isinstance(item[field], str), f'{where}.{field}: testo richiesto')
        resources = item.get('resources', [])
        if require(isinstance(resources, list), f'{where}.resources: lista richiesta'):
            for pos, person in enumerate(resources, 1):
                require(isinstance(person, dict) and text(person.get('name')) and choice(person.get('role'), {'TA', 'TM'}),
                        f'{where}.resources[{pos}]: name e role TA/TM obbligatori')
        dependencies = item.get('dependencies', [])
        if dependencies is None:
            dependencies = []
        require(isinstance(dependencies, list) and all(text(d) for d in dependencies), f'{where}.dependencies: lista di testi richiesta')

    exclusions = release.get('out_of_scope', [])
    if not require(isinstance(exclusions, list), 'out_of_scope deve essere una lista'):
        exclusions = []
    excluded = set()
    for index, item in enumerate(exclusions, 1):
        where = f'out_of_scope[{index}]'
        if not require(isinstance(item, dict), f'{where} deve essere una mappa'):
            continue
        key = item.get('id')
        if require(text(key) and ISSUE_KEY.fullmatch(key), f'{where}.id: chiave Jira non valida'):
            where = f'{key} · {where}'
            require(key not in excluded and key not in included, f'{where}: esclusione duplicata o presente anche in work-items')
            excluded.add(key)
        require(text(item.get('reason')), f'{where}.reason obbligatoria e non vuota')

    return errors
