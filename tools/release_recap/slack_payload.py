"""Format Slack payloads and support explicit, single-attempt local sends."""

import argparse
import html
import json
from pathlib import Path
import re
import socket
import ssl
import os
import sys
import time
from urllib import error, request

import certifi


def slack_text(markdown):
    # Escape arbitrary manifest text, including mention-like strings. Only
    # actual Markdown links are converted into Slack's angle-bracket syntax.
    def escape(text):
        return html.escape(html.unescape(text), quote=False)

    parts = []
    cursor = 0
    for match in re.finditer(r'\[([^\]\n]+)\]\((https?://[^\s)<>|]+)\)', markdown):
        parts.append(escape(markdown[cursor:match.start()]))
        parts.append(f'<{escape(match[2])}|{escape(match[1])}>')
        cursor = match.end()
    parts.append(escape(markdown[cursor:]))
    text = ''.join(parts)
    text = re.sub(r'(?m)^#{1,6}\s+(.+)$', r'*\1*', text)
    return re.sub(r'\*\*(.+?)\*\*', r'*\1*', text)


def section_chunks(text, limit=2900):
    chunks = []
    current = ''
    for paragraph in text.split('\n\n'):
        pieces = paragraph.splitlines() if len(paragraph) > limit else [paragraph]
        for piece in pieces:
            if len(piece) > limit:
                raise ValueError('Singola riga troppo lunga per una sezione Slack; nessun invio eseguito.')
            candidate = current + '\n\n' + piece if current else piece
            if len(candidate) > limit:
                chunks.append(current)
                current = piece
            else:
                current = candidate
    if current.strip():
        chunks.append(current)
    return chunks


def visual_blocks(markdown):
    """Use native dividers and headers, rather than same-weight text headings."""
    pattern = (r'(?m)^(### Assegnatario: [^\n]+|'
               r'\*\*Dettaglio altre allocazioni — escluse dal confronto\*\*|'
               r'\*\*Principal Lead · Riepilogo release\*\*|'
               r'\*\*Contesto del recap\*\*|'
               r'\*\*Generatori — ultime esecuzioni su develop\*\*)$')
    parts = re.split(pattern, markdown)
    blocks = []
    person_group = False
    for index, part in enumerate(parts):
        if index % 2:
            if blocks:
                blocks.append({'type': 'divider'})
            person_group = part.startswith('### Assegnatario: ')
            title = ('👤 ' + part.removeprefix('### Assegnatario: ') if person_group else part.strip('*'))
            title = html.unescape(title)
            if len(title) > 150:
                title = title[:149] + '…'
            blocks.append({'type': 'header', 'text': {'type': 'plain_text', 'text': title, 'emoji': True}})
            continue
        if not part.strip():
            continue
        if person_group:
            # Names are already prominent in the native group header.
            part = re.sub(r'(?m)^\*\*(QA-[0-9]+ · [A-Z][A-Z0-9]*-[0-9]+) — [^\n]+\*\*$', r'**\1**', part)
        part = part.replace('**Da attenzionare:', '**⚠️ Da attenzionare:')
        for chunk in section_chunks(slack_text(part.strip())):
            blocks.append({'type': 'section', 'text': {'type': 'mrkdwn', 'text': chunk}})
    return blocks


def payload(markdown, channel, thread_ts=None):
    if not re.fullmatch(r'[CG][A-Z0-9]{8,}', channel):
        raise ValueError('ID canale Slack non valido')
    text = slack_text(markdown)
    if len(text) > 39000:
        raise ValueError('Recap troppo lungo per un messaggio Slack: selezionare una singola release.')
    result = {'channel': channel, 'text': text, 'mrkdwn': True,
              'unfurl_links': False, 'unfurl_media': False, 'parse': 'none'}
    blocks = visual_blocks(markdown)
    if len(blocks) > 50:
        raise ValueError('Troppi blocchi Slack per un messaggio; usare l’invio in thread.')
    if blocks:
        result['blocks'] = blocks
    if thread_ts is not None:
        if not isinstance(thread_ts, str) or not re.fullmatch(r'[0-9]+\.[0-9]+', thread_ts):
            raise ValueError('Identificativo thread Slack non valido')
        result.update(thread_ts=thread_ts, reply_broadcast=False)
    return result


