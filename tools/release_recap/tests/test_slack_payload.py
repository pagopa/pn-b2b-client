from pathlib import Path
import sys
import unittest
import io
from unittest.mock import patch
from urllib.error import HTTPError, URLError
import socket
import ssl

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from slack_payload import payload, slack_text, send, release_threads, send_release_threads, compact_replies, visual_blocks


class SlackTest(unittest.TestCase):
    def test_native_headers_and_dividers_visually_separate_people(self):
        markdown = ('### Assegnatario: Alice Example\n\n'
                    '**QA-123 · PIN-1 — Alice Example**\nEffort: 1 gg.\n'
                    '**Da attenzionare: PST non disponibile.**\n\n'
                    '### Assegnatario: Bob Example\n\n'
                    '**QA-456 · PN-1 — Bob Example**\nEffort: 2 gg.')
        result = payload(markdown, 'C0CNVGFFP8T')
        blocks = result['blocks']
        self.assertEqual([block['type'] for block in blocks], ['header', 'section', 'divider', 'header', 'section'])
        self.assertEqual(blocks[0]['text']['text'], '👤 Alice Example')
        self.assertEqual(blocks[3]['text']['text'], '👤 Bob Example')
        self.assertIn('*QA-123 · PIN-1*', blocks[1]['text']['text'])
        self.assertNotIn('Alice Example', blocks[1]['text']['text'])
        self.assertIn('⚠️ Da attenzionare', blocks[1]['text']['text'])
        self.assertIn('Alice Example', result['text'])  # accessible fallback

    def test_native_sections_respect_text_limit(self):
        markdown = '### Assegnatario: Alice\n\n' + '\n\n'.join('x' * 2000 for _ in range(4))
        blocks = visual_blocks(markdown)
        sections = [block for block in blocks if block['type'] == 'section']
        self.assertEqual(len(sections), 4)
        self.assertTrue(all(len(block['text']['text']) <= 2900 for block in sections))

    def test_native_block_limit_splits_only_when_needed(self):
        paragraphs = []
        for i in range(25):
            paragraphs += [f'### Assegnatario: Person {i}', f'**QA-{i+1} · PIN-{i+1} — Person {i}**\nEffort: 1 gg.']
        chunks = compact_replies(paragraphs)
        self.assertGreater(len(chunks), 1)
        self.assertEqual('\n\n'.join(chunks), '\n\n'.join(paragraphs))
        self.assertTrue(all(len(visual_blocks(chunk)) <= 50 for chunk in chunks))

    def report(self):
        return ('# Release Recap\n\nGenerato: oggi.\n\n'
                '**INTEROP 2.26.0 — elementi da verificare**\n\nStato: in-progress.\n\n'
                '**QA-123 · PIN-1 — Alice**\nEffort: 1 gg.\n\n'
                '**SEND 1.0 — elementi da verificare**\n\nStato: planned.\n\n'
                '**QA-456 · PN-1 — Bob**\nPST non disponibile.\n\n'
                '**Generatori — ultime esecuzioni su develop**\n\nGenerate PST: riuscita.\n')

    def test_one_thread_per_release_and_shared_context_preserved(self):
        threads = release_threads(self.report())
        self.assertEqual(len(threads), 2)
        self.assertIn('INTEROP 2.26.0', threads[0]['root'])
        self.assertNotIn('Bob', '\n'.join(threads[0]['replies']))
        self.assertIn('Alice', threads[0]['replies'][0])
        self.assertIn('Bob', threads[1]['replies'][0])
        for thread in threads:
            self.assertEqual(len(thread['replies']), 1)
            self.assertIn('Generato: oggi.', thread['replies'][-1])
            self.assertIn('Generate PST: riuscita.', thread['replies'][-1])

    def test_sdp_link_and_standup_guidance_are_in_release_header(self):
        url = 'https://pagopa.atlassian.net/wiki/pages/viewpage.action?pageId=123'
        report = self.report().replace(
            'Stato: in-progress.\n\n',
            f'Stato: in-progress.\n\nSDP: [Apri l’SDP in Confluence]({url})\n\n',
        ).replace('Stato: planned.\n\n', 'Stato: planned.\n\nSDP: link non disponibile.\n\n')
        interop, send_thread = release_threads(report)
        root = payload(interop['root'], 'C0CNVGFFP8T')['text']
        self.assertIn(f'<{url}|Apri l’SDP in Confluence>', root)
        self.assertIn('Prima dello stand-up, verifica', root)
        self.assertIn('*Per lo stand-up*', root)
        self.assertNotIn(url, '\n'.join(interop['replies']))
        self.assertIn('SDP: link non disponibile.', send_thread['root'])
        self.assertNotIn(url, send_thread['root'])

    def test_replies_use_correct_release_root_without_broadcast(self):
        with patch('slack_payload.send', side_effect=['1.001', '1.002', '2.001', '2.002']) as post, patch('slack_payload.time.sleep') as sleep:
            roots = send_release_threads(self.report(), 'C0CNVGFFP8T', 'test-token')
        self.assertEqual(roots, ['1.001', '2.001'])
        self.assertEqual(post.call_args_list[0].kwargs, {})
        self.assertEqual(post.call_args_list[1].kwargs, {'thread_ts': '1.001'})
        self.assertEqual(post.call_args_list[2].kwargs, {})
        self.assertEqual(post.call_args_list[3].kwargs, {'thread_ts': '2.001'})
        self.assertEqual(sleep.call_count, 3)
        reply = payload('reply', 'C0CNVGFFP8T', '1.001')
        self.assertEqual(reply['thread_ts'], '1.001')
        self.assertFalse(reply['reply_broadcast'])

    def test_partial_send_stops_without_retrying_or_starting_other_release(self):
        with patch('slack_payload.send', side_effect=['1.001', ValueError('failure')]) as post, patch('slack_payload.time.sleep'):
            with self.assertRaisesRegex(ValueError, '1 messaggi confermati'):
                send_release_threads(self.report(), 'C0CNVGFFP8T', 'test-token')
        self.assertEqual(post.call_count, 2)

    def test_validate_entire_plan_before_sending(self):
        report = self.report().replace('Effort: 1 gg.', 'x' * 39001)
        with patch('slack_payload.send') as post, self.assertRaisesRegex(ValueError, 'troppo lunga'):
            send_release_threads(report, 'C0CNVGFFP8T', 'test-token')
        post.assert_not_called()

    def test_no_active_release_produces_no_messages(self):
        with patch('slack_payload.send') as post:
            self.assertEqual(send_release_threads('# Release Recap\nNessuna release attiva.', 'C0CNVGFFP8T', 'test-token'), [])
        post.assert_not_called()

    def test_other_allocation_details_stay_in_release_thread(self):
        report = self.report().replace('Effort: 1 gg.', 'Effort: 1 gg.\n\n**Dettaglio altre allocazioni — escluse dal confronto**\n\n**QA-123 · PIN-1**\n- Charlie: 2 gg.')
        threads = release_threads(report)
        self.assertIn('Charlie: 2 gg.', threads[0]['replies'][0])
        self.assertIn('Dettaglio altre allocazioni', threads[0]['replies'][0])
        self.assertNotIn('Charlie', '\n'.join(threads[1]['replies']))

    def test_long_details_split_without_losing_paragraphs(self):
        blocks = [f'Activity {i}: ' + 'x' * 40 for i in range(10)]
        chunks = compact_replies(blocks, limit=150)
        self.assertGreater(len(chunks), 1)
        self.assertEqual('\n\n'.join(chunks), '\n\n'.join(blocks))
        self.assertTrue(all(len(slack_text(chunk)) <= 150 for chunk in chunks))

    def test_root_counts_attention_signals(self):
        report = self.report().replace('Effort: 1 gg.', 'Effort: 1 gg.\n**Da attenzionare: PST assente.**')
        threads = release_threads(report)
        self.assertIn('Avvisi di avanzamento: **1**', threads[0]['root'])
        self.assertIn('Avvisi di avanzamento: **0**', threads[1]['root'])

    def test_connection_errors_are_distinguished_without_echoing_details(self):
        cases = [(URLError(ssl.SSLCertVerificationError('private detail')), 'certificato HTTPS'),
                 (URLError(socket.gaierror('private detail')), 'DNS'),
                 (URLError(TimeoutError('private detail')), 'Timeout'),
                 (HTTPError('https://slack.com', 429, 'private detail', {}, None), 'HTTP 429')]
        for error, expected in cases:
            with self.subTest(expected=expected), patch('slack_payload.request.urlopen', side_effect=error):
                with self.assertRaises(ValueError) as caught:
                    send('recap', 'C0CNVGFFP8T', 'test-token')
                self.assertIn(expected, str(caught.exception))
                self.assertNotIn('private detail', str(caught.exception))

    def test_send_validates_slack_success_and_channel(self):
        response = io.BytesIO(b'{"ok":true,"channel":"C0CNVGFFP8T","ts":"123.456"}')
        with patch('slack_payload.request.urlopen', return_value=response) as post:
            self.assertEqual(send('recap', 'C0CNVGFFP8T', 'test-token'), '123.456')
        self.assertEqual(post.call_count, 1)
        req = post.call_args.args[0]
        self.assertEqual(req.full_url, 'https://slack.com/api/chat.postMessage')
        self.assertEqual(req.get_header('Authorization'), 'Bearer test-token')

    def test_slack_http_success_with_api_error_is_rejected(self):
        with patch('slack_payload.request.urlopen', return_value=io.BytesIO(b'{"ok":false,"error":"not_in_channel"}')):
            with self.assertRaisesRegex(ValueError, 'not_in_channel'):
                send('recap', 'C0CNVGFFP8T', 'test-token')

    def test_network_failure_does_not_retry_or_expose_token(self):
        with patch('slack_payload.request.urlopen', side_effect=URLError('test-token')) as post:
            with self.assertRaises(ValueError) as error:
                send('recap', 'C0CNVGFFP8T', 'test-token')
        self.assertNotIn('test-token', str(error.exception))
        self.assertEqual(post.call_count, 1)

    def test_readable_slack_format_with_links(self):
        text = slack_text('# Release Recap\n**INTEROP 2.26.0**\n- **QA-123:** [Leggi PST](https://example/pst).')
        self.assertIn('*Release Recap*', text)
        self.assertIn('*INTEROP 2.26.0*', text)
        self.assertIn('*QA-123:* <https://example/pst|Leggi PST>', text)
        self.assertNotIn('**', text)

    def test_mentions_are_escaped_and_unfurls_disabled(self):
        result = payload('Hello <!channel> <@U123> & more', 'C0CNVGFFP8T')
        self.assertNotIn('<!channel>', result['text'])
        self.assertNotIn('<@U123>', result['text'])
        self.assertEqual(result['channel'], 'C0CNVGFFP8T')
        self.assertFalse(result['unfurl_links'])
        self.assertFalse(result['unfurl_media'])

    def test_oversized_report_is_not_silently_truncated(self):
        with self.assertRaisesRegex(ValueError, 'troppo lungo'):
            payload('x' * 39001, 'C0CNVGFFP8T')

    def test_invalid_channel_is_rejected(self):
        with self.assertRaises(ValueError):
            payload('report', '#general')
