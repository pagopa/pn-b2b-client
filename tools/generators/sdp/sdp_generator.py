"""Publish a release Service Delivery Plan; use --dry-run for an offline preview."""

import argparse
from datetime import datetime
from zoneinfo import ZoneInfo
from dataclasses import dataclass
from urllib.parse import quote
import os
import html
from pathlib import Path
import re
import sys

import yaml

sys.path.append(str(Path(__file__).resolve().parents[2]))
from qe_core.manifest import ManifestLoader
from sdp_diagnostics import record_result
from qe_core.release_validation import STATES, release_errors
from release_repositories import without_branch


def validate(release):
    errors = release_errors(release)
    if errors:
        details = '\n'.join('- ' + ' '.join(message.split()).replace('##[', '＃＃[') for message in errors)
        raise ValueError(f'Manifest non valido · Errori: {len(errors)} · Pubblicazione bloccata\n{details}')


def load_manifest(path):
    data = yaml.load(path.read_text(encoding='utf-8'), Loader=ManifestLoader)
    if not isinstance(data, dict) or 'release' not in data:
        raise ValueError('Il manifest deve contenere release')
    release = data['release']
    validate(release)
    return release


@dataclass(frozen=True)
class Link:
    label: str
    url: str
    inline: bool = False


# Fixed palette, shared by the legend and the delivery table.
PALETTE = {
    'grey': ('#F1F2F4', '#B3B9C4', '#292A2E'),
    'blue': ('#CCE0FF', '#85B8FF', '#09326C'),
    'green': ('#D3F1A7', '#94C748', '#37471F'),
    'red': ('#FFD5D2', '#FF9C8F', '#5D1F1A'),
    'purple': ('#EED7FC', '#D8A0F7', '#48245D'),
    'yellow': ('#FEEDB9', '#F5CD47', '#533F04'),
}
STRATEGY_COLORS = {
    'NRT TA STANDARD': 'red', 'TA VERTICALE': 'red',
    'NRT TA AD-HOC': 'yellow', 'NRT TM STANDARD': 'purple',
    'TM VERTICALE': 'purple', 'TM ESPLORATIVO': 'purple',
    'NRT TM AD-HOC': 'blue', 'OUT OF QA SCOPE': 'grey',
    'DESIGN ONLY': 'green', 'TEST DI CARICO': 'yellow',
    'TA FE VERTICALE': 'blue',
}
ROLE_COLORS = {'TA': 'blue', 'TM': 'green'}
EFFORT_BANDS = [(0, 'XSS', 'grey'), (1, 'XS', 'grey'), (3, 'S', 'blue'),
                (5, 'M', 'green'), (7, 'L', 'red'), (10, 'XL', 'purple')]


@dataclass(frozen=True)
class Badge:
    label: str
    color: str


@dataclass(frozen=True)
class InlineGroup:
    parts: tuple
    separator: str = ' '


def effort_badge(size):
    if size is None:
        return Badge('Da stimare', 'grey')
    for limit, label, color in EFFORT_BANDS:
        if size <= limit:
            return Badge(label, color)
    return Badge('XXL', 'purple')


def cell(value):
    if isinstance(value, Badge):
        return cell(value.label)
    if isinstance(value, InlineGroup):
        separator = '<br>' if value.separator == '\n' else cell(value.separator) if value.separator.strip() else ' '
        return separator.join(cell(part) for part in value.parts)
    if isinstance(value, Link):
        return f"[{cell(value.label)}]({value.url})"
    if value is None or value == '':
        return '-'
    escaped = html.escape(str(value).strip(), quote=False)
    escaped = re.sub(r'([\\`*_\[\]])', r'\\\1', escaped)
    return escaped.replace('|', '&#124;').replace('\r\n', '\n').replace('\r', '\n').replace('\n', '<br>')


def table(headers, rows):
    lines = ['| ' + ' | '.join(headers) + ' |', '| ' + ' | '.join('---' for _ in headers) + ' |']
    lines.extend('| ' + ' | '.join(cell(v) for v in row) + ' |' for row in rows)
    return '\n'.join(lines)


def storage_cell(value):
    if isinstance(value, Badge):
        background, border, foreground = PALETTE[value.color]
        style = (f'background-color: {background}; color: {foreground}; '
                 f'border: 1px solid {border}; border-radius: 4px; '
                 'padding: 1px 4px; font-size: inherit; font-weight: normal;')
        return f'<span style="{style}">{storage_cell(value.label)}</span>'
    if isinstance(value, InlineGroup):
        separator = '<br />' if value.separator == '\n' else html.escape(value.separator).replace(' ', '&#160;')
        return separator.join(storage_cell(part) for part in value.parts)
    if isinstance(value, Link):
        if value.inline:
            url = html.escape(value.url, quote=True)
            return f'<a href="{url}" data-card-appearance="inline">{url}</a>'
        return f'<a href="{html.escape(value.url, quote=True)}">{storage_cell(value.label)}</a>'
    if value is None or value == '':
        return '-'
    return html.escape(str(value).strip()).replace('\r\n', '\n').replace('\r', '\n').replace('\n', '<br />')


