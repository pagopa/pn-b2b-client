"""Summarize today's remote branch updates using local commit objects."""

from collections import defaultdict
from contextlib import ExitStack
from datetime import datetime
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from zoneinfo import ZoneInfo


UNAVAILABLE = 'Push di oggi non verificabili'
ROME = ZoneInfo('Europe/Rome')
SHA = re.compile(r'[0-9a-f]{40}')
ZERO_SHA = '0' * 40


class BranchActivity:
    def __init__(self, run, git, checkout, now=None):
        self.run = run
        self.git = git
        self.checkout = checkout
        self.now = (now or datetime.now(ROME)).astimezone(ROME)
        self.day_start = self.now.replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
        self.cutoff = self.now.timestamp()
        self.repositories = {}
        self.summaries = {}
        self.temporary_repos = {}
        self.resources = ExitStack()

    def close(self):
        self.resources.close()
        self.temporary_repos.clear()

    def read_repository(self, name):
        # A rolling 24-hour window can omit the first hour of the Rome
        # calendar day at the end of daylight saving time.
        period = 'week' if self.cutoff - self.day_start >= 23 * 3600 else 'day'
        output = self.run('gh', 'api', '--paginate', '--slurp',
                          f'repos/pagopa/{name}/activity?per_page=100&time_period={period}')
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
                    before, after = entry['before'], entry['after']
                    if not all(isinstance(sha, str) and SHA.fullmatch(sha) for sha in (before, after)):
                        by_ref[ref].add((ZERO_SHA, ZERO_SHA))
                    else:
                        by_ref[ref].add((before, after))
        return by_ref

    def summarize(self, name, branch):
        if name not in self.repositories:
            try:
                self.repositories[name] = self.read_repository(name)
            except (ValueError, KeyError, TypeError, AttributeError, OSError, subprocess.TimeoutExpired):
                self.repositories[name] = None
        activities = self.repositories[name]
        if activities is None:
            return UNAVAILABLE
        ranges = activities.get(f'refs/heads/{branch}')
        if not ranges:
            return 'Nessun push oggi sul branch'
        key = (name, branch)
        if key not in self.summaries:
            try:
                self.summaries[key] = self.commit_summary(self.checkout(name), ranges)
            except (ValueError, OSError, subprocess.TimeoutExpired):
                self.summaries[key] = 'Push oggi · dettaglio dei commit non verificabile'
        return self.summaries[key]

    def commit_summary(self, repo, ranges):
        endpoints = {sha for pair in ranges for sha in pair}
        if ZERO_SHA in endpoints:
            raise ValueError('Estremi del push non disponibili')
        commits = {}
        for before, after in sorted(ranges):
            log_args = ('log', '--no-merges', '--format=%H %at', f'{before}..{after}', '--')
            try:
                output = self.git(self.temporary_repos.get(repo, repo), *log_args)
            except ValueError:
                temporary_repo = self.fetch_range(repo, before, after)
                output = self.git(temporary_repo, *log_args)
            for line in output.splitlines():
                commit, authored = line.split()
                commits[commit] = int(authored)
        if not commits:
            return 'Push oggi · nessun nuovo commit (merge esclusi)'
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

    def fetch_range(self, repo, before, after):
        if repo not in self.temporary_repos:
            objects = self.git(repo, 'rev-parse', '--path-format=absolute', '--git-path', 'objects').strip()
            temporary_repo = Path(self.resources.enter_context(TemporaryDirectory(prefix='recap-git-')))
            self.git(temporary_repo, 'init', '--bare', '--quiet')
            # Reuse checkout objects without writing into its object store.
            (temporary_repo / 'objects/info/alternates').write_text(objects + '\n', encoding='utf-8')
            self.temporary_repos[repo] = temporary_repo
        temporary_repo = self.temporary_repos[repo]
        missing = []
        for sha in dict.fromkeys((before, after)):
            try:
                self.git(temporary_repo, 'cat-file', '-e', f'{sha}^{{commit}}')
            except ValueError:
                missing.append(sha)
        if missing:
            remote = self.git(repo, 'remote', 'get-url', 'origin').strip()
            if not remote:
                raise ValueError('URL del remoto origin non disponibile')
            self.git(temporary_repo, 'fetch', '--no-tags', '--no-write-fetch-head', '--', remote, *missing)
        return temporary_repo
