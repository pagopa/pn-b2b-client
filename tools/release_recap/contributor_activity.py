"""Per-release planning, cross-repository evidence of remote publication."""
from collections import defaultdict

from release_repositories import SUPPORTED
from schedule import explicit_zero, normalized_name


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


def contributor_summary(schedule, activity, items):
    if not schedule or not activity or schedule.today != activity.now.date():
        return []
    plans = defaultdict(set)
    display = {}
    for item in items:
        if explicit_zero(item):
            continue
        _, assigned, _ = schedule.assigned_allocations(item)
        for person, day, _, execution in assigned:
            if execution or day != schedule.today:
                continue
            key = normalized_name(person)
            display[key] = person
            plans[key].add(item['qa_epic'])

    missing, unknown = [], []
    verified = 0
    for key, tasks in plans.items():
        logins = LOGINS.get(key)
        results = [activity.published_today(repo, logins) for repo in SUPPORTED] if logins else []
        if True in results:
            verified += 1
        elif not results or None in results:
            unknown.append(display[key])
        else:
            verified += 1
            missing.append((display[key], sorted(tasks)))

    lines = []
    if missing:
        lines += ['**🟠 Contributi non rilevati oggi**',
                  f'Per **{len(missing)} su {verified}** contributor verificati con la realizzazione dei test in programma oggi '
                  'non risultano push con nuovi commit nei due repository.', '']
        for person, tasks in sorted(missing):
            lines.append(f'• **{person}** · ' + ', '.join(tasks))
        lines += ['', 'Il PL verifica eventuali impedimenti. I contributor pubblicano le modifiche locali entro fine giornata.', '']
    elif verified and not unknown:
        lines += [f'🟢 Tutti i contributor con la realizzazione dei test in programma oggi hanno pubblicato nuovi commit '
                  f'(**{verified} su {verified}**).', '']
    if unknown:
        lines += [f'Verifica contributi incompleta per **{len(unknown)} su {verified + len(unknown)}** '
                  f'({", ".join(sorted(unknown))}). Verifica gli account GitHub e la disponibilità dei dati.', '']
    return lines