def send(markdown, channel, token, thread_ts=None):
    """Send once: an ambiguous failure must not trigger duplicate messages."""
    if not token or not token.strip():
        raise ValueError('SLACK_BOT_TOKEN non impostato.')
    data = json.dumps(payload(markdown, channel, thread_ts), ensure_ascii=False).encode('utf-8')
    req = request.Request('https://slack.com/api/chat.postMessage', data=data,
                          headers={'Authorization': 'Bearer ' + token.strip(),
                                   'Content-Type': 'application/json; charset=utf-8'}, method='POST')
    try:
        context = ssl.create_default_context()
        context.load_verify_locations(cafile=certifi.where())
        with request.urlopen(req, timeout=30, context=context) as response:
            result = json.load(response)
    except error.HTTPError as exc:
        raise ValueError(f'Slack ha risposto HTTP {exc.code}; nessun retry eseguito. '
                         'Per errori del server controllare il canale prima di riprovare.') from None
    except (error.URLError, OSError, ValueError) as exc:
        reason = exc.reason if isinstance(exc, error.URLError) else exc
        if isinstance(reason, ssl.SSLCertVerificationError):
            detail = 'Verifica del certificato HTTPS di Slack fallita: controllare certificati locali o proxy aziendale.'
        elif isinstance(reason, ssl.SSLError):
            detail = 'Connessione TLS a Slack fallita.'
        elif isinstance(reason, socket.gaierror):
            detail = 'Impossibile risolvere slack.com: controllare DNS, rete o VPN.'
        elif isinstance(reason, TimeoutError):
            detail = 'Timeout nella connessione o nella risposta di Slack.'
        elif isinstance(reason, ValueError):
            detail = 'Risposta di Slack non interpretabile come JSON.'
        else:
            detail = 'Connessione a Slack fallita: controllare rete, VPN, proxy o firewall.'
        raise ValueError(detail + ' Invio non confermato; controllare il canale prima di riprovare. Nessun retry eseguito.') from None
    if not isinstance(result, dict) or result.get('ok') is not True:
        code = result.get('error', '') if isinstance(result, dict) else ''
        # Slack error identifiers only: never echo arbitrary response bodies.
        detail = code if isinstance(code, str) and re.fullmatch(r'[a-z_]+', code) else 'risposta non valida'
        raise ValueError(f'Invio Slack rifiutato: {detail}.')
    if result.get('channel') != channel or not result.get('ts'):
        raise ValueError('Risposta Slack incompleta: controllare il canale prima di riprovare.')
    return result['ts']


def compact_replies(blocks, limit=38000):
    """Keep one reply when possible; split at paragraph/line boundaries."""
    chunks = []
    current = ''
    for block in blocks:
        pieces = block.splitlines() if len(slack_text(block)) > limit else [block]
        for piece in pieces:
            if len(slack_text(piece)) > limit:
                raise ValueError('Singola riga troppo lunga per Slack; nessun invio eseguito.')
            candidate = current + '\n\n' + piece if current else piece
            if len(slack_text(candidate)) > limit or len(visual_blocks(candidate)) > 50:
                chunks.append(current)
                current = piece
            else:
                current = candidate
    if current:
        chunks.append(current)
    return chunks


