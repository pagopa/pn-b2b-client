"""Shared YAML loader for release manifests."""

from pathlib import Path

import yaml


class ManifestLoader(yaml.SafeLoader):
    """Reject duplicate mapping keys rather than silently losing data."""


def unique_mapping(loader, node):
    result = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node)
        if not isinstance(key, str):
            raise ValueError('Le chiavi YAML devono essere stringhe')
        if key in result:
            raise ValueError(f'Chiave YAML duplicata: {key}')
        result[key] = loader.construct_object(value_node)
    return result


ManifestLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, unique_mapping)


def read_manifest(path: Path):
    """Read the whole YAML document, leaving release validation to the caller."""
    return yaml.load(path.read_text(encoding="utf-8"), Loader=ManifestLoader)
