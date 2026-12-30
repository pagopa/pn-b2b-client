import io
import json
from tempfile import TemporaryDirectory
from http.client import IncompleteRead
from urllib.parse import urlsplit
import copy
from urllib.error import HTTPError
from contextlib import redirect_stdout, redirect_stderr
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from enrichment import enrich, read_json
from sdp_generator import load_manifest, render, main

ROOT = Path(__file__).resolve().parents[4]
STORAGE_ROOT = '<div xmlns:ac="http://atlassian.com/content">'


class EnrichmentTests(unittest.TestCase):
    def setUp(self):
        self.release = load_manifest(ROOT / 'releases/template.yaml')
        self.item = self.release['work-items'][0]
        self.item.update(title=None, qa_epic='QA-123')

    def read(self, url, token, missing_ok=False):
        if urlsplit(url).hostname == 'api.github.com':
            return {'type': 'file'}
        return {'fields': {'summary': '<Titolo> & Jira', 'status': {
            'name': 'In lavorazione', 'statusCategory': {'key': 'indeterminate'}}}}

    def test_without_branch_keeps_jira_and_skips_pst_lookup(self):
        from sdp_generator import validate
        del self.item['repo'], self.item['branch']
        self.item['strategies'] = ['NRT TA STANDARD', 'NRT TM AD-HOC']
        validate(self.release)
        with (patch.dict(os.environ, JIRA_API_TOKEN='test', JIRA_CLOUD_ID='0' * 32),
              patch.object(self, 'read', wraps=self.read) as reader):
            result = enrich(self.release, reader)
        self.assertEqual(reader.call_count, 2)
        self.assertEqual(result['work-items'][0]['_qa_status'], 'In lavorazione')
        for storage in (True, False):
            output = render(result, storage=storage)
            self.assertIn('Non applicabile', output)
            self.assertIn('QA-123', output)
            self.assertNotIn('Apri PST', output)

    def test_details_links_resolve_to_each_activity_with_details(self):
        self.item.update(notes='Nota <1>', risks=None, dependencies=[])
        second = dict(self.item, sequence=self.item['sequence'] + 1, notes=None,
                      dependencies=['Prerequisito'])
        third = dict(second, sequence=second['sequence'] + 1, dependencies=[])
        self.release['work-items'] += [second, third]
        storage = render(self.release, storage=True)
        markdown = render(self.release)
        for item in (self.item, second):
            anchor = f"{item['id'].lower()}-{item['sequence']}"
            self.assertEqual(storage.count(f'href="#{anchor}">Dettagli</a>'), 1)
            self.assertEqual(storage.count(f'<h6>{anchor}</h6>'), 1)
            self.assertIn(f'[Dettagli](#{anchor})', markdown)
            self.assertIn(f'<a id="{anchor}"></a>', markdown)
        self.assertEqual(storage.count('>Dettagli</a>'), 2)
        self.assertNotIn('ac:structured-macro', storage)
        self.assertEqual(storage.count('<hr />'), 1)
        next_heading = f"<h6>{second['id'].lower()}-{second['sequence']}</h6>"
        self.assertIn(f'Nota &lt;1&gt;</h6>\n\n<hr />\n{next_heading}', storage)
        self.assertIn('<br /><strong>Note:</strong> Nota &lt;1&gt;</h6>', storage)
        self.assertIn('<br /><strong>Dipendenze:</strong> Prerequisito</h6>', storage)

    @patch.dict(os.environ, {'JIRA_API_TOKEN': 'secret', 'JIRA_CLOUD_ID': 'f985e071-a2d6-442d-a5f4-a425cf8beb72'})
    def test_enrichment_render_and_no_manifest_mutation(self):
        before = copy.deepcopy(self.release)
        result = enrich(self.release, self.read)
        self.assertEqual(self.release, before)
        self.assertEqual(result['work-items'][0]['_qa_status'], 'In lavorazione')
        for storage in (False, True):
            output = render(result, storage=storage)
            self.assertNotIn('Stato QA', output)
            self.assertIn('&lt;Titolo&gt;', output)
            self.assertIn('pst-output/pst_QA-123.md', output)
            self.assertNotIn('Seq.', output)
            self.assertNotIn('Note / Rischi / Dipendenze', output)
            self.assertIn('Quadro di sintesi', output)
            self.assertIn('Note, rischi e dipendenze', output)
        self.assertIn('href="https://pagopa.atlassian.net/browse/QA-123"', render(result, storage=True))

    @patch.dict(os.environ, {'JIRA_API_TOKEN': 'secret', 'JIRA_CLOUD_ID': 'f985e071-a2d6-442d-a5f4-a425cf8beb72'})
    def test_missing_pst_and_cached_epic(self):
        duplicate = copy.deepcopy(self.item)
        duplicate.update(id='PN-999', title='Titolo esplicito')
        self.release['work-items'].append(duplicate)
        calls = []
        def read(url, token, missing_ok=False):
            calls.append(url)
            return None if missing_ok else self.read(url, token)
        result = enrich(self.release, read)
        self.assertNotIn('_pst_url', result['work-items'][0])
        self.assertEqual(sum(urlsplit(u).hostname == 'api.github.com' for u in calls), 1)
        self.assertEqual(sum('/issue/QA-123?' in u for u in calls), 1)
        self.assertEqual(result['work-items'][1]['title'], 'Titolo esplicito')

    @patch.dict(os.environ, {'JIRA_API_TOKEN': ''})
    def test_missing_credentials_fail(self):
        with self.assertRaisesRegex(ValueError, 'JIRA_API_TOKEN'):
            enrich(self.release, self.read)

    @patch.dict(os.environ, JIRA_API_TOKEN='secret', JIRA_CLOUD_ID='0' * 32)
    def test_incomplete_jira_fields_stop_before_github(self):
        for fields, expected in [
            ({'summary': None}, 'Summary Jira assente'),
            ({'summary': 'Title', 'status': {}}, 'Stato Jira assente'),
            ({'summary': 'Title', 'status': {'name': '  '}}, 'Stato Jira assente'),
        ]:
            def reader(url, token):
                self.assertEqual(urlsplit(url).hostname, 'api.atlassian.com')
                self.assertEqual(urlsplit(url).query, 'fields=summary,status')
                return {'fields': fields}

            with self.subTest(fields=fields), self.assertRaisesRegex(ValueError, expected):
                enrich(self.release, reader)

    def test_summary_unknown_and_unestimated(self):
        self.item['size'] = None
        output = render(self.release)
        self.assertIn('0 gg/uomo su 0 attività; 1 da stimare', output)
        self.assertIn('| 1 | 0 | 0 | 0 | 1 |', output)

    def test_transport_errors_are_sanitized_and_only_404_is_missing(self):
        with patch('enrichment.request.build_opener') as opener:
            for code in (403, 404, 500):
                opener.return_value.open.side_effect = HTTPError('https://api.github.com/test', code, 'secret', {}, None)
                if code == 404:
                    self.assertIsNone(read_json('https://api.github.com/test', 'secret', missing_ok=True))
                else:
                    with self.assertRaisesRegex(ValueError, f'HTTP {code}') as raised:
                        read_json('https://api.github.com/test', 'secret', missing_ok=True)
                    self.assertNotIn('secret', str(raised.exception))

    @patch.dict(os.environ, JIRA_API_TOKEN='secret', JIRA_CLOUD_ID='0' * 32)
    def test_jira_404_identifies_manifest_role_and_stops_before_writing(self):
        self.release['status'] = 'in-progress'
        self.item['id'] = 'PN-456'
        for title, expected in [(None, 'work item di prodotto PN-456'), ('Titolo', 'QE Epic QA-123')]:
            self.item['title'] = title
            with (self.subTest(expected=expected),
                  patch('sdp_generator.load_manifest', return_value=self.release),
                  patch('enrichment.request.build_opener') as opener,
                  patch('confluence.ConfluenceClient') as client_class,
                  redirect_stderr(io.StringIO()) as errors):
                client = client_class.return_value
                client.parent_space.return_value = '10'
                client.publication_page.return_value = None
                opener.return_value.open.side_effect = HTTPError('https://secret', 404, 'secret', {}, None)
                self.assertEqual(main(['unused.yaml']), 1)
                self.assertIn(f'Errore SDP: Jira · {expected} · HTTP 404. Issue non trovata o non visibile.',
                              errors.getvalue())
                self.assertNotIn('secret', errors.getvalue())
                self.assertNotIn('api.atlassian.com', errors.getvalue())
                client.save_page.assert_not_called()

    @patch.dict(os.environ, JIRA_API_TOKEN='secret', JIRA_CLOUD_ID='0' * 32)
    def test_github_error_is_distinct_from_jira(self):
        def reader(url, token, missing_ok=False):
            if missing_ok:
                return read_json(url, token, missing_ok=True)
            return self.read(url, token)

        with patch('enrichment.request.build_opener') as opener:
            opener.return_value.open.side_effect = HTTPError('https://secret', 503, 'secret', {}, None)
            with self.assertRaisesRegex(ValueError, r'^GitHub · PST QA-123 · HTTP 503\.$'):
                enrich(self.release, reader)

    def test_read_failure_prevents_publication(self):
        self.release['status'] = 'in-progress'
        with patch('sdp_generator.load_manifest', return_value=self.release), patch('enrichment.enrich', side_effect=ValueError('Jira unavailable')), patch('confluence.ConfluenceClient') as client_class:
            client = client_class.return_value
            client.parent_space.return_value = '10'
            client.publication_page.return_value = None
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as errors:
                self.assertEqual(main(['unused.yaml']), 1)
            self.assertIn('Jira unavailable', errors.getvalue())
            client.save_page.assert_not_called()

    def test_jira_failure_records_safe_context_before_any_confluence_write(self):
        self.release.update(product='SEND', version='GA27Q1.A', status='in-progress')
        self.item.update(id='PN-21882', qa_epic='QA-20234', title='Example')
        with TemporaryDirectory() as folder:
            report = Path(folder) / 'results.jsonl'
            summary = Path(folder) / 'summary'
            with (patch.dict(os.environ, SDP_REPORT=str(report), GITHUB_STEP_SUMMARY=str(summary),
                             GITHUB_RUN_ID='123', GITHUB_SHA='a' * 40, JIRA_CLOUD_ID='0' * 32,
                             JIRA_API_TOKEN='secret'),
                  patch('sdp_generator.load_manifest', return_value=self.release),
                  patch('enrichment.request.build_opener') as opener,
                  patch('confluence.ConfluenceClient') as client, redirect_stderr(io.StringIO())):
                client.return_value.publication_page.return_value = None
                opener.return_value.open.side_effect = HTTPError('https://secret', 404, 'secret', {}, None)
                self.assertEqual(main(['releases/send/GA27Q1.A.yaml']), 1)
                client.return_value.save_page.assert_not_called()
            event = json.loads(report.read_text())
            self.assertTrue(event['failed'])
            self.assertEqual((event['key'], event['items'], event['http']), ('QA-20234', ['PN-21882'], 404))
            self.assertIn('HTTP 404', summary.read_text())
            self.assertNotIn('secret', summary.read_text() + report.read_text())

    def test_truncated_response_is_sanitized(self):
        with patch('enrichment.request.build_opener') as opener:
            response = opener.return_value.open.return_value.__enter__.return_value
            response.read.side_effect = IncompleteRead(b'secret', 100)
            with self.assertRaisesRegex(ValueError, 'connessione o risposta non valida') as raised:
                read_json('https://api.github.com/test', 'secret')
            self.assertNotIn('secret', str(raised.exception))

    def test_compact_tables_and_inline_jira_links(self):
        from xml.etree import ElementTree as ET
        root = ET.fromstring(STORAGE_ROOT + render(self.release, storage=True) + '</div>')
        self.assertIsNone(root.find('h1'))
        self.assertEqual(root.find('p/strong').text, 'Trimestre:')
        self.assertIsNotNone(root.find('h2'))
        self.assertIsNotNone(root.find('p'))
        for cell in root.findall('.//th') + root.findall('.//td'):
            self.assertEqual([child.tag for child in cell], ['h6'])
        plan = root.findall('table')[2]
        headers = [node.text for node in plan.findall('.//th/h6')]
        self.assertEqual(headers, ['Work item Prodotto', 'QA Epic', 'Strategia', 'Effort (gg/uomo)', 'Risorse', 'Priorità', 'PST'])
        self.assertEqual(plan.findall('colgroup/col')[3].get('style'), 'width: 90px;')
        row = plan.findall('./tbody/tr')[1]
        for index, key in ((0, self.item['id']), (1, self.item['qa_epic'])):
            link = row[index].find('h6/a')
            self.assertEqual(link.get('data-card-appearance'), 'inline')
            self.assertEqual(link.get('href'), 'https://pagopa.atlassian.net/browse/' + key)
            self.assertEqual(link.text, link.get('href'))

    def test_effort_badges_boundaries_and_missing_estimate(self):
        from sdp_generator import effort_badge
        for size, tag in [(0, 'XSS'), (0.5, 'XS'), (1, 'XS'), (1.5, 'S'),
                          (3, 'S'), (3.5, 'M'), (5, 'M'), (5.5, 'L'),
                          (7, 'L'), (7.5, 'XL'), (10, 'XL'), (10.5, 'XXL')]:
            with self.subTest(size=size):
                self.assertEqual(effort_badge(size).label, tag)
        self.assertEqual(effort_badge(None).label, 'Da stimare')

    def test_effort_classification_uses_unrounded_estimate(self):
        from sdp_generator import effort_badge
        for size, expected in [(1.0000001, 'S'),
                               (10.000001, 'XXL'),
                               (3.0, 'S'), (12.0, 'XXL')]:
            with self.subTest(size=size):
                self.assertEqual(effort_badge(size).label, expected)

    def test_badges_keep_h6_and_escape_resource_names(self):
        from xml.etree import ElementTree as ET
        self.item['resources'] = [{'name': '<script> & Mario', 'role': 'TA'}]
        output = render(self.release, storage=True)
        root = ET.fromstring(STORAGE_ROOT + output + '</div>')
        row = root.findall('table')[2].findall('./tbody/tr')[1]
        self.assertEqual(row[2].find('h6/span').text, 'TA VERTICALE')
        self.assertEqual(row[3].find('h6/span').text, 'L')
        self.assertEqual(row[4].find('h6/span').text, 'TA')
        self.assertNotIn('<script>', output)
        self.assertIn('&lt;script&gt; &amp; Mario', output)
        self.assertIn('LEGENDA', output)

    def test_legend_matches_original_labels_and_separates_badges(self):
        from xml.etree import ElementTree as ET
        output = render(self.release, storage=True)
        root = ET.fromstring(STORAGE_ROOT + output + '</div>')
        legend = root.find("h6[strong='EFFORT SIZE:']")
        badges = legend.findall('span')
        self.assertEqual([badge.text for badge in badges],
                         ['XSS (=0)', 'XS (<=1)', 'S (2-3)', 'M (4-5)',
                          'L (6-7)', 'XL (8-10)', 'TA', 'TM'])
        for badge in badges[:5]:
            self.assertEqual(badge.tail, '\u2003')
        self.assertEqual(badges[6].tail, '\u2003')
        strategies = root.find("h6[strong='STRATEGIA:']").findall('span')
        for badge in strategies[:-1]:
            self.assertEqual(badge.tail, '\u2003')
