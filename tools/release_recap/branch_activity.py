"""Summarize today's remote branch updates using local commit objects."""

from collections import defaultdict
from datetime import datetime
import json
import re
import subprocess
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
        commits = {}
        for before, after in sorted(ranges):
            if ZERO_SHA in (before, after):
                raise ValueError('Estremi del push non disponibili')
            log_args = ('log', '--no-merges', '--format=%H %at', f'{before}..{after}', '--')
            try:
                output = self.git(repo, *log_args)
            except ValueError:
                # Activity can reference objects omitted from the checkout,
                # for example after a push races the checkout or rewrites a ref.
                self.git(repo, 'fetch', '--no-tags', '--no-write-fetch-head', '--refmap=',
                         'origin', before, after)
                output = self.git(repo, *log_args)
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

        stats = self.git(repo, 'log', '--no-walk', '--format=', '--numstat', '-z',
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