def storage_table(headers, rows):
    columns = ''
    if 'Effort (gg/uomo)' in headers:
        widths = [240, 260, 150, 90, 160, 100, 110]
        columns = '<colgroup>' + ''.join(f'<col style="width: {width}px;" />' for width in widths) + '</colgroup>'
    return '<table>' + columns + '<tbody><tr>' + ''.join('<th><h6>' + storage_cell(h) + '</h6></th>' for h in headers) + '</tr>' + ''.join(
        '<tr>' + ''.join('<td><h6>' + storage_cell(v) + '</h6></td>' for v in row) + '</tr>' for row in rows) + '</tbody></table>'


def render(release, storage=False, manifest_url=None, generated_at=None):
    """Render the same data as Markdown or Confluence storage XHTML."""
    escape = storage_cell if storage else cell
    make_table = storage_table if storage else table
    def paragraph(text):
        return '<p>' + text + '</p>' if storage else text
    def heading(text, level=2):
        return f'<h{level}>{text}</h{level}>' if storage else '#' * level + ' ' + text
    def field(name, value):
        label = '<strong>' + escape(name) + ':</strong>' if storage else '**' + escape(name) + ':**'
        return label + ' ' + escape(value)
    def issue(key):
        return Link(key, f'https://pagopa.atlassian.net/browse/{key}', inline=True)
    timestamp = (generated_at or datetime.now(ZoneInfo('Europe/Rome'))).astimezone(ZoneInfo('Europe/Rome'))
    lines = [paragraph(field('Trimestre', release['quarter']) + ' · ' + field('Stato release', release['status'])),
             '', paragraph(escape(release['description'])), '',
             paragraph('Titoli e stati QA aggiornati da Jira.' if release.get('_jira_synced') else 'Jira non interrogato. Gli stati QA non sono sincronizzati.'),
             paragraph(field('Ultimo aggiornamento', timestamp.strftime('%d/%m/%Y %H:%M %Z') + ' - Europe/Rome')), '']
    if release.get('delivery'):
        lines += [heading('Calendario della release'), '', make_table(['Ambiente', 'Data prevista'],
                  [(key.upper(), value or 'Da definire') for key, value in release['delivery'].items()]), '']
    items = release['work-items']
    categories = {'new': 0, 'indeterminate': 0, 'done': 0, 'unknown': 0}
    for item in items:
        category = item.get('_qa_category') if item.get('qa_epic') else 'new'
        categories[category if category in categories else 'unknown'] += 1
    estimates = [i['size'] for i in items if i.get('size') is not None]
    effort = f'{sum(estimates):g} gg/uomo su {len(estimates)} attività; {len(items) - len(estimates)} da stimare'
    lines += [heading('Quadro di sintesi'), '', make_table(
        ['Attività QA', 'Da avviare', 'In corso', 'Completate', 'Stato non disponibile', 'Effort stimato'],
        [[len(items), categories['new'], categories['indeterminate'], categories['done'], categories['unknown'], effort]]), '',
        paragraph('Effort di analisi, progettazione e implementazione dei test; esclude esecuzione e analisi degli esiti. Il completamento delle attività QA non indica che tutti i test siano passati.'),
        paragraph('Conteggi per attività del manifest, anche quando condividono una QA Epic. Raggruppamento basato sulle categorie Jira; le attività senza Epic sono da avviare.'), '',
        heading('Piano di delivery QA'), '']
    rows = []
    details = []
    separator = ['<hr />'] if storage else ['---', '']
    for item in items:
        work_item = issue(item['id'])
        work_item_cell = work_item
        entries = [('Note', item.get('notes')), ('Rischi', item.get('risks')),
                   ('Dipendenze', '; '.join(item.get('dependencies') or []))]
        entries = [(name, value) for name, value in entries if value and value.strip()]
        if entries:
            anchor = f"{item['id'].lower()}-{item['sequence']}"
            work_item_cell = InlineGroup((work_item, Link('Dettagli', f'#{anchor}')), ' · ')
            if details:
                details += separator
            if not storage:
                details += [f'<a id="{anchor}"></a>', '']
            details.append(heading(anchor, 6))
            label = escape(Link(item['id'], work_item.url)) + ' - ' + escape(item.get('title') or 'Titolo da recuperare da Jira')
            if item.get('qa_epic'):
                epic = issue(item['qa_epic'])
                label += ' (' + escape(Link(epic.label, epic.url)) + ')'
            detail_lines = [label] + [field(name, value) for name, value in entries]
            if storage:
                details.append(heading('<br />'.join(detail_lines), 6))
            else:
                details.extend(heading(line, 6) for line in detail_lines)
            details.append('')
        resources = InlineGroup(tuple(InlineGroup((person['name'], Badge(person['role'], ROLE_COLORS[person['role']])))
                                      for person in item.get('resources', [])), '\n')
        pst = 'Non applicabile'
        if not without_branch(item):
            pst = ('Non disponibile' if release.get('_jira_synced') else 'Non verificato (anteprima offline)')
            if item.get('_pst_url'):
                pst = Link('Apri PST', item['_pst_url'])
        rows.append([work_item_cell,
                     issue(item['qa_epic']) if item.get('qa_epic') else 'QA Epic da creare', InlineGroup(tuple(Badge(strategy, STRATEGY_COLORS[strategy]) for strategy in item['strategies']), '\n'),
                     effort_badge(item.get('size')), resources if resources.parts else 'Da assegnare', item['priority'],
                     pst])
    if rows:
        lines += [make_table(['Work item Prodotto', 'QA Epic', 'Strategia', 'Effort (gg/uomo)',
                         'Risorse', 'Priorità', 'PST'], rows)]
    else:
        lines += [paragraph('Nessuna attività QA pianificata.')]
    if details:
        lines += ['', heading('Note, rischi e dipendenze'), ''] + details
    lines += ['', heading('Work item esclusi dal perimetro QA'), '']
    exclusions = release.get('out_of_scope', [])
    lines += [make_table(['Work item Prodotto', "Motivo dell'esclusione"], [(issue(x['id']), x['reason']) for x in exclusions])
              if exclusions else paragraph('Nessun work item escluso.')]
    # EM SPACE is visible text outside the colored spans, not collapsible HTML whitespace.
    legend_gap = '\u2003'
    legend_effort = InlineGroup(tuple(Badge(label, color) for label, color in (
        ('XSS (=0)', 'grey'), ('XS (<=1)', 'grey'), ('S (2-3)', 'blue'),
        ('M (4-5)', 'green'), ('L (6-7)', 'red'), ('XL (8-10)', 'purple'))), legend_gap)
    legend_roles = InlineGroup((Badge('TA', 'blue'), Badge('TM', 'green')), legend_gap)
    legend_strategies = InlineGroup(tuple(Badge(name, color) for name, color in STRATEGY_COLORS.items()), legend_gap)
    compact = lambda content: '<h6>' + content + '</h6>' if storage else content
    explanation = ('Effort size: effort totale attribuito al work item per analisi/progettazione '
                   'e implementazione, espresso in giorni uomo; non è una stima per ogni singola persona. '
                   'Esclude esecuzione e analisi esiti su TEST/UAT. XSS (=0) indica nessun effort '
                   'aggiuntivo attribuito al work item, ad esempio copertura NRT condivisa con un altro '
                   'work item; non significa assenza di lavoro QA. Un valore vuoto significa Da stimare. '
                   '')
    lines += ['', heading('LEGENDA'), compact(field('EFFORT SIZE', legend_effort) + ' | ' + escape(legend_roles))]
    if storage:
        lines += ['<div style="background-color: #E9F2FF; padding: 12px; border-radius: 6px;">'
                  + compact(field('Effort size', explanation.removeprefix('Effort size: '))) + '</div>']
    else:
        lines += [paragraph(field('Effort size', explanation.removeprefix('Effort size: ')))]
    lines += [compact(field('STRATEGIA', legend_strategies))]
    lines += ['', paragraph('Pagina generata automaticamente. Le modifiche manuali vengono sostituite alla generazione successiva.')]
    if manifest_url:
        lines += [paragraph(escape(Link('Manifest sorgente', manifest_url)))]
    return '\n'.join(lines) + '\n'


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path, help='Manifest YAML della release')
    parser.add_argument('--dry-run', action='store_true', help='Anteprima Markdown offline, senza scritture')
    args = parser.parse_args(argv)
    release = None
    try:
        release = load_manifest(args.manifest)
        manifest_url = None
        root = Path(__file__).resolve().parents[3]
        try:
            relative = args.manifest.resolve().relative_to(root)
            revision = os.getenv('GITHUB_SHA') or os.getenv('GITHUB_REF_NAME', 'develop')
            manifest_url = 'https://github.com/pagopa/pn-b2b-client/blob/' + quote(revision, safe='') + '/' + quote(relative.as_posix(), safe='/')
        except ValueError:
            pass
        if args.dry_run:
            output = render(release, manifest_url=manifest_url)
        else:
            from confluence import publish
            from enrichment import enrich
            def build_body():
                return render(enrich(release), storage=True, manifest_url=manifest_url)
            output = publish(release, build_body) + '\n'
            record_result(args.manifest)
    except (OSError, ValueError, yaml.YAMLError) as exc:
        if not args.dry_run:
            record_result(args.manifest, exc, release, invalid=release is None)
        print(f'Errore SDP: {exc}', file=sys.stderr)
        return 1
    print(output, end='')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
