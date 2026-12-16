"""Repository selection shared by the standalone release tools."""

SUPPORTED = ('pn-b2b-client', 'qe_suit')


def repositories(item, *, legacy_default=False):
    """Return repository names in manifest order, preserving legacy reader defaults."""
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
