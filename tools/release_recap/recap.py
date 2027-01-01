"""Read-only release recap. Findings are informational, never release gates."""

import argparse
from collections import Counter
from datetime import datetime
from datetime import date
from functools import cache
import hashlib
import json
import math
import getpass
import os
from pathlib import Path
import re
import subprocess
import sys
import unicodedata
from urllib.parse import urlencode

import yaml

sys.path.append(str(Path(__file__).resolve().parents[1]))
from integrations.github import latest_merged_pull
from qe_core.manifest import read_manifest
from qe_core.validation import ISSUE_KEY as ISSUE, QE_EPIC_KEY as EPIC
from release_repositories import SUPPORTED, repositories, without_branch

from sdp_outcomes import alert, latest_failures
from branch_activity import BranchActivity, NO_CONTRIBUTION, NO_PUSH
from schedule import execution_only, format_days
from contributor_activity import contributor_summary
from pst_diagnostics import diagnose_pr

ACTIVE = {'planned', 'in-progress', 'execution'}


def validation_start(release):
    """Use the first gate between dev and prod, in checklist order."""
    delivery = release.get('delivery')
    if not isinstance(delivery, dict) or 'dev' not in delivery or 'prod' not in delivery:
        return None
    environments = list(delivery)
    gates = environments[environments.index('dev') + 1:environments.index('prod')]
    if gates and delivery[gates[0]]:
        try:
            return date.fromisoformat(str(delivery[gates[0]]))
        except ValueError:
            return None
    return None


def run(*args):
    result = subprocess.run(args, capture_output=True, text=True, timeout=30)
    if result.returncode:
        raise ValueError(result.stderr.strip() or f'Comando fallito: {args[0]}')
    return result.stdout


def cell(value):
    return str(value).replace('|', '&#124;').replace('\r', ' ').replace('\n', ' ').replace('<', '&lt;').replace('>', '&gt;')


REVIEW_STATES = {'pronto per la revisione', 'pronta per la revisione', 'ready for review'}


def jira_state(status):
    return ' '.join((status or {}).get('name', '').casefold().split())


def nrt_only(item):
    strategies = item.get('strategies') if isinstance(item, dict) else None
    return isinstance(strategies, list) and bool(strategies) and all(
        isinstance(strategy, str) and strategy.strip().upper().split()[:1] == ['NRT']
        for strategy in strategies)


def planning_summary(item, schedule=None):
    resources = item.get('resources')
    if resources is None or resources == []:
        people = 'risorse da definire'
    elif not isinstance(resources, list):
        people = 'risorse non valide nel manifest'
    else:
        names = []
        for person in resources:
            if not isinstance(person, dict) or not isinstance(person.get('name'), str) or not person['name'].strip():
                names.append('risorsa non valida nel manifest')
                continue
            role = person.get('role')
            role = role if role in ('TA', 'TM') else 'ruolo da definire'
            names.append(f'{person["name"].strip()} ({role})')
        people = ', '.join(dict.fromkeys(names))
    effort = item.get('size')
    if execution_only(item, schedule):
        estimate = 'effort previsto: solo esecuzione'
    elif effort is None:
        estimate = 'effort previsto: stima mancante'
    elif type(effort) in (int, float) and math.isfinite(effort) and effort >= 0:
        estimate = f'effort previsto: {format_days(effort)} gg/uomo'
    else:
        estimate = 'effort non valido nel manifest'
    return f'{people} · {estimate}'


def assignee_sort_key(item):
    if not isinstance(item, dict):
        return (True, (), '', '')
    resources = item.get('resources')
    names = []
    for person in resources if isinstance(resources, list) else []:
        if isinstance(person, dict) and isinstance(person.get('name'), str) and person['name'].strip():
            name = unicodedata.normalize('NFKD', person['name'].casefold())
            names.append(' '.join(''.join(c for c in name if not unicodedata.combining(c)).split()))
    return (not names, tuple(sorted(set(names))), str(item.get('qa_epic') or ''), str(item.get('id') or ''))


def sdp_link(product, version):
    if not os.getenv('CONFLUENCE_API_TOKEN'):
        return 'SDP: link non disponibile.'
    generator = Path(__file__).resolve().parents[1] / 'generators/sdp'
    sys.path.insert(0, str(generator))
    try:
        from confluence import find_sdp_page_id

        page_id = find_sdp_page_id(product, version)
    except ValueError as exc:
        print(f'SDP {product} {version}: {exc}', file=sys.stderr)
        page_id = None
    finally:
        sys.path.pop(0)
    if page_id is None:
        return 'SDP: link non disponibile.'
    return f'SDP: [Apri l’SDP in Confluence](https://pagopa.atlassian.net/wiki/pages/viewpage.action?pageId={page_id})'


