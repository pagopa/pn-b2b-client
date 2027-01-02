"""Simulate Drive responses without credentials or network calls."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import unittest
from unittest.mock import Mock

from jsonschema import ValidationError

from tools.generators.management.drive import FILE_ID, UPLOAD, CheckFailed, check


def response(content=b'', status=200, **changes):
    result = Mock(status_code=status, content=content, headers={'ETag': '"v1"'})
    result.json.return_value = dict({
        'id': FILE_ID, 'name': 'capacity-data.json', 'trashed': False, 'version': '1',
        'size': '3', 'permissions': [{'type': 'user'}, {'type': 'group'}],
        'capabilities': {'canEdit': True, 'canModifyContent': True, 'canShare': True}
    }, **changes)
    return result


class PublishingTest(unittest.TestCase):
    def setUp(self):
        self.enterContext(redirect_stdout(StringIO()))
        self.session = Mock()
        self.data = json.loads(Path(__file__).with_name('capacity-data.example.json').read_text())
        self.data['metadata']['run_id'] = '123'
        self.payload = json.dumps(self.data, ensure_ascii=False, separators=(',', ':')).encode()

    def test_default_is_read_only(self):
        self.session.request.side_effect = [response(), response(b'{}\n'), response()]
        check(self.session, self.data)
        self.assertEqual([c.args[0] for c in self.session.request.call_args_list], ['GET', 'GET', 'GET'])

    def test_guardrails(self):
        for replies in ([response(permissions=[{'type': 'anyone'}])], [response(status=403)], [response(status=404)], [response(name='draft.json')],
                        [response(trashed=True)], [response(capabilities={'canEdit': False})],
                        [response(), response(b'{"real":1}')],
                        [response(), response(b'{}'), response(version='2')]):
            with self.subTest(replies=replies):
                self.session.request.side_effect = replies
                with self.assertRaises((CheckFailed, ValidationError)):
                    check(self.session, self.data, True)
                self.assertTrue(all(c.args[0] == 'GET' for c in self.session.request.call_args_list))

    def test_incomplete_or_unsafe_permissions_block_both_metadata_checks(self):
        missing = response()
        del missing.json.return_value['permissions']
        for info in (missing, response(permissions=[]), response(permissions=None),
                     response(permissions=[{}]), response(permissions=[{'type': 'domain'}]),
                     response(capabilities={'canEdit': True, 'canModifyContent': True, 'canShare': False})):
            for replies in ([info], [response(), response(b'{}'), info]):
                with self.subTest(info=info, count=len(replies)):
                    self.session.reset_mock()
                    self.session.request.side_effect = replies
                    with self.assertRaises(CheckFailed):
                        check(self.session, self.data, True)
                    self.assertTrue(all(c.args[0] == 'GET' for c in self.session.request.call_args_list))

    def test_no_unconditional_update_even_if_version_unchanged(self):
        for publish in (True, False):
            for etag in (None, '', '*', 'W/"v1"'):
                with self.subTest(publish=publish, etag=etag):
                    self.session.reset_mock()
                    latest = response()
                    latest.headers = {} if etag is None else {'ETag': etag}
                    self.session.request.side_effect = [response(), response(b'{}'), latest]
                    with self.assertRaisesRegex(CheckFailed, 'ETag'):
                        check(self.session, self.data, publish)
                    self.assertTrue(all(c.args[0] == 'GET' for c in self.session.request.call_args_list))

    def test_precondition_failure_never_retries_unconditionally(self):
        self.session.request.side_effect = [response(), response(b'{}'), response(), response(status=412)]
        with self.assertRaisesRegex(CheckFailed, '412'):
            check(self.session, self.data, True)
        self.assertEqual(self.session.request.call_count, 4)

    def test_write_and_verify(self):
        self.session.request.side_effect = [response(), response(b'{}'), response(), response(), response(self.payload)]
        check(self.session, self.data, True)
        write = self.session.request.call_args_list[3]
        self.assertEqual(write.args, ('PATCH', UPLOAD))
        self.assertEqual(write.kwargs['data'], self.payload)
        self.assertEqual(write.kwargs['headers']['If-Match'], '"v1"')

    def test_newer_snapshot_is_preserved(self):
        self.session.request.side_effect = [response(), response(self.payload)]
        self.data['metadata']['generated_at'] = '2027-01-14T23:00:00+01:00'
        with self.assertRaisesRegex(CheckFailed, 'recente'):
            check(self.session, self.data, True)
        self.assertEqual(self.session.request.call_count, 2)

    def test_mismatch_fails(self):
        self.session.request.side_effect = [response(), response(self.payload), response(), response(), response(b'{}')]
        with self.assertRaisesRegex(CheckFailed, 'diverso'):
            check(self.session, self.data, True)
