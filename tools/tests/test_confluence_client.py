"""Offline publication safeguards shared by SDP and Checklist."""
import unittest
from unittest.mock import Mock

from tools.integrations.confluence import ConfluenceClient


class ConfluenceClientTest(unittest.TestCase):
    def setUp(self):
        self.client = object.__new__(ConfluenceClient)
        self.client.call = Mock()
        self.page = dict(id='42', title='Plan', parentId='8', spaceId='7',
                         status='current', version={'number': 3})
        self.client.pages = Mock(return_value=[self.page])

    def save(self, page):
        return self.client.save_page(space='7', parent_id='8', title='Plan', existing=page,
                                     content='Updated', message='Test')

    def test_incomplete_search_is_not_an_absent_page(self):
        self.client.pages.return_value = [{'id': '42'}]
        with self.assertRaisesRegex(ValueError, 'Titolo'):
            self.client.publication_page('7', '8', 'Plan')
        self.client.call.assert_not_called()

    def test_identity_change_between_search_and_read(self):
        for changed in (dict(id='43'), dict(spaceId='9'), dict(title='Other')):
            with self.subTest(changed=changed):
                self.client.call.return_value = dict(self.page, **changed)
                with self.assertRaisesRegex(ValueError, 'Identità'):
                    self.client.publication_page('7', '8', 'Plan')

    def test_bad_version_prevents_write(self):
        for version in (None, {}, {'number': True}, {'number': 0}, {'number': '3'}):
            with self.subTest(version=version), self.assertRaisesRegex(ValueError, 'Versione'):
                self.save(dict(self.page, version=version))
        self.client.call.assert_not_called()

    def test_unexpected_confirmation_never_retries(self):
        self.client.call.return_value = {'id': '43'}
        with self.assertRaisesRegex(ValueError, 'Conferma'):
            self.save(self.page)
        self.client.call.assert_called_once()
        method, path, payload = self.client.call.call_args.args
        self.assertEqual((method, path, payload['version']['number']), ('PUT', '/pages/42', 4))
