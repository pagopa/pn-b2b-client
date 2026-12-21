"""Post only the report title and totals in the channel, with details in a thread."""
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from release_recap.slack_payload import compact_replies, payload, send


def publish(markdown, channel, token):
    title, totals, *details = markdown.strip().split('\n\n')
    if not title.startswith('# Generate Contribution Report · ') or not totals.startswith('pn-b2b-client + qe_suit · '):
        raise ValueError('Intestazione del report non riconosciuta. Nessun invio eseguito.')
    summary = f'{title}\n\n{totals}'
    replies = compact_replies(details)
    for part in [summary, *replies]:
        payload(part, channel)
    root = send(summary, channel, token)
    for reply in replies:
        time.sleep(1.1)
        send(reply, channel, token, thread_ts=root)


if __name__ == '__main__':
    publish(Path(sys.argv[1]).read_text(), os.environ['SLACK_CHANNEL_ID'], os.environ['SLACK_BOT_TOKEN'])