class Recap:
    def __init__(self, repo, source_paths=None, github=False, check_inputs=False,
                 schedule=None, schedule_warning=None, jira=False, load_calendar=None):
        self.repo = repo.resolve()
        self.source_paths = source_paths or {}
        self.github = github
        self.branch_activity = BranchActivity(run, self.git, self.checkout) if github else None
        self.check_inputs = check_inputs
        self.cache = {}
        self.pr_indexes = {}
        self.sdp_failures = {}
        self.sdp_notices = []
        self.has_schedule = schedule is not None or load_calendar is not None
        self.calendar = load_calendar or (lambda product: (schedule, schedule_warning, None))
        self.schedule_counts = Counter()
        self.branch_cards = {}
        self.jira = jira
        self.jira_statuses = {}
        try:
            self.pst_ref = self.git(self.repo, 'rev-parse', '--verify', 'origin/pst-output^{commit}').strip()
        except (ValueError, OSError, subprocess.TimeoutExpired):
            self.pst_ref = None

        self.generation_issues = {}
        self.trace_issues = {}
        if self.pst_ref:
            for filename in ('xray-blocks.json', 'generation-issues.json'):
                try:
                    raw = self.git(self.repo, 'show', f'{self.pst_ref}:{filename}')
                except (ValueError, OSError, subprocess.TimeoutExpired):
                    continue  # Older snapshots have no diagnostics.
                try:
                    data = json.loads(raw)
                    for key, issue in data.items():
                        if not (EPIC.fullmatch(key) and isinstance(issue, dict)
                                and re.fullmatch(r'[0-9]+', str(issue.get('run')))):
                            continue
                        trace = issue.get('trace')
                        if isinstance(trace, list) and trace and all(
                                isinstance(row, dict) and row.get('reason') in ('missing', 'malformed')
                                and isinstance(row.get('manual'), bool)
                                and all(isinstance(row.get(field), str)
                                        for field in ('path', 'scenario', 'repository', 'branch'))
                                for row in trace):
                            self.trace_issues[key] = issue
                        if (issue.get('stage') in ('PST', 'Validazione Xray', 'Xray')
                                and isinstance(issue.get('message'), str)):
                            self.generation_issues[key] = issue
                except (ValueError, AttributeError, TypeError):
                    print(f'Diagnostica non leggibile: {filename}', file=sys.stderr)

    @staticmethod
    def diagnostic_text(text):
        # slack_text converts Markdown links even inside code spans. Remove URLs
        # first, then keep the diagnostic on its own line, away from the trusted link.
        message = re.sub(r'(?i)(?:[a-z][a-z0-9+.-]*://|www\.)[^\s)\]<>|]*',
                         'URL omesso', text[:500])
        message = re.sub(r'[^\w .,À-ÿ:/@\[\]()+·-]', ' ', message)
        message = re.sub(r'@(?!(?:manual|work-item)\b)', '', message)
        return ' '.join(message.split()).replace('](', '] (') or 'Verifica il log della run'

    @staticmethod
    def trace_marker(rows):
        return '🔴' if any(r['manual'] or r['reason'] == 'malformed' for r in rows) else '🟠'

    def trace_alert(self, epic):
        issue = self.trace_issues[epic]
        rows = issue['trace']
        count = len(rows)
        label = 'scenario da verificare' if count == 1 else 'scenari da verificare'
        lines = [f'**{self.trace_marker(rows)} Tracciabilità · {count} {label}**']
        for row in rows[:8]:
            problem = ('Il tag @work-item non rispetta il formato previsto'
                       if row['reason'] == 'malformed' else 'Tag @work-item mancante')
            detail = f"{row['repository']} · {Path(row['path']).name} · {row['scenario']}"
            lines.append(f"• {problem} · `{self.diagnostic_text(detail)}`")
        if count > 8:
            lines.append(f'Altri {count - 8} scenari nel log della run.')
        reasons = {row['reason'] for row in rows}
        action = 'Aggiungere o correggere'
        if reasons == {'missing'}:
            action = 'Aggiungere'
        elif reasons == {'malformed'}:
            action = 'Correggere'
        lines.append(f'**Azione richiesta** · {action} il tag @work-item. '
                     f'Per gli scenari di questa attività usare `@work-item:{epic}`.')
        if epic not in self.generation_issues or self.generation_issues[epic]['run'] != issue['run']:
            lines.append(f"[Dettagli run](https://github.com/pagopa/pn-b2b-client/actions/runs/{issue['run']})")
        return '\n'.join(lines)

    def generation_alert(self, epic):
        issue = self.generation_issues[epic]
        message = self.diagnostic_text(issue['message'])
        label = {'PST': 'PST non aggiornato',
                 'Validazione Xray': 'Validazione Xray fallita',
                 'Xray': 'Operazioni Xray sospese'}[issue['stage']]
        url = f"https://github.com/pagopa/pn-b2b-client/actions/runs/{issue['run']}"
        detail = f'`{message}`'
        # Existing pst-output snapshots store conflicts as text, sometimes without a filename.
        conflict = re.fullmatch(
            r'(?:(.+\.feature) · )?Versioni discordanti\. Verifica gli ID (.+)',
            issue['message'])
        if issue['stage'] == 'PST' and conflict:
            label = 'PST · Conflitto tra versioni degli scenari'
            filename, identifiers = conflict.groups()
            lines = ['Generazione PST bloccata per questa Epic.']
            if filename:
                lines.append(f'`{self.diagnostic_text(filename)}`')
            lines.append('Lo stesso ID compare con contenuti diversi.')
            # The legacy separator ", " can also occur inside a single scenario ID.
            # The producer caps messages at 500 characters. Never label a partial or altered ID as exact.
            safe_ids = self.diagnostic_text(identifiers)
            if len(issue['message']) < 500 and safe_ids == identifiers:
                lines.append(f'ID da verificare · `{safe_ids}`')
            else:
                lines.append('Consultare i dettagli della run per gli ID esatti.')
            lines.append('**Azione richiesta** · Se si tratta dello stesso scenario, allineare le versioni. '
                         'Se gli scenari sono diversi, assegnare un ID univoco a ciascuno.')
            detail = '\n'.join(lines)
        elif issue['stage'] == 'Validazione Xray':
            detail = f'Sincronizzazione Xray bloccata per questa Epic.\n{detail}'
        return f'**🔴 Generazione · {label}**\n{detail}\n[Dettagli run]({url})'

    def git(self, repo, *args):
        return run('git', '-C', str(repo), *args)

    def checkout(self, name):
        if name == 'pn-b2b-client':
            return self.repo
        embedded = self.repo / 'source-repos' / name
        return self.source_paths.get(name, embedded if embedded.is_dir() else self.repo.parent / name)

    def branch_is_dedicated(self, name, branch):
        if branch in {'develop', 'main', 'master'} or len(self.branch_cards.get((name, branch), ())) > 1:
            return False
        key = ('default_branch', name)
        if key not in self.cache:
            try:
                self.cache[key] = self.git(self.checkout(name), 'symbolic-ref', '--short',
                                           'refs/remotes/origin/HEAD').strip()
            except (ValueError, OSError, subprocess.TimeoutExpired):
                self.cache[key] = None
        return self.cache[key] != f'origin/{branch}'

    def branch_status(self, name, branch):
        key = ('branch', name, branch)
        if key in self.cache:
            return self.cache[key]
        checkout = self.checkout(name)
        if not checkout.is_dir():
            result = 'NON DISPONIBILE: checkout assente'
        else:
            result = 'ATTENZIONE: branch assente nei riferimenti locali'
            try:
                self.git(checkout, 'check-ref-format', '--branch', branch)
                for prefix in ('refs/heads/', 'refs/remotes/origin/'):
                    try:
                        self.git(checkout, 'rev-parse', '--verify', prefix + branch + '^{commit}')
                        result = 'Presente nei riferimenti locali'
                        break
                    except ValueError:
                        pass
            except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
                result = 'NON DISPONIBILE: ' + str(exc)
        self.cache[key] = result
        return result

    def pst_status(self, epic, status):
        key = ('pst', epic, status)
        if key in self.cache:
            return self.cache[key]
        findings = []
        if not self.pst_ref:
            return 'NON DISPONIBILE: riferimento origin/pst-output assente'
        filename = f'pst_{epic}.md'
        try:
            # Hash the original bytes, not a decoded/re-encoded document.
            content = subprocess.run(['git', '-C', str(self.repo), 'show', f'{self.pst_ref}:{filename}'],
                                     capture_output=True, timeout=30, check=False)
            if content.returncode:
                return 'ATTENZIONE: PST assente nello snapshot pst-output'
            text = content.stdout.decode('utf-8')
            url = f'https://github.com/pagopa/pn-b2b-client/blob/{self.pst_ref}/{filename}'
            findings.append(f'[PST disponibile]({url})')
            if re.search(r'<summary>Warning[^<]*</summary>', text, re.IGNORECASE):
                findings.append('ATTENZIONE: sezione Warning presente nel PST')
            try:
                state = json.loads(self.git(self.repo, 'show', f'{self.pst_ref}:.state/{epic}.json'))
            except (ValueError, OSError, subprocess.TimeoutExpired):
                state = None
            if not isinstance(state, dict) or not isinstance(state.get('outputs'), dict):
                findings.append('NON DISPONIBILE: stato di generazione assente o non valido')
            elif state['outputs'].get(filename) != hashlib.sha256(content.stdout).hexdigest():
                findings.append('ATTENZIONE: integrità diversa dallo stato salvato')
            else:
                findings.append('integrità verificata')
                if self.check_inputs and status == 'in-progress':
                    findings.append(self.input_status(epic, state))
            if status != 'in-progress':
                findings.append('aggiornamento automatico PST non previsto in questa fase')
            elif not self.check_inputs:
                findings.append('allineamento input non verificato')
        except (ValueError, OSError, UnicodeError, subprocess.TimeoutExpired) as exc:
            findings.append('NON DISPONIBILE: ' + str(exc))
        result = '; '.join(findings)
        self.cache[key] = result
        return result

    def pst_presence(self, epic):
        """Tri-state presence: a failed read is not proof of an absent PST."""
        key = ('pst_presence', epic)
        if key not in self.cache:
            try:
                self.cache[key] = (bool(self.git(self.repo, 'ls-tree', '--name-only',
                                                self.pst_ref, '--', f'pst_{epic}.md').strip())
                                   if self.pst_ref else None)
            except (ValueError, OSError, subprocess.TimeoutExpired):
                self.cache[key] = None
        return self.cache[key]

    def progress_warning(self, item, release_status, pr_text, ambiguous=False, product=None):
        schedule, _, _ = self.calendar(product)
        if (self.jira_statuses.get(item.get('qa_epic')) or {}).get('category') == 'done':
            return None
        if not schedule or ambiguous or release_status != 'in-progress':
            return None
        first = schedule.preparation_start(item)
        if first is None or (schedule.today - first).days < 1:
            return None
        missing = []
        if pr_text == 'PR non presente':
            missing.append('PR non presente')
        missing_pst = self.pst_presence(item['qa_epic']) is False
        if missing_pst:
            missing.append('PST non disponibile')
        if not missing:
            return None
        elapsed = (schedule.today - first).days
        duration = 'un giorno' if elapsed == 1 else f'{elapsed} giorni'
        severity = '🔴' if missing_pst else '🟠'
        return (f'**{severity} Avanzamento · il calendario prevedeva l’avvio il {first:%d/%m} ({duration} fa). '
                + ' e '.join(missing) + '. Verificare avanzamento ed evidenze.**')

    def input_status(self, epic, state):
        # Reuse the generator definition; do not infer scenario changes from
        # timestamps or branch commit dates. This performs no generation.
        generator = self.repo / 'tools/generators/pst'
        sys.path.insert(0, str(generator))
        try:
            from pst_generator.collection import active_source_specs
            from pst_generator.state import input_fingerprint
            specs = active_source_specs(self.repo).get(epic, [])
            if not specs:
                return 'NON DISPONIBILE: fonti della QA Epic non individuate'
            available, missing = [], []
            commits = None
            if self.github:
                from pst_generator.pr_sources import branches_for_sources, pinned_commits, selected_revision
                resolved = {}
                for name, branch in specs:
                    index, limited, failure = self.pr_index(name or 'pn-b2b-client')
                    if failure:
                        return failure
                    prs = index.get(branch, [])
                    if not prs and limited:
                        return 'NON DISPONIBILE: elenco PR limitato'
                    head = prs[0].get('headRefOid') if prs else None
                    if prs and not head:
                        return 'NON DISPONIBILE: commit della PR assente'
                    resolved[name, branch] = selected_revision(self.repo, name, branch, head, self.source_paths)
                available = branches_for_sources({epic: specs}, resolved)[epic]
                commits = pinned_commits(resolved)
            else:
                for name, branch in specs:
                    message = self.branch_status(name or 'pn-b2b-client', branch)
                    if message.startswith('Presente'):
                        available.append((name, branch))
                    elif message.startswith('ATTENZIONE: branch assente'):
                        missing.append((name, branch))
                    else:
                        return 'NON DISPONIBILE: confronto input richiede tutti i checkout'
            current = input_fingerprint(self.repo, generator / 'config.yaml', epic,
                                        available, self.source_paths, missing, commits=commits)
            if current == state.get('input'):
                return 'input allineati allo stato salvato'
            return 'DA VERIFICARE: input cambiati; non implica scenari modificati'
        except (ImportError, ValueError, TypeError, RuntimeError, OSError, yaml.YAMLError, subprocess.SubprocessError) as exc:
            return 'NON DISPONIBILE: confronto input: ' + str(exc)
        finally:
            sys.path.pop(0)

    def pr_index(self, name):
        # gh paginates internally. Read the repository once, not once per QA
        # branch; cache failures too, so a network outage is not retried N times.
        if name not in self.pr_indexes:
            try:
                prs = json.loads(run('gh', 'pr', 'list', '--repo', f'pagopa/{name}',
                                     '--base', 'develop', '--state', 'open', '--limit', '1000',
                                     '--json', 'url,isDraft,reviewDecision,headRefName,headRefOid,isCrossRepository'))
                if not isinstance(prs, list):
                    raise ValueError('Elenco PR non valido')
                index = {}
                for pr in prs:
                    if not pr['isCrossRepository']:
                        index.setdefault(pr['headRefName'], []).append(pr)
                self.pr_indexes[name] = (index, len(prs) >= 1000, None)
            except (ValueError, OSError, KeyError, TypeError, subprocess.TimeoutExpired) as exc:
                self.pr_indexes[name] = ({}, False, 'NON DISPONIBILE: GitHub: ' + str(exc))
        return self.pr_indexes[name]

    def pr_status(self, name, branch):
        if not self.github:
            return 'NON DISPONIBILE: usare --github per leggere GitHub'
        index, limited, failure = self.pr_index(name)
        if failure:
            return failure
        key = ('pr', name, branch)
        if key not in self.cache:
            try:
                prs = index.get(branch, [])
                labels = []
                for pr in prs:
                    decision = {'APPROVED': 'PR approvata', 'CHANGES_REQUESTED': 'PR con modifiche richieste',
                                'REVIEW_REQUIRED': 'PR pronta per review, ancora senza approvazione'}.get(
                                    pr.get('reviewDecision'), 'PR pronta per review, esito non disponibile')
                    labels.append(f'{"PR in Draft" if pr.get("isDraft") else decision}. [Leggi PR]({pr["url"]})')
                self.cache[key] = ('; '.join(labels) if labels else
                                   'NON DISPONIBILE: elenco PR limitato' if limited else 'PR non presente')
            except (ValueError, OSError, KeyError, TypeError, subprocess.TimeoutExpired) as exc:
                self.cache[key] = 'NON DISPONIBILE: GitHub: ' + str(exc)
        return self.cache[key]

    def merged_status(self, name, branch):
        key = ('merged', name, branch)
        if key not in self.cache:
            try:
                query = urlencode(dict(base='develop', state='closed', head=f'pagopa:{branch}', per_page=100))
                pages = json.loads(run('gh', 'api', '--paginate', '--slurp', f'repos/pagopa/{name}/pulls?{query}'))
                if not isinstance(pages, list) or not pages or not all(isinstance(page, list) for page in pages):
                    raise ValueError('Elenco PR non valido')
                pull = latest_merged_pull((pr for page in pages for pr in page), name, branch)
                self.cache[key] = self.merged_label(pull) if pull else 'PR non presente'
            except (ValueError, OSError, KeyError, TypeError, subprocess.TimeoutExpired) as exc:
                self.cache[key] = 'NON DISPONIBILE: GitHub: ' + str(exc)
        return self.cache[key]

    @staticmethod
    def merged_label(pr):
        from zoneinfo import ZoneInfo
        day = datetime.fromisoformat(pr['merged_at']).astimezone(ZoneInfo('Europe/Rome'))
        return f'PR integrata su `develop` il {day:%d/%m/%Y}. [Leggi PR]({pr["html_url"]})'

    def repository_mismatch(self, item, epic, branch, names):
        """Resolve only a uniquely attributable QA branch or internal PR."""
        if (not self.github or len(names) != 1
                or not isinstance(epic, str) or not EPIC.fullmatch(epic)
                or not re.search(rf'(?<![A-Za-z0-9]){epic}(?![A-Za-z0-9])', branch)):
            return None
        declared = names[0]
        other = next(name for name in SUPPORTED if name != declared)
        if any(self.branch_cards.get((repo, branch), set()) - {epic} for repo in SUPPORTED):
            return None
        status = self.branch_status(declared, branch)
        if not status.startswith('ATTENZIONE: branch assente'):
            return None
        if (self.pr_status(declared, branch) != 'PR non presente'
                or self.merged_status(declared, branch) != 'PR non presente'):
            return None
        evidence = self.pr_status(other, branch)
        if evidence == 'PR non presente':
            evidence = self.merged_status(other, branch)
        if evidence.startswith('PR ') and '[Leggi PR](' in evidence:
            return other, evidence
        if self.branch_status(other, branch).startswith('Presente'):
            return other, evidence
        return None

    def workflow_status(self):
        lines = ['**Generatori — ultime esecuzioni su develop**', '']
        if not self.github:
            return lines + ['Esiti delle run non disponibili offline; usare `--github`.', '']
        for workflow, label in (('generate-pst.yml', 'Generate PST'), ('sdp-generator.yml', 'Generate SDP')):
            try:
                runs = json.loads(run('gh', 'run', 'list', '--repo', 'pagopa/pn-b2b-client',
                                      '--workflow', workflow, '--branch', 'develop', '--limit', '1',
                                      '--json', 'status,conclusion,createdAt,url'))
                if not runs:
                    lines.append(f'- **{label}:** nessuna esecuzione trovata.')
                else:
                    item = runs[0]
                    if item['status'] == 'completed':
                        outcome = {'success': 'ultima esecuzione riuscita', 'failure': 'ultima esecuzione fallita',
                                   'cancelled': 'ultima esecuzione annullata', 'timed_out': 'ultima esecuzione scaduta',
                                   'skipped': 'ultima esecuzione saltata'}.get(item.get('conclusion'), 'esito non disponibile')
                    else:
                        outcome = 'esecuzione in corso o in attesa; esito non ancora disponibile'
                    lines.append(f'- **{label}:** {outcome} ({cell(item["createdAt"])}). [Apri run]({item["url"]})')
            except (ValueError, OSError, KeyError, TypeError, subprocess.TimeoutExpired) as exc:
                lines.append(f'- **{label}:** dati non disponibili: {cell(exc)}')
        return lines + ['', 'Le run sono del workflow complessivo: non certificano la singola release.', '']

    def render(self, product=None, version=None):
        try:
            return self.render_report(product, version)
        finally:
            if self.branch_activity:
                self.branch_activity.close()

    def render_report(self, product, version):
        lines = ['# Release Recap', '',
                 f'Generato: {datetime.now().astimezone().isoformat(timespec="seconds")}.', '']
        if self.github and os.getenv('RECAP_SDP_DIAGNOSTICS') == 'true':
            self.sdp_notices.clear()
            self.sdp_failures = latest_failures(run, scheduled=os.getenv('GITHUB_EVENT_NAME') == 'schedule',
                                                notices=self.sdp_notices)
        self.schedule_counts.clear()
        self.branch_cards.clear()
        if self.has_schedule or self.branch_activity:
            for path in sorted((self.repo / 'releases').glob('*/*.y*ml')):
                try:
                    data = read_manifest(path)
                    release = data.get('release') if isinstance(data, dict) else None
                    if (not isinstance(release, dict) or not isinstance(release.get('status'), str)
                            or release['status'] not in ACTIVE):
                        continue
                    for item in release.get('work-items', []):
                        if not isinstance(item, dict):
                            continue
                        if self.has_schedule and isinstance(item.get('id'), str):
                            self.schedule_counts[path.parent.name, item['id'].upper()] += 1
                        epic = item.get('qa_epic')
                        if self.branch_activity and isinstance(epic, str) and EPIC.fullmatch(epic):
                            branch = item.get('branch') or f'feature/{epic}'
                            if isinstance(branch, str):
                                for name in repositories(item, legacy_default=True):
                                    self.branch_cards.setdefault((name, branch), set()).add(epic)
                except (ValueError, TypeError, OSError, yaml.YAMLError):
                    continue
        selected = 0
        for name in ((product,) if product else ('interop', 'send')):
            folder = self.repo / 'releases' / name
            paths = sorted([*folder.glob('*.yaml'), *folder.glob('*.yml')])
            for path in paths:
                if version and path.stem != version:
                    continue
                try:
                    data = read_manifest(path)
                    release = data.get('release') if isinstance(data, dict) else None
                    if not isinstance(release, dict):
                        raise ValueError('release deve essere una mappa')
                    if not isinstance(release.get('status'), str):
                        raise ValueError('release.status deve essere una stringa')
                    if release['status'] not in ACTIVE:
                        if version:
                            lines.extend([f'## {name.upper()} {cell(path.stem)}', '',
                                          f'Release esclusa: stato {cell(release.get("status"))}.', ''])
                            selected += 1
                        continue
                    selected += 1
                    lines.extend(self.release_lines(name, path, release))
                except (ValueError, OSError, yaml.YAMLError) as exc:
                    lines.extend([f'## Manifest {cell(path.relative_to(self.repo))}', '',
                                  f'ATTENZIONE: impossibile leggere il manifest: {cell(exc)}', ''])
        if not selected:
            lines.extend(['Nessuna release attiva trovata per la selezione.', ''])
        return '\n'.join(lines + self.workflow_status() + [
            'Recap informativo: manifest dal workspace, presenza di branch e PST dai riferimenti Git locali.',
            'PST disponibile non significa PST approvato. Le approvazioni riportate riguardano le PR dei feature file.',
            'Il manifest indica le risorse e la stima. Il calendario riporta la pianificazione aggiornata. PR non presente indica nessuna PR aperta verso develop.',
            'L’integrità è controllata sullo stato salvato; l’allineamento agli input richiede `--check-inputs`.', ''])

    def pst_summary(self, epic, status):
        details = self.pst_status(epic, status)
        # Keep the diagnostics that need attention; routine checks belong to
        # the recap's footer rather than being repeated on every Epic.
        details = details.replace('[PST disponibile]', '[Leggi PST]')
        details = details.replace('ATTENZIONE: PST assente nello snapshot pst-output', 'PST non disponibile')
        details = details.replace('ATTENZIONE: sezione Warning presente nel PST', 'PST con warning da verificare')
        hidden = {'integrità verificata', 'allineamento input non verificato',
                  'aggiornamento automatico PST non previsto in questa fase'}
        parts = [part for part in details.split('; ') if part not in hidden]
        if parts and parts[0].startswith('[Leggi PST]'):
            link = parts.pop(0)
            parts.append(link)
            if not any('PST con warning' in part for part in parts):
                parts.insert(0, 'PST disponibile')
        return '; '.join(parts)

    def release_lines(self, product, path, release):
        version = release.get('version') or path.stem
        lines = [f'**{product.upper()} {cell(version)} — elementi da verificare**', '',
                 f'Stato: {cell(release["status"])}.', '',
                 sdp_link(product.upper(), version), '']
        outcome = self.sdp_failures.get(f'releases/{product}/{path.name}')
        if outcome:
            lines.extend([alert(outcome, release), ''])
        if self.sdp_notices:
            lines.extend(['**🟠 Generate SDP** ' + ' '.join(self.sdp_notices), ''])
        summary_index = len(lines)
        schedule, warning, source = self.calendar(product)
        if source:
            lines += [source, '']
        if not schedule and not warning:
            lines += ['Calendario non richiesto.', '']
        if warning:
            lines += [f'Calendario NON DISPONIBILE: {cell(warning)}', '']
        if schedule:
            lines += [f'Calendario letto: {schedule.covered[0]:%d/%m/%Y}–{schedule.covered[-1]:%d/%m/%Y}. '
                      'Il recap usa la prima data pianificata per la realizzazione dei test come data di avvio. '
                      'Il calendario non conferma il completamento dei test.', '']
            if not schedule.start and not schedule.end:
                lines += ['Periodo non limitato: il confronto include tutte le allocazioni del foglio, anche storiche. '
                          'Usare i filtri di periodo se il riferimento Prodotto è riutilizzato.', '']
            lines += [f'- Calendario: {cell(warning)}' for warning in dict.fromkeys(schedule.warnings)]
            lines.append('')
        if release.get('product') and release['product'] != product.upper():
            lines += ['ATTENZIONE: product del manifest diverso dalla cartella.', '']
        items = release.get('work-items', [])
        if not isinstance(items, list):
            return lines + ['ATTENZIONE: work-items non è una lista.', '']
        # Count manifest work items before filtering. Execution-only overlaps NRT.
        manifest_items = [item for item in items if isinstance(item, dict)]
        release_total = len(manifest_items)
        def item_calendar(item):
            issue = item.get('id')
            if isinstance(issue, str) and self.schedule_counts[product, issue.upper()] <= 1:
                return schedule
            return None

        execution_items = [item for item in manifest_items if execution_only(item, item_calendar(item))]
        missing_size = sum(item.get('size') is None for item in execution_items)
        execution_nrt = sum(map(nrt_only, execution_items))
        nrt_count = sum(map(nrt_only, manifest_items))
        items = [item for item in items if not nrt_only(item)]
        if self.jira:
            from jira_status import read_statuses
            keys = {item.get('qa_epic') for item in items if isinstance(item, dict)
                    and isinstance(item.get('qa_epic'), str)}
            self.jira_statuses.update(read_statuses(keys - self.jira_statuses.keys()))
        future_count = 0
        unplanned = set()
        visible = []
        for item in items:
            if isinstance(item, dict) and schedule:
                issue, epic = item.get('id'), item.get('qa_epic')
                status = self.jira_statuses.get(epic) if isinstance(epic, str) else None
                if (isinstance(issue, str) and ISSUE.fullmatch(issue)
                        and self.schedule_counts[product, issue.upper()] <= 1
                        and (status or {}).get('category') != 'done'):
                    start = schedule.planned_start(item)
                    # Review can start before the first date in the updated plan.
                    review_plan = jira_state(status) in REVIEW_STATES and not execution_only(item, schedule)
                    if start and start > schedule.today and not review_plan:
                        future_count += 1
                        continue
                    if start is None:
                        unplanned.add(issue)
            visible.append(item)
        items = visible
        categories = Counter()
        for item in items:
            if isinstance(item, dict):
                key = item.get('qa_epic')
                status = self.jira_statuses.get(key) if isinstance(key, str) else None
                categories[(status or {}).get('category')] += 1
        total = sum(categories.values())
        unknown = total - sum(categories[k] for k in ('done', 'indeterminate', 'new'))
        summary = (f'Work item: **{total}** · Completati {categories["done"]} · '
                   f'In corso {categories["indeterminate"]} · To Do {categories["new"]}')
        if unknown:
            summary += f' · Stato non disponibile {unknown}'
        affected = {item.get('qa_epic') for item in manifest_items
                    if str(item.get('qa_epic')) in self.generation_issues}
        if affected:
            areas = {'PST' if self.generation_issues[key]['stage'] == 'PST' else 'Xray' for key in affected}
            label = 'PST/Xray' if len(areas) > 1 else next(iter(areas))
            summary += f'\n🔴 Anomalie {label} · **{len(affected)}** Epic'
        traced = {item.get('qa_epic') for item in manifest_items
                  if str(item.get('qa_epic')) in self.trace_issues}
        if traced:
            rows = [row for key in traced for row in self.trace_issues[key]['trace']]
            noun = 'scenario' if len(rows) == 1 else 'scenari'
            summary += f'\n{self.trace_marker(rows)} Tracciabilità · **{len(rows)}** {noun} su **{len(traced)}** Epic'
        lines[summary_index:summary_index] = [summary, '']
        validation = validation_start(release)
        identities = Counter((item.get('id'), item.get('qa_epic')) for item in items
                             if isinstance(item, dict) and isinstance(item.get('id'), str)
                             and isinstance(item.get('qa_epic'), str) and item['qa_epic'])
        for pair, count in identities.items():
            if count > 1:
                lines.append(f'- ATTENZIONE: coppia work item / QA Epic duplicata: {cell(pair[0])} / {cell(pair[1])}.')
        seen = set()
        other_allocations = {}
        pl_lines = []
        repo_notes = []
        completed_notes = []
        planned_items = []
        note_positions = []
        daily_cards = {pair: set(keys) for pair, keys in self.branch_cards.items()}
        last_assignee = None
        for item in sorted(items, key=assignee_sort_key):
            if not isinstance(item, dict):
                lines.append('- Voce work item non valida nel manifest.')
                continue
            issue, epic = item.get('id'), item.get('qa_epic')
            issue_text = issue if isinstance(issue, str) and ISSUE.fullmatch(issue) else 'ATTENZIONE: id assente o non valido'
            planning = planning_summary(item, item_calendar(item))
            people, _, effort = planning.rpartition(' · ')
            people = people.replace(' (TA)', '').replace(' (TM)', '')
            effort = re.sub(r'^effort previsto: (.+)$', r'Effort previsto: **\1**', effort)
            effort = effort[:1].upper() + effort[1:]
            branch = item.get('branch') or f'feature/{epic}'
            try:
                names = repositories(item, legacy_default=True) if isinstance(branch, str) else ()
            except ValueError:
                names = ()
            mismatch = self.repository_mismatch(item, epic, branch, names)
            if mismatch:
                other, evidence = mismatch
                source = (f'Il manifest indica `{names[0]}`' if item.get('repo') else
                          'Repository non specificato nel manifest')
                proof = (f'La PR per `{cell(branch)}` è in `{other}`.' if '[Leggi PR](' in evidence else
                         f'Branch `{cell(branch)}` trovato in `{other}`.')
                link = f' {cell(evidence)}' if '[Leggi PR](' in evidence else ''
                repo_notes.append(
                    f'**🟠 Repository · {epic} · {issue_text} — {cell(people)}**\n'
                    f'{source}. {proof} Verifica e aggiorna `repo: {other}` nel manifest.{link}')
            if isinstance(issue, str) and issue in unplanned:
                label = epic if isinstance(epic, str) and EPIC.fullmatch(epic) else 'QA Epic da definire o non valida'
                pl_lines.append(f'**{label} · {issue_text} — {cell(people)}**')
                pl_lines.append(cell(effort))
                detail = schedule.summary(item, formatted=True, phase=release['status'])
                pl_lines.extend(cell(value) for value in detail.splitlines())
                pl_lines.extend(f'- {cell(value)}' for value in schedule.other_details(item))
                pl_lines.append('')
                continue
            assignee = assignee_sort_key(item)[:2]
            if assignee != last_assignee:
                lines.extend([f'### Assegnatario: {cell(people)}', ''])
                last_assignee = assignee
            ambiguous = isinstance(issue, str) and self.schedule_counts[product, issue.upper()] > 1
            if not isinstance(epic, str) or not EPIC.fullmatch(epic):
                extra = schedule.summary(item, ambiguous, formatted=True, phase=release['status'],
                                         validation=validation) if schedule else ''
                lines.append(f'- **{cell(issue_text)}:** {cell(planning)}; QA Epic da definire o non valida.')
                lines.extend(cell(value) for value in extra.splitlines())
                continue
            block = [f'**{epic} · {cell(issue_text)} — {cell(people)}**']
            jira_status = self.jira_statuses.get(epic)
            state = jira_state(jira_status)
            in_review = state in REVIEW_STATES
            past_preparation = in_review or state in {
                'completata', 'completato', 'done', 'completed',
                'ready for execution', 'in execution', 'pronto per l’esecuzione', "pronto per l'esecuzione",
                'in esecuzione',
            }
            block.append(f'Stato Jira: **{cell(jira_status["name"])}**.' if jira_status
                         else 'Stato Jira non disponibile.')
            if schedule:
                detail = schedule.summary(item, ambiguous, formatted=True, phase=release['status'],
                                          category=(jira_status or {}).get('category'), validation=validation,
                                          past_preparation=past_preparation, in_review=in_review)
                detail_lines = detail.splitlines()
                if detail_lines and detail_lines[0].startswith('pianificato '):
                    block.append(f'{cell(effort)} · {cell(detail_lines.pop(0))}')
                else:
                    block.append(cell(effort) + '.')
                block.extend(cell(value) for value in detail_lines)
                if not ambiguous:
                    extra = schedule.other_details(item)
                    if extra:
                        other_allocations[f'{epic} · {issue_text}'] = extra
            else:
                block.append(cell(effort) + '.')
            if epic in affected:
                block.append(self.generation_alert(epic))
                affected.discard(epic)
            if epic in traced:
                block.append(self.trace_alert(epic))
                traced.discard(epic)
            if without_branch(item):
                block.append('Verifica senza branch · PR e PST non previsti.')
                pst = None
            else:
                pst = self.pst_summary(epic, release['status'])
            if pst and self.generation_issues.get(epic, {}).get('stage') == 'PST':
                pst = pst.replace('PST disponibile', 'PST precedente').replace('[Leggi PST]', '[Leggi PST precedente]')
            if mismatch:
                block.append(f'🟠 {source}. {proof}')
                names = (other,)
            category = (jira_status or {}).get('category')
            planned_today = (schedule and not past_preparation and not ambiguous
                             and release['status'] == 'in-progress' and schedule.preparation_today(item))
            due_today = (planned_today and category in ('new', 'indeterminate')
                         and schedule.preparation_due_today(item))
            check_push = planned_today and (category == 'indeterminate' or due_today)
            has_pr = False
            pst_errors = []
            daily_activity = []
            all_merged = bool(names)
            missing = []
            if not names and pst is not None:
                block.append(f'repo o branch non valido; {cell(pst)}.')
            started = (schedule and not ambiguous and release['status'] == 'in-progress'
                       and (jira_status or {}).get('category') != 'done'
                       and (schedule.preparation_start(item) or schedule.today) < schedule.today)
            for name in names:
                multi = len(names) > 1
                status = self.branch_status(name, branch)
                if mismatch:
                    pr_text = evidence
                else:
                    pr_text = self.pr_status(name, branch) if self.github else ''
                    if pr_text == 'PR non presente' and (multi or started or check_push or category == 'done'):
                        pr_text = self.merged_status(name, branch)
                if pr_text == 'PR non presente':
                    missing.append(name)
                has_pr |= '[Leggi PR](' in pr_text
                merged = pr_text.startswith('PR integrata')
                all_merged = all_merged and merged
                unresolved = (not multi and not item.get('repo') and not mismatch
                              and not status.startswith('Presente') and pr_text == 'PR non presente')
                if unresolved and self.github:
                    repo_notes.append(f'**🟠 Repository · {epic} · {issue_text} — {cell(people)}**\n'
                                      f'Repository non identificato. Verifica `repo` e il branch `{cell(branch)}` nel manifest.')
                    block.append('🟠 Repository non identificato. Verifica il manifest prima di controllare i push.')
                    continue
                if in_review and not merged and name in self.pr_indexes:
                    pulls = self.pr_indexes[name][0].get(branch, [])
                    label = f'PR in `{name}`' if multi else 'PR'
                    if any(pr.get('isDraft') for pr in pulls):
                        block.append(f'**🟠 Avanzamento · Jira indica che i test sono pronti per la revisione, '
                                     f'ma la {label} è ancora in Draft. '
                                     'Per avviare la revisione, l’autore della PR deve selezionare `Ready for review` su GitHub.**')
                    elif any(pr.get('reviewDecision') == 'CHANGES_REQUESTED' for pr in pulls):
                        block.append(f'**🟠 Avanzamento · Il reviewer ha richiesto modifiche alla {label}. '
                                     'L’autore della PR e il PL valutano se serve ripianificare la realizzazione dei test.**')
                if category == 'done' and not merged and pr_text.startswith('PR '):
                    reason = 'PR ancora aperta' if '[Leggi PR](' in pr_text else 'nessuna PR integrata trovata'
                    block.append(f'**🔴 Avanzamento · Jira completata, {reason} in `{name}`. '
                                 'Verifica l’integrazione su develop.**')
                    link = pr_text[pr_text.index('[Leggi PR]'):] if '[Leggi PR]' in pr_text else ''
                    completed_notes.append(f'• **{epic} · {issue_text} — {cell(people)}** · '
                                           f'{reason.capitalize()} in `{name}`. {cell(link)}'.rstrip())
                if merged or status.startswith('Presente'):
                    branch_text = 'branch presente' if multi and not merged else ''
                elif status.startswith('ATTENZIONE: branch assente'):
                    branch_text = f'branch `{cell(branch)}` non trovato in `{name}`'
                else:
                    branch_text = f'branch QA in `{name}` non verificabile: {cell(status)}'
                if (epic not in self.generation_issues and epic not in self.trace_issues and pst == 'PST non disponibile' and release['status'] == 'in-progress'
                        and not merged and '[Leggi PR](' in pr_text and category != 'done'
                        and self.branch_is_dedicated(name, branch)):
                    index, _, _ = self.pr_index(name)
                    prs = index.get(branch, [])
                    if len(prs) == 1:
                        details = diagnose_pr(self.git, self.checkout(name), prs[0].get('headRefOid'), epic)
                        pst_errors.extend((f'`{name}` · ' if multi else '') + line for line in details)
                parts = [branch_text, pr_text]
                if not multi and not pst_errors and not (merged and pst == 'PST non disponibile'):
                    parts.append(pst)
                prefix = f'`{name}` · ' if multi else ''
                block.append(prefix + '; '.join(cell(value) for value in parts if value) + '.')
                if not merged and self.branch_activity and self.branch_is_dedicated(name, branch):
                    activity = self.branch_activity.summarize(name, branch)
                    if activity in NO_CONTRIBUTION and not status.startswith('Presente'):
                        activity = None
                    if activity is not None and not (check_push and not due_today and not multi and activity == NO_PUSH):
                        block.append(activity)
                    if check_push and not pr_text.startswith('NON DISPONIBILE'):
                        daily_activity.append(activity)
            if names and not ambiguous and ISSUE.fullmatch(issue_text):
                planned_items.append(item)
                for name in names:
                    daily_cards.setdefault((name, branch), set()).add(epic)
            if len(names) > 1 and not pst_errors and not (all_merged and pst == 'PST non disponibile'):
                block.append(cell(pst) + '.')
            no_commits = (bool(daily_activity) and len(daily_activity) == len(names)
                          and all(value in NO_CONTRIBUTION for value in daily_activity))
            deadline_alert = None
            if due_today and names and not pst_errors:
                # A push today can contain only older commits. Prefer today's work across repositories.
                if any(re.match(r'^Push oggi · [1-9][0-9]* commit di oggi\b', value or '') for value in daily_activity):
                    evidence_text = 'GitHub mostra commit creati oggi'
                elif any(re.match(r'^Push oggi · [1-9][0-9]* commit di giorni precedenti\b', value or '')
                         for value in daily_activity):
                    evidence_text = 'oggi GitHub ha ricevuto commit creati nei giorni precedenti'
                elif has_pr:
                    evidence_text = 'la PR è presente'
                elif '[Leggi PST](' in (pst or ''):
                    evidence_text = 'il PST è disponibile'
                else:
                    evidence_text = None
                if no_commits and len(missing) == len(names) and pst == 'PST non disponibile':
                    jira = cell(jira_status['name'])
                    deadline_alert = (f'**🔴 Avanzamento · La realizzazione dei test dovrebbe concludersi oggi. '
                                      f'In Jira la QE Epic risulta ancora «{jira}». GitHub non mostra nuovi commit '
                                      'pubblicati oggi sul branch. Il PL deve verificare eventuali impedimenti.**')
                elif category == 'new' and evidence_text:
                    deadline_alert = ('**🟠 Avanzamento · La realizzazione dei test dovrebbe concludersi oggi. '
                                      f'Jira indica che la QE Epic è ancora da avviare, ma {evidence_text}. '
                                      'Il contributor deve verificare e aggiornare lo stato in Jira.**')
                elif category == 'indeterminate' and evidence_text:
                    deadline_alert = ('**🟠 Avanzamento · La realizzazione dei test dovrebbe concludersi oggi. '
                                      f'La QE Epic risulta ancora «{cell(jira_status["name"])}». Il contributor deve verificare '
                                      'il completamento e aggiornare Jira.**')
            if deadline_alert:
                block.append(deadline_alert)
            elif no_commits and category == 'indeterminate':
                block.append('**🟠 Avanzamento · Il calendario prevede la realizzazione dei test per oggi. Al momento del recap '
                             'non risultano nuovi commit pubblicati. Chi realizza i test deve pubblicare '
                             'le modifiche locali entro fine giornata.**')
            warning = None
            if pst_errors:
                message = 'PST non disponibile. Verifica i tag Gherkin.'
                if missing:
                    message += ' PR non presente in ' + ', '.join(missing) + '.'
                block.append(f'**🔴 Avanzamento · {message}**')
                block.extend(pst_errors)
            elif pst is not None and not all_merged and not (deadline_alert or '').startswith('**🔴'):
                warning = self.progress_warning(item, release['status'], 'PR non presente' if missing else '', ambiguous, product)
            if warning and missing and len(names) > 1:
                warning = warning.replace('PR non presente', 'PR non presente in ' + ', '.join(missing))
            if warning:
                block.append(cell(warning))
            identity = '\n'.join(block)
            if identity not in seen:
                lines.extend(block + [''])
                note_positions.append((len(lines) - 1, epic))
                seen.add(identity)
        for epic in sorted(affected | traced):
            lines.append(f'**{epic}**')
            if epic in affected:
                lines.append(self.generation_alert(epic))
            if epic in traced:
                lines.append(self.trace_alert(epic))
            lines.append('')
        if not items:
            lines.append('- Nessun work item da mostrare nel recap.')
        if other_allocations:
            lines += ['**Dettaglio altre allocazioni — escluse dal confronto**', '']
            for label, details in other_allocations.items():
                lines.append(f'**{cell(label)}**')
                lines.extend(f'- {cell(detail)}' for detail in details)
                lines.append('')
        if release_total:
            lines += ['**Principal Lead · Riepilogo release**', '']
            if schedule:
                if unplanned:
                    lines.append(f'**Attività da pianificare: {len(unplanned)}**. '
                                 'Verifica le assegnazioni e aggiorna il calendario per le attività elencate sotto.')
                else:
                    lines.append('Nessuna attività da pianificare nel periodo verificato.')
            else:
                lines.append('Calendario non verificato. Il recap include anche le attività con avvio futuro.')
            lines += ['', f'**Attività in release: {release_total}**',
                      f'• Solo test di non regressione (NRT), fuori dal recap: **{nrt_count}**.']
            if schedule:
                lines.append(f'• Pianificate con avvio futuro, fuori dal recap: **{future_count}**.')
                lines.append(f'• Nel recap di oggi: **{total}** '
                             f'({total - len(unplanned)} nella sezione degli assegnatari e {len(unplanned)} da pianificare).')
            else:
                lines.append(f'• Nel recap di oggi: **{total}**.')
            lines += ['', f'**Solo esecuzione: {len(execution_items)} su {release_total}** '
                      f'({len(execution_items) - missing_size} con stima zero, {missing_size} senza stima).']
            if execution_items:
                lines.append('Il totale della release comprende già queste attività. '
                             f'Quelle con soli test NRT sono **{execution_nrt}**.')
            lines.append('')
        if release['status'] == 'in-progress' and self.branch_activity and schedule:
            item_notes = {}
            adherence = contributor_summary(schedule, self.branch_activity, planned_items, daily_cards,
                                           item_notes=item_notes)
            if adherence:
                lines[summary_index] += '\n' + adherence[0]
                lines.extend(adherence)
                for index, epic in reversed(note_positions):
                    if epic in item_notes:
                        lines[index:index] = [cell(note) for note in item_notes[epic]]
        if repo_notes:
            lines += ['**Repository da verificare nel manifest**', '', *repo_notes, '']
        if pl_lines:
            lines += ['**Attività da pianificare**', '', *pl_lines]
        if completed_notes:
            lines += ['**Attività completate da verificare**', '', *completed_notes, '']
        return lines + ['']


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument('--product', choices=('send', 'interop'))
    parser.add_argument('--release', help='Nome del manifest senza estensione; richiede --product')
    parser.add_argument('--source-repo', action='append', default=[], metavar='NAME=PATH')
    parser.add_argument('--github', action='store_true', help='Legge PR e run tramite gh, senza scritture')
    parser.add_argument('--jira', action='store_true', help='Legge gli stati QA Epic (JIRA_CLOUD_ID e JIRA_API_TOKEN)')
    parser.add_argument('--check-inputs', action='store_true', help='Confronta anche il fingerprint input PST (può essere costoso)')
    parser.add_argument('--send-slack', action='store_true', help='Pubblica un nuovo thread Slack per release, con attività come risposte')
    parser.add_argument('--slack-channel', default='C0CNVGFFP8T', help='ID canale Slack (default: canale di prova)')
    parser.add_argument('--schedule', action='store_true', help='Legge anche il calendario Google Sheets in sola lettura')
    parser.add_argument('--schedule-credentials', type=Path, help='JSON service account o drive-….env Gateboard (abilita il calendario)')
    parser.add_argument('--spreadsheet', help='Documento alternativo per il prodotto selezionato')
    parser.add_argument('--sheet', help='Nome alternativo della scheda di allocazione')
    parser.add_argument('--schedule-from', type=date.fromisoformat, help='Limita il calendario da AAAA-MM-GG')
    parser.add_argument('--schedule-to', type=date.fromisoformat, help='Limita il calendario fino a AAAA-MM-GG')
    args = parser.parse_args(argv)
    if args.spreadsheet and not args.product:
        parser.error('--spreadsheet richiede --product per selezionare un documento alternativo')
    if args.release and (not args.product or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]*', args.release)):
        parser.error('--release richiede --product e un nome manifest valido')
    if args.schedule_from and args.schedule_to and args.schedule_from > args.schedule_to:
        parser.error('--schedule-from deve precedere --schedule-to')
    if (args.schedule_from or args.schedule_to) and not (args.schedule or args.schedule_credentials):
        parser.error('I limiti del calendario richiedono --schedule o --schedule-credentials')
    paths = {}
    for override in args.source_repo:
        name, separator, path = override.partition('=')
        if name != 'qe_suit' or not separator or not path:
            parser.error('--source-repo richiede qe_suit=PATH')
        paths[name] = Path(path).resolve()
    repo = args.repo.resolve()
    if not (repo / 'releases').is_dir():
        parser.error('Directory releases non trovata')
    token = None
    if args.send_slack:
        token = os.environ.get('SLACK_BOT_TOKEN')
        if not token:
            if not sys.stdin.isatty():
                parser.error('--send-slack richiede SLACK_BOT_TOKEN o un terminale interattivo')
            token = getpass.getpass('Token del bot Slack (input nascosto): ')
    load_calendar = None
    if args.schedule or args.schedule_credentials:
        from schedule import DEFAULT_SHEET, DEFAULT_SPREADSHEET, read_rows, Schedule
        from zoneinfo import ZoneInfo
        today = datetime.now(ZoneInfo('Europe/Rome')).date()
        sheet = args.sheet or DEFAULT_SHEET

        @cache
        def shared_calendar():
            spreadsheet = args.spreadsheet or DEFAULT_SPREADSHEET
            people = []
            prefixes = {'PN', 'PIN', 'QA'}
            # A single cell can split a day across products even in a filtered recap.
            products = (args.product,) if args.spreadsheet else ('interop', 'send')
            for path in sorted(p for product in products for p in (repo / 'releases' / product).glob('*.y*ml')):
                try:
                    data = read_manifest(path)
                    release = data.get('release', {}) if isinstance(data, dict) else {}
                    for item in release.get('work-items', []):
                        if isinstance(item.get('id'), str) and ISSUE.fullmatch(item['id']):
                            prefixes.add(item['id'].rsplit('-', 1)[0])
                        for person in (item.get('resources') or []):
                            if isinstance(person, dict) and isinstance(person.get('name'), str):
                                people.append(person['name'])
                except (ValueError, AttributeError, TypeError, OSError, yaml.YAMLError):
                    continue
            try:
                rows = read_rows(args.schedule_credentials, spreadsheet, sheet)
                schedule = Schedule(rows, people, args.schedule_from, args.schedule_to, today, prefixes)
            except ValueError as exc:
                return None, str(exc), None
            source = ('Calendario: [Allocazione risorse]'
                      f'(https://docs.google.com/spreadsheets/d/{spreadsheet}/edit) · {cell(sheet)}')
            return schedule, None, source

        def load_calendar(product):
            return shared_calendar()

    report = Recap(repo, paths, args.github, args.check_inputs,
                   load_calendar=load_calendar,
                   jira=args.jira or bool(os.getenv('JIRA_CLOUD_ID') and os.getenv('JIRA_API_TOKEN'))).render(args.product, args.release)
    print(report)
    if args.send_slack:
        from slack_payload import send_release_threads
        try:
            roots = send_release_threads(report, args.slack_channel, token)
        except ValueError as exc:
            print(str(exc), file=sys.stderr)
            return 1
        print(f'Pubblicati {len(roots)} thread nel canale Slack {args.slack_channel}.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
