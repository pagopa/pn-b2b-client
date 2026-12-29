"""Validate release manifests locally or annotate a pull request without publishing."""
import argparse
import os
from pathlib import Path
import subprocess

import yaml

if __package__:
    from .qe_core.manifest import read_manifest
    from .qe_core.release_validation import release_errors
else:
    from qe_core.manifest import read_manifest
    from qe_core.release_validation import release_errors


def changed_paths(base):
    # Three-dot diff excludes changes made only on develop after the branch forked.
    paths = subprocess.check_output([
        'git', 'diff', '--name-only', '-z', '--diff-filter=ACMRT', '--no-renames',
        '--end-of-options', f'{base}...HEAD', '--', 'releases/',
    ])
    changed = (Path(os.fsdecode(raw)) for raw in paths.split(b'\0') if raw)
    return [path for path in changed if len(path.parts) == 3 and path.suffix in ('.yaml', '.yml')]


def check(path, *, warnings=None):
    try:
        if path.is_symlink() or path.parent.is_symlink() or path.parent.parent.is_symlink():
            return ['Link simbolico non ammesso']
        data = read_manifest(path)
    except UnicodeDecodeError as exc:
        return [f'Codifica UTF-8 non valida al byte {exc.start}']
    except OSError as exc:
        return [f'Impossibile leggere il manifest: {exc.strerror or exc}']
    except (ValueError, yaml.YAMLError, OverflowError) as exc:
        return [str(exc)]
    if not isinstance(data, dict) or not isinstance(data.get('release'), dict):
        return ['release deve essere una mappa']
    release = data['release']
    if release.get('status') == 'closed' and 'product' not in release and 'quarter' not in release:
        return ['Release storica chiusa, verificata solo la lettura YAML']
    errors = release_errors(release, warnings=warnings)
    if path.suffix != '.yaml':
        errors.append('Usare .yaml per includere il manifest in tutti i generatori')
    if not isinstance(release.get('product'), str) or release['product'].lower() != path.parent.name:
        errors.append('release.product non coerente con la cartella')
    if release.get('version') != path.stem:
        errors.append('release.version non coerente con il nome del file')
    return errors


def escape(text):
    return text.replace('%', '%25').replace('\r', '%0D').replace('\n', '%0A').replace('##[', '＃＃[')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('paths', nargs='*', type=Path)
    parser.add_argument('--base', help='Compare HEAD with the merge base of this Git revision')
    parser.add_argument('--informational', action='store_true', help='Report findings without failing the check')
    args = parser.parse_args(argv)
    if bool(args.paths) == bool(args.base):
        parser.error('Specificare i file oppure --base')
    paths = changed_paths(args.base) if args.base else args.paths
    total = 0
    failed = False
    for path in paths:
        warnings = []
        errors = check(path, warnings=warnings)
        failed |= bool(errors)
        findings = errors + warnings
        total += len(findings)
        print(f'Manifest {escape(str(path))} · {len(findings)} segnalazioni')
        for message in findings:
            if os.environ.get('GITHUB_ACTIONS') == 'true':
                file = escape(str(path)).replace(',', '%2C').replace(':', '%3A')
                print(f'::warning file={file}::{escape(message)}')
            else:
                print(f'  - {message}')
    summary = f'Manifest verificati: {len(paths)} · Segnalazioni: {total}'
    print(summary)
    if os.environ.get('GITHUB_ACTIONS') == 'true' and os.getenv('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a', encoding='utf-8') as output:
            print(f'### Validate Release Manifest\n\n{summary}', file=output)
    return int(failed and not args.informational)


if __name__ == '__main__':
    raise SystemExit(main())
