"""Read-only checks on changed Gherkin lines in an open QA pull request."""

from collections import Counter
from pathlib import Path
import re
import subprocess

from gherkin.errors import CompositeParserException
from gherkin.parser import Parser


def tag_errors(source, ranges, epic):
    feature = Parser().parse(source).get('feature') or {}
    expected = f'@work-item:{epic}'
    errors = Counter()

    def changed(node):
        return any(node['location']['line'] in lines for lines in ranges)

    for child in feature.get('children', []):
        scenario = child.get('scenario')
        if not scenario:
            continue
        tags = feature['tags'] + scenario['tags']
        names = {tag['name'] for tag in tags}
        for tag in tags:
            if tag['name'] == f'@work-item:/{epic}' and (changed(tag) or changed(scenario)):
                errors[f'Sostituisci `{tag["name"]}` con `{expected}`'] += 1
                break
        if ('@manual' in names and not any(name.startswith('@work-item:') for name in names)
                and (changed(scenario) or any(changed(tag) for tag in tags if tag['name'] == '@manual'))):
            errors['Manca il tag `@work-item`. Indica la QE Epic dello scenario'] += 1
    return errors


def diagnose_pr(git, checkout, sha, epic):
    if not isinstance(sha, str) or not re.fullmatch('[a-f0-9]{40}', sha):
        return []
    findings = []
    comparison = f'refs/remotes/origin/develop...{sha}'
    try:
        paths = git(checkout, 'diff', '--name-only', '-z', '--diff-filter=AMR', comparison,
                    '--', '*.feature').split('\0')
    except (ValueError, OSError, subprocess.TimeoutExpired):
        return []
    for path in filter(None, paths):
        try:
            patch = git(checkout, '--literal-pathspecs', 'diff', '-U0', comparison, '--', path)
            ranges = [range(int(start), int(start) + int(count or 1))
                      for start, count in re.findall(r'^@@ -[0-9,]+ \+(\d+)(?:,(\d+))? @@', patch, re.M)]
            if not ranges:
                continue
            errors = tag_errors(git(checkout, 'show', f'{sha}:{path}'), ranges, epic)
        except (ValueError, OSError, subprocess.TimeoutExpired, CompositeParserException):
            continue
        for message, count in errors.items():
            label = '1 scenario' if count == 1 else f'{count} scenari'
            filename = re.sub(r'[^\w.-]', '_', Path(path).name)
            findings.append(f'`{filename}` · {label}. {message}.')
    return findings
