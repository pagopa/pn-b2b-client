"""Daily Git authors and PR events across the QE repositories."""
import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from itertools import batched
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from zoneinfo import ZoneInfo

import yaml

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'tools'))
from qe_core.manifest import read_manifest
from qe_core.validation import ISSUE_KEY
from release_repositories import repositories, SUPPORTED
from release_recap.jira_status import read_issue_statuses

ROME = ZoneInfo('Europe/Rome')
ISSUE = re.compile(rf'(?<![A-Za-z0-9])({ISSUE_KEY.pattern})(?![A-Za-z0-9])')
EXCLUDED = {'francescosinopoli', 'pn-pagopa-github-bot'}
ACTIVE = {'planned', 'in-progress', 'execution'}


def bounds(day):
    return tuple(datetime.combine(d, time.min, ROME) for d in (day, day + timedelta(days=1)))


def index_releases(folder):
    index = defaultdict(set)
    files = sorted(folder.glob('*/*.yaml'))
    if not files:
        raise ValueError('Manifest assenti')
    for path in files:
        try:
            release = read_manifest(path)['release']
        except (ValueError, yaml.YAMLError) as exc:
            raise ValueError(f'Manifest non valido in {path}: {exc}') from exc
        if release['status'] in {'closed', 'draft'}:
            continue
        if release['status'] not in ACTIVE:
            raise ValueError(f'Stato release non valido in {path}')
        label = f'{path.parent.name.upper()} {path.stem}'
        for item in release['work-items']:
            for repo in repositories(item, legacy_default=True):
                for key in (item['id'], item.get('qa_epic')):
                    if key:
                        index[repo, key].add(label)
                if item.get('branch'):
                    index[repo, 'refs/heads/' + item['branch']].add(label)
    return index


@dataclass(frozen=True)
class Event:
    repo: str
    login: str
    kind: str
    ref: str
    keys: tuple
    branch: str = ''
    added: int = 0
    removed: int = 0


def category(event, index, verified):
    labels = set(index.get((event.repo, 'refs/heads/' + event.branch), ()))
    for key in event.keys:
        labels.update(index.get((event.repo, key), ()))
    if labels:
        return 'In Release · ' + ' / '.join(sorted(labels))
    if not event.keys:
        return 'Untracked'
    if any(verified.get(key) for key in event.keys):
        return 'Out of Release'
    return 'Jira non verificabile'


def command(args, env=None):
    return subprocess.run(args, env=env, text=True, errors='replace', capture_output=True,
                          timeout=90, check=True).stdout


def github(repo, *args):
    env = os.environ.copy()
    token = env.pop('QE_SUIT_TOKEN', None)
    if repo == 'qe_suit' and token:
        env['GH_TOKEN'] = token
    try:
        return json.loads(command(['gh', 'api', *args], env))
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, ValueError):
        # Keep the query, tokens and raw API response out of the workflow logs.
        endpoint = args[0].split('?')[0]
        raise RuntimeError(f'Lettura GitHub fallita per {repo} ({endpoint}). '
                           'Controllare accesso, permessi e limiti API.') from None


def authors(repo, shas):
    # Only Git object IDs enter the GraphQL document. Resolve users in batches.
    result = {}
    for batch in batched(shas, 50):
        fields = ' '.join(
            f'c{i}:object(oid:"{sha}"){{... on Commit{{author{{user{{login}}}}}}}}'
            for i, sha in enumerate(batch))
        query = f'query{{repository(owner:"pagopa",name:"{repo}"){{{fields}}}}}'
        response = github(repo, 'graphql', '-f', 'query=' + query)
        if response.get('errors'):
            raise ValueError('GitHub GraphQL incompleto')
        objects = response['data']['repository']
        for i, sha in enumerate(batch):
            author = (objects[f'c{i}'] or {}).get('author') or {}
            result[sha] = (author.get('user') or {}).get('login')
    return result


def git(path, *args):
    return command(['git', '-C', str(path), *args])


def lines(path, sha):
    stats = git(path, 'show', '--format=', '--numstat', '--find-renames', sha)
    added = removed = 0
    for line in stats.split('\n'):
        if line and not line.startswith('-'):
            plus, minus, _ = line.split('\t', 2)
            added += int(plus)
            removed += int(minus)
    return added, removed


def commits(repo, path, start, end, warnings):
    # One traversal deduplicates commits reachable from multiple remote branches.
    history = git(path, 'log', '--remotes=origin', '--no-merges', '--format=%H%x00%an%x00%s',
                  f'--since-as-filter={int(start.timestamp())}', f'--until={int(end.timestamp()) - 1}')
    subjects = {}
    for row in history.split('\n'):
        if row:
            sha, name, subject = row.split('\0', 2)
            if not name.lower().endswith('[bot]') and name.lower() != 'pn-pagopa-github-bot':
                subjects[sha] = subject
    identities = authors(repo, subjects)
    for sha, subject in subjects.items():
        login = identities[sha]
        if not login:
            warnings[f'{repo} · commit senza account GitHub associato'] += 1
            continue
        if excluded(login):
            continue
        keys = set(ISSUE.findall(subject))
        branch = ''
        if not keys:
            # Do not infer a feature from a commit inherited from develop.
            merged = git(path, 'branch', '-r', '--contains', sha, '--list', 'origin/develop')
            if not merged.strip():
                refs = git(path, 'for-each-ref', '--contains', sha, '--format=%(refname:strip=3)',
                           'refs/remotes/origin').splitlines()
                candidates = set(refs) - {'HEAD', 'main', 'master'}
                if len(candidates) == 1:
                    branch = candidates.pop()
                    keys.update(ISSUE.findall(branch))
        yield Event(repo, login, 'commit', sha, tuple(sorted(keys)), branch, *lines(path, sha))


