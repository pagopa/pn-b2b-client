"""One private cache per CLI phase. Never share refs or API responses across phases."""
from collections import Counter
from contextlib import contextmanager
from contextvars import ContextVar
from functools import partial, wraps
from time import perf_counter

import yaml


_current = ContextVar("generation_cache", default=None)


@contextmanager
def phase(name):
    values, metrics, revisions = {}, Counter(), set()
    token = _current.set((values, metrics, revisions))
    started = perf_counter()
    try:
        yield
    finally:
        _current.reset(token)
        print(f"Prestazioni · {name} · {perf_counter() - started:.2f} s · "
              f"revisioni sorgente {len(revisions)} · comandi Git di raccolta {metrics['git']} · "
              f"letture Git riusate {metrics['git_hits']} · indici riusati {metrics['index_hits']} · "
              f"blob Gherkin analizzati {metrics['parsed']} · YAML letti {metrics['yaml']}")


def count(key):
    if state := _current.get():
        state[1][key] += 1


def sources(repo, commits):
    if state := _current.get():
        state[2].update((repo, commit) for commit in commits)


def cached(function=None, *, hits=None):
    if function is None:
        return partial(cached, hits=hits)

    @wraps(function)
    def lookup(*args):
        state = _current.get()
        if state is None:
            return function(*args)
        values, metrics, _ = state
        key = (function, args)
        if key not in values:
            values[key] = function(*args)
        elif hits:
            metrics[hits] += 1
        return values[key]
    return lookup


@cached
def read_yaml(path):
    count('yaml')
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}
