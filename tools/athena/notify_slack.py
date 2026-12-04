"""Publish Athena's result as an independent Slack message."""

import json
import os
from pathlib import Path
import re
import sys
from http.client import HTTPException
from urllib.request import Request
from http_client import open_authenticated


def main():
    channel = os.environ['ATHENA_SLACK_CHANNEL_ID']
    token = os.environ.get('SLACK_BOT_TOKEN', '')
    epic = os.environ['ATHENA_EPIC']
    status = os.environ['ATHENA_JOB_STATUS']
    run_url = os.environ['ATHENA_RUN_URL']
    if not re.fullmatch(r'[CG][A-Z0-9]{8,}', channel) or not token:
        raise ValueError('Configurare canale e SLACK_BOT_TOKEN per Athena.')
    review = Path(os.environ['ATHENA_OUTPUT_DIR']) / 'review.md'
    if status == 'success' and review.is_file():
        body = review.read_text(encoding='utf-8')
        # A plain-text section preserves the generated review without interpreting mentions.
        text = f'Athena — Review completata per {epic}\n{run_url}\n\n{body}'
        if len(text) > 35000:
            text = text[:34500] + '\n\nReview abbreviata. Testo completo nella run GitHub.'
    else:
        text = f'Athena — Review non completata per {epic}. Esito: {status}\nDettagli: {run_url}'
    request = Request(
        'https://slack.com/api/chat.postMessage',
        data=json.dumps({
            'channel': channel, 'text': text, 'mrkdwn': False,
            'unfurl_links': False, 'unfurl_media': False, 'parse': 'none',
        }).encode(),
        headers={'Authorization': f'Bearer {token}', 'Content-Type': 'application/json; charset=utf-8'},
    )
    with open_authenticated(request, timeout=30) as response:
        result = json.load(response)
    if not isinstance(result, dict) or result.get('ok') is not True:
        code = result.get('error', '') if isinstance(result, dict) else ''
        safe = code if isinstance(code, str) and re.fullmatch(r'[a-z_]+', code) else 'risposta non valida'
        raise ValueError(f'Invio Slack fallito: {safe}')


if __name__ == '__main__':
    try:
        main()
    except (OSError, HTTPException, ValueError, KeyError) as exc:
        print(f'Errore notifica Athena: {exc}', file=sys.stderr)
        sys.exit(1)