def excluded(login):
    return login.lower() in EXCLUDED or login.lower().endswith('[bot]')


def pages(repo, endpoint):
    separator = '&' if '?' in endpoint else '?'
    page = 1
    while True:
        data = github(repo, f'repos/pagopa/{repo}/{endpoint}{separator}per_page=100&page={page}')
        if not isinstance(data, list):
            raise ValueError('Risposta GitHub non valida')
        yield from data
        if len(data) < 100:
            return
        page += 1


def pull_events(repo, start, end, warnings):
    seen = set()
    for pr in pages(repo, 'pulls?state=all&sort=updated&direction=desc'):
        if datetime.fromisoformat(pr['updated_at']) < start:
            break
        number = pr['number']
        if number in seen:
            continue
        seen.add(number)
        branch = pr['head']['ref']
        keys = tuple(sorted(set(ISSUE.findall(branch + ' ' + pr['title']))))

        def event(user, kind):
            login = (user or {}).get('login')
            if not login:
                warnings[f'{repo} · eventi PR senza account'] += 1
            elif user.get('type') != 'Bot' and not excluded(login):
                yield Event(repo, login, kind, str(number), keys, branch)

        for field, kind in [('created_at', 'PR aperta'), ('merged_at', 'PR integrata')]:
            if pr[field] and start <= datetime.fromisoformat(pr[field]) < end:
                yield from event(pr['user'], kind)
        if datetime.fromisoformat(pr['created_at']) >= end:
            continue
        reviewers = set()
        for review in pages(repo, f'pulls/{number}/reviews'):
            stamp = review.get('submitted_at')
            if not stamp or not start <= datetime.fromisoformat(stamp) < end:
                continue
            user = review.get('user') or {}
            login = user.get('login')
            if login in reviewers or (login and login == (pr['user'] or {}).get('login')):
                continue
            reviewers.add(login)
            yield from event(user, 'Review')


@dataclass
class Activity:
    commits: int = 0
    added: int = 0
    removed: int = 0
    reviews: int = 0
    links: list = field(default_factory=list)

    def record(self, event):
        if event.kind == 'commit':
            self.commits += 1
            self.added += event.added
            self.removed += event.removed
        else:
            if event.kind == 'Review':
                self.reviews += 1
            url = f'https://github.com/pagopa/{event.repo}/pull/{event.ref}'
            self.links.append(f'[{event.kind} #{event.ref}]({url})')

    def stats(self):
        return f'{self.commits} commit · +{self.added} / −{self.removed}'


def render(day, events, index, verified, warnings):
    people = defaultdict(lambda: defaultdict(Activity))
    totals = Counter()
    for e in events:
        group = category(e, index, verified)
        issue = ', '.join(e.keys) or 'senza chiave'
        people[e.login][group, e.repo, issue].record(e)
        totals[e.kind] += 1
    output = [f'# Generate Contribution Report · {day} · Europe/Rome',
              f'pn-b2b-client + qe_suit · Contributor {len(people)} · Commit {totals["commit"]} · '
              f'PR aperte nel giorno {totals["PR aperta"]} · PR integrate {totals["PR integrata"]} · '
              f'Review {totals["Review"]}']
    output.extend(f'⚠️ {msg} · {count}' for msg, count in sorted(warnings.items()))
    if not people and not warnings:
        output.append('Nessuna attività rilevata nei due repository.')
    for login, rows in sorted(people.items(), key=lambda pair: pair[0].lower()):
        output.append(f'### 👤 {login}')
        summary = Activity()
        for (group, repo, issue), row in sorted(rows.items()):
            summary.commits += row.commits
            summary.added += row.added
            summary.removed += row.removed
            summary.reviews += row.reviews
            prefix = f'**{group}** · `{repo}` · {issue}'
            if row.commits:
                output.append(f'{prefix} · {row.stats()}')
            for link in sorted(row.links):
                output.append(f'{prefix} · {link}')
        output.append(f'**Totale** · {summary.stats()} · {summary.reviews} review')
    return '\n\n'.join(output)


def generate(day, paths):
    start, end = bounds(day)
    index = index_releases(ROOT / 'releases')
    events = []
    warnings = Counter()
    for repo in SUPPORTED:
        events.extend(commits(repo, paths[repo], start, end, warnings))
        events.extend(pull_events(repo, start, end, warnings))
    unknown = {key for e in events if category(e, index, {}) == 'Jira non verificabile' for key in e.keys}
    verified = read_issue_statuses(unknown)
    if unknown:
        missing = sum(not verified.get(key) for key in unknown)
        if missing:
            warnings['Chiavi Jira non verificabili'] = missing
    return render(day, events, index, verified, warnings)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--date')
    parser.add_argument('--qe-suit', type=Path, default=ROOT / 'source-repos/qe_suit')
    args = parser.parse_args()
    today = datetime.now(ROME).date()
    try:
        day = date.fromisoformat(args.date) if args.date else today
    except ValueError:
        parser.error('Data non valida, usare AAAA-MM-GG')
    if day > today or (args.date and args.date != day.isoformat()):
        parser.error('Usare AAAA-MM-GG, fino a oggi')
    print(generate(day, {'pn-b2b-client': ROOT, 'qe_suit': args.qe_suit}))
