"""Publish the previewed report, splitting long messages into a single thread."""
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from release_recap.slack_payload import compact_replies, payload, send


def publish(markdown, channel, token):
    parts = compact_replies(markdown.strip().split('\n\n'))
    for part in parts:
        payload(part, channel)
    root = None
    for part in parts:
        if root:
            time.sleep(1.1)
        ts = send(part, channel, token, thread_ts=root)
        root = root or ts


if __name__ == '__main__':
    publish(Path(sys.argv[1]).read_text(), os.environ['SLACK_CHANNEL_ID'], os.environ['SLACK_BOT_TOKEN'])