def release_threads(markdown):
    """Split the recap's stable release headings; retain every diagnostic."""
    pattern = r'(?m)^\*\*(?:INTEROP|SEND) [^\n]+ — elementi da verificare\*\*$'
    headings = list(re.finditer(pattern, markdown))
    if not headings:
        return []
    generators = markdown.find('**Generatori — ultime esecuzioni su develop**', headings[-1].end())
    end = generators if generators >= 0 else len(markdown)
    context = markdown[:headings[0].start()].strip()
    if generators >= 0:
        context += '\n\n' + markdown[generators:].strip()
    threads = []
    for index, heading in enumerate(headings):
        section_end = headings[index + 1].start() if index + 1 < len(headings) else end
        blocks = [block.strip() for block in markdown[heading.end():section_end].split('\n\n') if block.strip()]
        root = heading.group()
        sdp_failed = sdp_warning = False
        if blocks and blocks[0].startswith('Stato:'):
            root += '\n' + blocks.pop(0)
        if blocks and blocks[0].startswith('SDP: '):
            sdp = blocks.pop(0).removeprefix('SDP: ')
            if blocks and blocks[0].startswith('**🔴 Generate SDP —'):
                sdp_failed = True
                root += '\n\n' + blocks.pop(0)
            if blocks and blocks[0].startswith('**🟠 Generate SDP**'):
                sdp_warning = True
                root += '\n\n' + blocks.pop(0)
            if sdp_failed or sdp_warning:
                if sdp.startswith('['):
                    root += '\n📄 ' + sdp + ' · Il piano potrebbe non essere aggiornato.'
            elif sdp.startswith('['):
                root += ('\n\n📄 **' + sdp + '**\n'
                         'Prima dello stand-up, verifica che tutte le attività di tua competenza '
                         'siano presenti nell’SDP e che le informazioni siano corrette.')
            else:
                root += '\n\nSDP: ' + sdp
        if blocks and blocks[0].startswith('Work item: **'):
            root += '\n\n' + blocks.pop(0)
        unavailable = blocks and blocks[0].startswith('Calendario NON DISPONIBILE:')
        skipped = blocks and blocks[0] == 'Calendario non richiesto.'
        alerts = re.findall(r'(?m)^\*\*([🔴🟠]) (Pianificazione|Avanzamento|Repository|Generazione|Tracciabilità) · ', '\n'.join(blocks))
        planning = sum(area == 'Pianificazione' for _, area in alerts)
        critical = int(sdp_failed) + sum(marker == '🔴' for marker, _ in alerts)
        legacy = sum(block.count('**Da attenzionare:') for block in blocks)
        warnings = int(sdp_warning) + legacy + sum(marker == '🟠' for marker, _ in alerts)
        repositories = sum(area == 'Repository' for _, area in alerts)
        generation = sum(area in ('Generazione', 'Tracciabilità') for _, area in alerts)
        progress = len(alerts) - planning - repositories - generation + legacy
        if unavailable or skipped:
            reason = '⚠️ Calendario non disponibile' if unavailable else 'Calendario non richiesto'
            if progress:
                root += (f'\n\n{reason}. Controlli basati sulle date non eseguiti.'
                         f'\nAvvisi di avanzamento su GitHub: **{progress}**')
            else:
                root += f'\n\n{reason}. Controlli di pianificazione e avanzamento non eseguiti.'
        else:
            root += (f'\n\n🔴 Criticità: **{critical}** · 🟠 Warning: **{warnings}**'
                     f'\nAvvisi di pianificazione: **{planning}** · Avvisi di avanzamento: **{progress}**')
        if repositories:
            root += f'\n🟠 Repository da verificare nel manifest: **{repositories}**'
        root += ('\nRecap completo nel thread'
                 '\n\n**Per lo stand-up**\nUsa il recap come riferimento per il tuo aggiornamento '
                 'e segnala eventuali discrepanze o punti da discutere.')
        if context:
            blocks.append('**Contesto del recap**\n\n' + context)
        threads.append({'root': root, 'replies': compact_replies(blocks)})
    return threads


def send_release_threads(markdown, channel, token):
    threads = release_threads(markdown)
    # Validate all messages before the first network write.
    for thread in threads:
        for text in [thread['root'], *thread['replies']]:
            payload(text, channel)
    if threads and (not token or not token.strip()):
        raise ValueError('SLACK_BOT_TOKEN non impostato.')
    roots = []
    message_count = 0
    for thread in threads:
        root_ts = None
        try:
            if message_count:
                time.sleep(1.1)
            root_ts = send(thread['root'], channel, token)
            message_count += 1
            roots.append(root_ts)
            print(f'Thread creato: {thread["root"].splitlines()[0]} (ts {root_ts}).')
            for text in thread['replies']:
                # Stay below Slack's per-channel chat.postMessage rate.
                time.sleep(1.1)
                send(text, channel, token, thread_ts=root_ts)
                message_count += 1
        except ValueError as exc:
            location = f'thread {root_ts}' if root_ts else 'messaggio principale'
            raise ValueError(f'Invio interrotto su {location}; {message_count} messaggi confermati. '
                             f'{exc} Verificare il canale prima di rilanciare: il rilancio crea nuovi thread.') from None
    return roots


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--output', type=Path)
    mode.add_argument('--send-threads', action='store_true')
    parser.add_argument('--channel', required=True)
    args = parser.parse_args()
    markdown = args.input.read_text(encoding='utf-8')
    if args.send_threads:
        try:
            roots = send_release_threads(markdown, args.channel, os.environ.get('SLACK_BOT_TOKEN', ''))
            print(f'Pubblicati {len(roots)} thread di release.')
        except ValueError as exc:
            print(str(exc), file=sys.stderr)
            sys.exit(1)
    else:
        args.output.write_text(json.dumps(payload(markdown, args.channel), ensure_ascii=False), encoding='utf-8')


if __name__ == '__main__':
    main()
