"""Summarize today's remote branch updates using local commit objects."""

from collections import Counter, defaultdict
from contextlib import ExitStack
from dataclasses import dataclass, field
from datetime import datetime
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from zoneinfo import ZoneInfo


NO_PUSH = 'Nessun push oggi sul branch'
CREATED_ONLY = 'Branch creato oggi senza nuovi commit rispetto a develop'
MERGE_ONLY = 'Push oggi · nessun nuovo commit (merge esclusi)'
NO_CONTRIBUTION = (NO_PUSH, CREATED_ONLY, MERGE_ONLY)
UNAVAILABLE = 'Push di oggi non verificabili'
ROME = ZoneInfo('Europe/Rome')
SHA = re.compile(r'[0-9a-f]{40}')
ZERO_SHA = '0' * 40


@dataclass
class Publications:
    contributions: Counter = field(default_factory=Counter)
    merges: Counter = field(default_factory=Counter)
    unavailable: Counter = field(default_factory=Counter)
    complete: bool = True


class BranchActivity:
    def __init__(self, run, git, checkout, now=None):
        self.run = run
        self.git = git
        self.checkout = checkout
        self.now = (now or datetime.now(ROME)).astimezone(ROME)
        self.day_start = self.now.replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
        self.cutoff = self.now.timestamp()
        self.pushes = {}
        self.contributions = {}
        self.repositories = {}
        self.summaries = {}
        self.temporary_repos = {}
        self.resources = ExitStack()

    def close(self):
        self.resources.close()
        self.temporary_repos.clear()

    def read_repository(self, name):
        # A rolling day cannot cover a late run on the 25-hour autumn DST day.
        if self.cutoff - self.day_start >= 24 * 3600:
            raise ValueError('Finestra giornaliera incompleta')
        pushes = []
        output = self.run('gh', 'api', '--paginate', '--slurp',
                          f'repos/pagopa/{name}/activity?per_page=100&time_period=day')
        by_ref = defaultdict(set)
        pages = json.loads(output)
        if not isinstance(pages, list) or not pages or not all(isinstance(page, list) for page in pages):
            raise ValueError('Risposta attività GitHub non valida')
        for page in pages:
            for entry in page:
                ref = entry['ref']
                kind = entry.get('activity_type') or entry['push_type']
                if (not ref.startswith('refs/heads/') or kind == 'branch_deletion'
                        or entry['after'] == ZERO_SHA):
                    continue
                stamp = datetime.fromisoformat(entry.get('timestamp') or entry['pushed_at'])
                if stamp.tzinfo is None:
                    raise ValueError('Timestamp GitHub senza fuso orario')
                if self.day_start <= stamp.timestamp() <= self.cutoff:
                    before, after = entry.get('before'), entry['after']
                    if not all(isinstance(sha, (str, type(None))) for sha in (before, after)):
                        raise ValueError('Estremi del push non validi')
                    if kind in ('push', 'force_push', 'branch_creation'):
                        actor = (entry.get('actor') or {}).get('login')
                        pushes.append((actor.casefold() if actor else None, kind, before, after,
                                       ref.removeprefix('refs/heads/')))
                    if kind == 'branch_creation' and isinstance(after, str) and SHA.fullmatch(after):
                        # A first push may already contain commits, or just point to develop.
                        by_ref[ref].add((None, after))
                        continue
                    if not all(isinstance(sha, str) and SHA.fullmatch(sha) for sha in (before, after)):
                        by_ref[ref].add((ZERO_SHA, ZERO_SHA))
                    else:
                        by_ref[ref].add((before, after))
        self.pushes[name] = pushes
        return by_ref

    def load_repository(self, name):
        if name not in self.repositories:
            try:
                self.repositories[name] = self.read_repository(name)
            except (ValueError, KeyError, TypeError, AttributeError, OSError, subprocess.TimeoutExpired):
                self.repositories[name] = None
        return self.repositories[name]

    def publications_today(self, name, logins):
        """Verified push counts by branch and whether the observation is complete."""
        if self.load_repository(name) is None:
            return Publications(complete=False)
        result = Publications()
        for actor, kind, before, after, branch in self.pushes[name]:
            if actor is None:
                result.complete = False
                continue
            if actor not in logins:
                continue
            key = (name, kind, before, after)
            if key not in self.contributions:
                try:
                    if kind == 'branch_creation':
                        before = 'refs/remotes/origin/develop'
                    elif not SHA.fullmatch(before or '') or before == ZERO_SHA:
                        raise ValueError('Base del push assente')
                    if not SHA.fullmatch(after or '') or after == ZERO_SHA:
                        raise ValueError('Commit non verificabile')
                    # Follow the pushed branch, excluding commits imported by a merge.
                    commits = self.git(self.checkout(name), 'rev-list', '--first-parent',
                                       '--no-merges', '--max-count=1', f'{before}..{after}', '--')
                    if commits.strip():
                        self.contributions[key] = 'commit'
                    elif kind != 'branch_creation' and self.git(
                            self.checkout(name), 'rev-list', '--first-parent', '--merges',
                            '--max-count=1', f'{before}..{after}', '--').strip():
                        self.contributions[key] = 'merge'
                    else:
                        self.contributions[key] = 'empty'
                except (ValueError, OSError, subprocess.TimeoutExpired):
                    self.contributions[key] = None
            if self.contributions[key] == 'commit':
                result.contributions[branch] += 1
            elif self.contributions[key] == 'merge':
                result.merges[branch] += 1
            elif self.contributions[key] is None:
                result.complete = False
                result.unavailable[branch] += 1
        return result

    def summarize(self, name, branch):
        activities = self.load_repository(name)
        if activities is None:
            return UNAVAILABLE
        ref = f'refs/heads/{branch}'
        ranges = activities.get(ref)
        if not ranges:
            return NO_PUSH
        key = (name, branch)
        if key not in self.summaries:
            try:
                self.summaries[key] = self.commit_summary(self.checkout(name), ref, ranges)
            except (ValueError, OSError, subprocess.TimeoutExpired):
                self.summaries[key] = ('Branch creato oggi · commit iniziali non verificabili'
                                       if all(before is None for before, _ in ranges) else
                                       'Push oggi · dettaglio dei commit non verificabile')
        return self.summaries[key]

    def commit_summary(self, repo, ref, ranges):
        creations = {after for before, after in ranges if before is None}
        ranges = {(before, after) for before, after in ranges if before is not None}
        unknown_creation = False
        if creations:
            try:
                base = self.git(repo, 'rev-parse', '--verify', 'refs/remotes/origin/develop^{commit}').strip()
                if not isinstance(base, str) or not SHA.fullmatch(base):
                    raise ValueError('Base develop non disponibile')
                ranges.update((base, after) for after in creations)
            except ValueError:
                if not ranges:
                    raise
                unknown_creation = True
        endpoints = {sha for pair in ranges for sha in pair}
        if ZERO_SHA in endpoints:
            raise ValueError('Estremi del push non disponibili')
        commits = {}
        fetched = False
        for before, after in sorted(ranges):
            log_args = ('log', '--first-parent', '--no-merges', '--format=%H %at', f'{before}..{after}', '--')
            try:
                output = self.git(self.temporary_repos.get(repo, repo), *log_args)
            except ValueError:
                if fetched:
                    raise
                temporary_repo = self.fetch_branch(repo, ref)
                fetched = True
                output = self.git(temporary_repo, *log_args)
            for line in output.splitlines():
                commit, authored = line.split()
                commits[commit] = int(authored)
        if not commits:
            if unknown_creation:
                return UNAVAILABLE
            return CREATED_ONLY if creations else MERGE_ONLY
        if any(authored > self.cutoff for authored in commits.values()):
            raise ValueError('Data di autoria successiva alla generazione del recap')
        today = [commit for commit, authored in commits.items() if authored >= self.day_start]
        if not today:
            return f'Push oggi · {len(commits)} commit di giorni precedenti · +0 / −0 righe oggi'

        stats = self.git(self.temporary_repos.get(repo, repo), 'log', '--no-walk', '--format=', '--numstat', '-z',
                         '--no-renames', '--no-ext-diff', '--no-textconv', *today, '--')
        added = removed = 0
        gherkin = False
        for record in stats.split('\0'):
            if not record.strip('\n'):
                continue
            plus, minus, path = record.lstrip('\n').split('\t', 2)
            added += int(plus) if plus != '-' else 0
            removed += int(minus) if minus != '-' else 0
            gherkin |= path.endswith('.feature')
        previous = len(commits) - len(today)
        older_text = ''
        if previous:
            older_text = f', {previous} ' + ('precedente' if previous == 1 else 'precedenti')
        return (f'Push oggi · {len(today)} commit di oggi{older_text} · '
                f'Gherkin oggi {"sì" if gherkin else "no"} · +{added} / −{removed} righe oggi')

    def fetch_branch(self, repo, ref):
        self.git(repo, 'check-ref-format', ref)
        if repo not in self.temporary_repos:
            objects = self.git(repo, 'rev-parse', '--path-format=absolute', '--git-path', 'objects').strip()
            temporary_repo = Path(self.resources.enter_context(TemporaryDirectory(prefix='recap-git-')))
            self.git(temporary_repo, 'init', '--bare', '--quiet')
            # Reuse checkout objects without writing into its object store.
            (temporary_repo / 'objects/info/alternates').write_text(objects + '\n', encoding='utf-8')
            self.temporary_repos[repo] = temporary_repo
        temporary_repo = self.temporary_repos[repo]
        remote = self.git(repo, 'remote', 'get-url', 'origin').strip()
        if not remote:
            raise ValueError('URL del remoto origin non disponibile')
        self.git(temporary_repo, 'fetch', '--no-tags', '--no-write-fetch-head', '--', remote, ref)
        return temporary_repo
