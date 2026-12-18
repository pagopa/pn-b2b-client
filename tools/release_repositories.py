"""Repository selection shared by the standalone release tools."""

SUPPORTED = ('pn-b2b-client', 'qe_suit')


STRATEGIES = {
    'NRT TA STANDARD', 'TA VERTICALE', 'NRT TA AD-HOC', 'NRT TM STANDARD',
    'TM VERTICALE', 'TM ESPLORATIVO', 'NRT TM AD-HOC', 'DESIGN ONLY',
    'TEST DI CARICO', 'TA FE VERTICALE',
}
PRIORITIES = {'Critical', 'High', 'Medium', 'Low'}


def without_branch(item):
    """Only complete planning entries can opt out by omitting all Git keys.

    Historical readers also accept sparse records with just a QA key. These
    must keep resolving feature/<key> in the default repository.
    """
    return (not any(key in item for key in ('repo', 'repos', 'branch'))
            and all(key in item for key in ('id', 'sequence', 'qa_epic', 'strategies', 'priority')))


def repositories(item, *, legacy_default=False):
    """Return repository names in manifest order, preserving legacy reader defaults."""
    if without_branch(item):
        strategies = item['strategies']
        if not isinstance(strategies, list) or not strategies or not all(
                isinstance(s, str) and s in STRATEGIES for s in strategies):
            raise ValueError('Missing or invalid strategies for work item without branch')
        if not isinstance(item['priority'], str) or item['priority'] not in PRIORITIES:
            raise ValueError('Invalid priority for work item without branch')
        return ()
    if 'repos' in item:
        if 'repo' in item:
            raise ValueError('repo and repos are mutually exclusive')
        names = item['repos']
        if not isinstance(names, list) or len(names) < 2:
            raise ValueError('repos must be a list of at least two repositories')
        for name in names:
            if name not in SUPPORTED:
                raise ValueError(f'Unsupported source repository {name!r}')
        if len(set(names)) != len(names):
            raise ValueError('repos must contain distinct repositories')
        return tuple(names)
    if legacy_default and item.get('repo') in (None, ''):
        return ('pn-b2b-client',)
    if 'repo' in item and item['repo'] not in SUPPORTED:
        raise ValueError(f"Unsupported source repository {item['repo']!r}")
    if 'repo' not in item:
        raise ValueError('repo must be qe_suit or pn-b2b-client, or specify repos')
    return (item['repo'],)
