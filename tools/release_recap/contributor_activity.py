"""Per-release planning, cross-repository evidence of remote publication."""
from collections import Counter, defaultdict
import re

from qe_core.validation import QE_EPIC_KEY
from release_repositories import SUPPORTED
from schedule import explicit_zero, format_days, normalized_name


# Explicit aliases only. Never infer absence from a guessed GitHub login.
LOGINS = {
    'carmen coviello': ('carmencoviello',),
    'chiara tomei': ('chiaratomei',),
    'davide di rico': ('davidedirico',),
    'emanuele scozzafava': ('manu71',),
    'giuseppe veldorale': ('giuseppe-veldorale', 'veldoralegiuseppe'),
    'igor cortese': ('igorcortese-apprendo',),
    'matteo mancini': ('mmancini95',),
    'matteo sperati': ('speratimatteo',),
    'mattia maiorano': ('mattiamaiorano',),
    'michele dario scalia': ('mscaliaariad',),
    'silvano gresta zucchi': ('silvanogz',),
    'stefano netti': ('stefanonetti96',),
    'tullio ranieri': ('tulli086',),
    'vincenzo massaro': ('vincenzo-massaro',),
}


QA_KEY = re.compile(rf'(?<![A-Z0-9]){QE_EPIC_KEY.pattern}(?![A-Z0-9])', re.I)
LABELS = {
    'all': '🟢 Push su tutte le attività pianificate',
    'some': '🟡 Push su parte delle attività pianificate',
    'other': '🟠 Push solo su altre attività',
    'none': '🔴 Nessun nuovo commit pubblicato (merge esclusi)',
    'unknown': '⚪ Non valutabile',
}


def branch_epic(repo, branch, cards):
    """Use a unique manifest mapping or an unambiguous QA key, including hotfix branches."""
    if branch in {'develop', 'main', 'master'}:
        return None
    keys = {key.upper() for key in QA_KEY.findall(branch)}
    keys.update(cards.get((repo, branch), ()))
    return next(iter(keys)) if len(keys) == 1 else None


def contributor_summary(schedule, activity, items, branch_cards=None, *, item_notes=None):
    if not schedule or not activity or schedule.today != activity.now.date():
        return []
    cards = branch_cards or {}
    plans = defaultdict(Counter)
    display = {}
    for item in items:
        if explicit_zero(item):
            continue
        epic = item['qa_epic']
        _, assigned, _ = schedule.assigned_allocations(item)
        for person, day, hours, execution in assigned:
            if execution or day != schedule.today or hours <= 0:
                continue
            key = normalized_name(person)
            display[key] = person
            plans[key][epic] += hours
    if not plans:
        return []

    totals = Counter()
    details = []
    for key, plan in sorted(plans.items()):
        logins = LOGINS.get(key)
        issues = []
        observed = Counter()
        notes = []
        if not logins:
            issues.append('account GitHub da verificare')
        else:
            for repo in SUPPORTED:
                pushes = activity.publications_today(repo, logins)
                if not pushes.complete:
                    issues.append(f'dati incompleti in `{repo}`')
                for counts, reason in ((pushes.merges, 'solo merge'), (pushes.unavailable, 'commit non verificabili')):
                    for branch, count in sorted(counts.items()):
                        task = branch_epic(repo, branch, cards) or 'QE Epic non identificata'
                        notes.append(f'• {task} · `{repo}` · {count} push ({reason})')
                for branch, count in pushes.contributions.items():
                    epic = branch_epic(repo, branch, cards)
                    if epic:
                        observed[epic, repo] += count
                    else:
                        issues.append(f'push non associabile a una sola QE Epic in `{repo}`')

        found = {epic for epic, _ in observed}
        matched = found.intersection(plan)
        if issues:
            status = 'unknown'
        elif len(matched) == len(plan):
            status = 'all'
        elif matched:
            status = 'some'
        elif found:
            status = 'other'
        else:
            status = 'none'
        totals[status] += 1
        if item_notes is not None and not issues:
            for epic in plan:
                if epic in matched:
                    note = f'🟢 {display[key]} ha pubblicato modifiche per {epic}.'
                elif found:
                    others = ', '.join(sorted(found))
                    note = f'🟠 {display[key]} ha pubblicato modifiche per {others}, ma non per {epic}.'
                else:
                    continue  # The branch check already reports missing commits.
                item_notes.setdefault(epic, []).append(note)
        if status == 'all' and not found.difference(plan) and not notes:
            continue
        details.append(f'**{display[key]}** · {LABELS[status]}')
        for epic, hours in sorted(plan.items()):
            count = sum(n for (task, _), n in observed.items() if task == epic)
            result = f'{count} push (merge esclusi)' if count or not issues else 'verifica incompleta'
            details.append(f'• {epic} · {format_days(hours / 8)} gg/uomo in calendario · {result}')
        for (epic, repo), count in sorted(observed.items()):
            if epic not in plan:
                details.append(f'• Altra attività · {epic} · `{repo}` · {count} push')
        details.extend(notes)
        if issues:
            details.append('Il PL verifica i dati mancanti o ambigui (' + ', '.join(dict.fromkeys(issues)) + ').')
        elif status == 'none':
            details.append('Il contributor verifica di aver pubblicato le modifiche e aggiorna il calendario se necessario. '
                           'Il PL verifica eventuali impedimenti e l’impatto sulle scadenze.')
        elif status != 'all':
            details.append('Il contributor verifica le priorità e aggiorna il calendario se necessario. '
                           'Il PL verifica l’impatto su scadenze e dipendenze.')
        details.append('')

    summary = [f'**🎯 Aderenza alla pianificazione · {schedule.today:%d/%m/%Y} · {len(plans)} contributor**']
    summary.extend(f'{label} · **{totals[status]}**' for status, label in LABELS.items() if totals[status])
    return ['\n'.join(summary), '', *details]
