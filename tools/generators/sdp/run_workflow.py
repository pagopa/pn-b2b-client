"""Run one manually selected SDP or all release manifests on a schedule."""

import os
from pathlib import Path
import re
import sys

import yaml

from sdp_generator import ManifestLoader, load_manifest, main as generate
from sdp_diagnostics import record_result

PRODUCTS = ('send', 'interop')


def run():
    scheduled = os.environ.get('GITHUB_EVENT_NAME') == 'schedule'
    scope = os.environ.get('SDP_SCOPE') or 'single'
    if not scheduled and scope not in {'single', 'all-active'}:
        print('Modalità SDP non valida', file=sys.stderr)
        return 1
    all_active = scheduled or scope == 'all-active'
    if all_active:
        paths = sorted(path for product in PRODUCTS
                       for path in (Path('releases') / product).glob('*.yaml'))
    else:
        product = os.environ.get('SDP_PRODUCT', '')
        release = os.environ.get('SDP_RELEASE', '')
        if product not in PRODUCTS or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]*', release):
            print('Prodotto o nome release non valido', file=sys.stderr)
            return 1
        paths = [Path('releases') / product / (release + '.yaml')]
    dry_run = not scheduled and os.environ.get('SDP_DRY_RUN') == 'true'
    failed = False
    attempted = False
    for path in paths:
        try:
            if not path.resolve().is_relative_to(path.parent.resolve()):
                raise ValueError('Percorso manifest non valido')
            data = yaml.load(path.read_text(encoding='utf-8'), Loader=ManifestLoader)
            header = data.get('release') if isinstance(data, dict) else None
            if (isinstance(header, dict) and header.get('status') == 'closed'
                    and 'product' not in header and 'quarter' not in header):
                print(f'{path}: manifest legacy closed, elaborazione esclusa.')
                continue
            release = load_manifest(path)
            if release['product'].lower() != path.parent.name:
                raise ValueError('Prodotto del manifest diverso dalla cartella')
            if all_active and release['status'] == 'draft':
                print(f'{path}: draft, pubblicazione esclusa.')
                continue
            args = [str(path)]
            if dry_run:
                args.append('--dry-run')
            print(f'SDP: {path}', flush=True)
            attempted = True
            if generate(args):
                failed = True
        except (OSError, ValueError, yaml.YAMLError) as exc:
            if not dry_run:
                record_result(path, exc, invalid=True)
            print(f'Errore SDP {path}: {exc}', file=sys.stderr)
            failed = True
    # An empty JSONL report distinguishes a successful no-op from a missing artifact.
    report = os.getenv('SDP_REPORT')
    if scheduled and report and not attempted and not failed:
        try:
            Path(report).write_text('', encoding='utf-8')
        except OSError:
            print('Diagnostica SDP: impossibile salvare il riepilogo.', file=sys.stderr)
    return int(failed)


if __name__ == '__main__':
    sys.exit(run())
