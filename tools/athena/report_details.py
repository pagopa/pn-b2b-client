"""Render source inventory and measured Copilot execution details."""

import json


def source_inventory(context):
    meta = context['metadata']
    lines = ['<details>', '<summary>Contesto fornito alla review</summary>', '',
             f"- PST — {meta.get('pst_path')} · commit {meta.get('pst_commit')}",
             f"- Manifest — {meta.get('manifest')} · prodotto {meta.get('product')} · release {meta.get('release')}",
             f"- Prompt — {context['prompt']['file']} · SHA-256 {context['prompt']['sha256']}"]
    issue = context.get('product_work_item', {})
    lines.append(f"- Jira — {issue.get('key')} · {issue.get('summary')} · aggiornato {issue.get('updated')}")
    model = context.get('semantic_layer')
    lines.append(f"- Layer semantico — {model['file']} · SHA-256 {model['sha256']}" if model else
                 '- Layer semantico — non disponibile')
    branches = context.get('qa_branch_context', {})
    for branch in branches if isinstance(branches, list) else [branches]:
        files = branch.get('files', [])
        lines.append(f"- Branch QA — {branch.get('repository')} / {branch.get('branch')} · "
                     f"{branch.get('status', 'unavailable')} · commit {branch.get('commit', 'non disponibile')}")
        for file in files:
            lines.append(f"  - {file['path']} — " + ('escluso: ' + file['omitted'] if 'omitted' in file else 'contenuto e diff forniti'))
        if branch.get('reason'):
            lines.append(f"  - Motivo — {branch['reason']}")
    for page in context.get('confluence_pages', []):
        lines.append(f"- Confluence — {page.get('title', page.get('url', 'pagina'))} · "
                     f"{page['status']} · versione {page.get('version', 'non disponibile')}"
                     + (' · contenuto troncato' if page.get('truncated') else ''))
    lines.extend(['', 'L’elenco descrive le fonti fornite al modello. '
                  'La loro applicazione ai singoli rilievi è descritta nella review.', '', '</details>', ''])
    return '\n'.join(lines)


def execution_details(model, elapsed, usage):
    lines = ['## Dati di esecuzione', '',
             f'- Modello richiesto — {model}',
             f'- Tempo di elaborazione Copilot — {elapsed:.2f} secondi']
    metrics = usage.get('modelMetrics') if isinstance(usage, dict) else None
    if metrics:
        lines.append('- Modello effettivo — ' + ', '.join(metrics))
    else:
        lines.append('- Modello effettivo e token — non disponibili nei dati restituiti dalla CLI')
    if isinstance(usage, dict) and usage.get('totalNanoAiu') is not None:
        lines.append(f"- AI Credits riportati da Copilot CLI — {usage['totalNanoAiu'] / 1_000_000_000:g}")
    elif isinstance(usage, dict) and usage.get('totalPremiumRequestCost') is not None:
        lines.append(f"- Premium requests — {usage['totalPremiumRequestCost']}")
    else:
        lines.append('- AI Credits / premium requests — non disponibili')
    if metrics:
        lines.extend(['', '<details>', '<summary>Dettagli dei consumi</summary>', '',
                      '```json', json.dumps(metrics, ensure_ascii=False, indent=2), '```',
                      '', '</details>'])
    return '\n'.join(lines)
