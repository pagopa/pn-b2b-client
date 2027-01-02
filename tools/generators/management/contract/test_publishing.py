"""Simulate Drive responses without credentials or network calls."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

from jsonschema import ValidationError

from tools.generators.management import drive
from tools.generators.management.drive import ACCOUNT, FILE_ID, UPLOAD, CheckFailed, check

OWNER = {'type': 'user', 'role': 'owner', 'emailAddress': 'owner@example.org'}
WRITER = {'type': 'user', 'role': 'writer', 'emailAddress': ACCOUNT}
READER = {'type': 'group', 'role': 'reader', 'emailAddress': 'team@example.org'}


def response(content=b'', status=200, **changes):
    result = Mock(status_code=status, content=content, headers={})
    result.json.return_value = dict({
        'id': FILE_ID, 'name': 'capacity-data.json', 'trashed': False, 'version': '1', 'etag': '"v1"',
        'size': '3', 'permissions': [OWNER, WRITER, READER],
        'capabilities': {'canEdit': True, 'canModifyContent': True, 'canShare': True}
    }, **changes)
    return result


class PublishingTest(unittest.TestCase):
    def setUp(self):
        self.enterContext(redirect_stdout(StringIO()))
        self.enterContext(patch.dict('os.environ', {
            'CAPACITY_DRIVE_ALLOWLIST': 'Owner@example.org\ngroup:team@example.org',
            'PROBE_DRIVE_FILE': 'false', 'CAPACITY_DRIVE_WRITE_SCOPE': '',
        }))
        self.session = Mock()
        self.data = json.loads(Path(__file__).with_name('capacity-data.example.json').read_text())
        self.data['metadata']['run_id'] = '123'
        self.payload = json.dumps(self.data, ensure_ascii=False, separators=(',', ':')).encode()

    def test_missing_or_invalid_policy_stops_before_drive(self):
        for value in ('', '*', 'group:team@example.org', ACCOUNT, 'owner@example.org\n*@example.org'):
            with self.subTest(value=value), patch.dict('os.environ', {'CAPACITY_DRIVE_ALLOWLIST': value}):
                with self.assertRaises(CheckFailed):
                    check(self.session, self.data, True)
                self.session.request.assert_not_called()

    def test_unauthorized_recipient_or_role_at_either_check(self):
        for permissions in ([OWNER], [WRITER], [OWNER, WRITER, {'type': 'user', 'role': 'reader'}],
                            [OWNER, WRITER, dict(READER, emailAddress='unknown@example.org')],
                            [OWNER, WRITER, dict(READER, type='user')],
                            [OWNER, WRITER, dict(READER, role='writer')],
                            [OWNER, dict(WRITER, pendingOwner=True)],
                            [OWNER, WRITER, dict(READER, deleted=True)],
                            [dict(OWNER, emailAddress='other@example.org'), WRITER]):
            for prefix in ([], [response(), response(b'{}')]):
                with self.subTest(permissions=permissions, second=bool(prefix)):
                    self.session.reset_mock()
                    self.session.request.side_effect = [*prefix, response(permissions=permissions)]
                    with self.assertRaises(CheckFailed) as err:
                        check(self.session, self.data, True)
                    self.assertNotIn('@', str(err.exception))
                    self.assertTrue(all(c.args[0] == 'GET' for c in self.session.request.call_args_list))

    def test_scope_and_probe_never_escalate(self):
        for publish, probe, scope in [(False, False, 'drive.readonly'), (False, True, 'drive.file'),
                                      (True, True, 'drive.file'), (True, False, 'drive.file')]:
            with self.subTest(publish=publish, probe=probe), \
                    patch.dict('os.environ', {'PROBE_DRIVE_FILE': str(probe).lower()}), \
                    patch.object(drive.Credentials, 'from_service_account_info') as credentials, \
                    patch.object(drive, 'AuthorizedSession'), \
                    patch.object(drive, 'check', side_effect=CheckFailed('403')) as verify:
                with self.assertRaises(CheckFailed):
                    drive.publish_data({}, self.data, publish)
                credentials.assert_called_once_with({}, scopes=['https://www.googleapis.com/auth/' + scope])
                verify.assert_called_once()
                self.assertEqual(verify.call_args.args[-1], publish and not probe)

    def test_default_is_read_only(self):
        self.session.request.side_effect = [response(), response(b'{}\n'), response(), response()]
        check(self.session, self.data)
        self.assertEqual([c.args[0] for c in self.session.request.call_args_list], ['GET', 'GET', 'GET', 'GET'])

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
                    self.session.request.side_effect = [response(), response(b'{}'), response(), response(etag=etag)]
                    with self.assertRaisesRegex(CheckFailed, 'ETag'):
                        check(self.session, self.data, publish)
                    self.assertTrue(all(c.args[0] == 'GET' for c in self.session.request.call_args_list))

    def test_precondition_failure_never_retries_unconditionally(self):
        self.session.request.side_effect = [response(), response(b'{}'), response(), response(), response(status=412)]
        with self.assertRaisesRegex(CheckFailed, '412'):
            check(self.session, self.data, True)
        self.assertEqual(self.session.request.call_count, 5)

    def test_v2_must_match_v3(self):
        for revision in (response(version='2'), response(id='other')):
            self.session.request.side_effect = [response(), response(b'{}'), response(), revision]
            with self.assertRaisesRegex(CheckFailed, 'Drive v2'):
                check(self.session, self.data, True)
            self.assertTrue(all(c.args[0] == 'GET' for c in self.session.request.call_args_list))

    def test_inventory_paginates_without_reading_content(self):
        self.session.request.side_effect = [
            response(files=[{'id': FILE_ID, 'capabilities': {'canEdit': True}}], nextPageToken='next'),
            response(files=[{'id': 'sheet', 'capabilities': {'canEdit': False}}])]
        drive.check_access(self.session)
        self.assertEqual(self.session.request.call_args.kwargs['params']['pageToken'], 'next')

    def test_broad_scope_not_requested_if_inventory_unsafe(self):
        for page in [response(files=[], incompleteSearch=True), response(files=[]),
                     response(files=[{'id': FILE_ID, 'capabilities': {'canEdit': True}},
                                     {'id': 'other', 'capabilities': {'canEdit': True}}])]:
            with patch.dict('os.environ', {'CAPACITY_DRIVE_WRITE_SCOPE': 'drive'}), \
                    patch.object(drive.Credentials, 'from_service_account_info') as credentials, \
                    patch.object(drive, 'AuthorizedSession') as session:
                session.return_value.__enter__.return_value.request.return_value = page
                with self.assertRaises(CheckFailed):
                    drive.publish_data({}, self.data, True)
                credentials.assert_called_once_with({}, scopes=['https://www.googleapis.com/auth/drive.readonly'])

    def test_explicit_scope_after_read_only_inventory(self):
        with patch.dict('os.environ', {'CAPACITY_DRIVE_WRITE_SCOPE': 'drive'}), \
                patch.object(drive.Credentials, 'from_service_account_info') as credentials, \
                patch.object(drive, 'AuthorizedSession') as session, patch.object(drive, 'check') as verify:
            session.return_value.__enter__.return_value.request.return_value = response(
                files=[{'id': FILE_ID, 'capabilities': {'canEdit': True}}])
            drive.publish_data({}, self.data, True)
            self.assertEqual([c.kwargs['scopes'][0].split('/')[-1] for c in credentials.call_args_list],
                             ['drive.readonly', 'drive'])
            self.assertTrue(verify.call_args.args[-1])

    def test_write_and_verify(self):
        self.session.request.side_effect = [response(), response(b'{}'), response(), response(), response(), response(self.payload)]
        check(self.session, self.data, True)
        write = self.session.request.call_args_list[4]
        self.assertEqual(write.args, ('PUT', UPLOAD))
        self.assertEqual(write.kwargs['data'], self.payload)
        self.assertEqual(write.kwargs['headers']['If-Match'], '"v1"')

    def test_newer_snapshot_is_preserved(self):
        self.session.request.side_effect = [response(), response(self.payload)]
        self.data['metadata']['generated_at'] = '2027-01-14T23:00:00+01:00'
        with self.assertRaisesRegex(CheckFailed, 'recente'):
            check(self.session, self.data, True)
        self.assertEqual(self.session.request.call_count, 2)

    def test_mismatch_fails(self):
        self.session.request.side_effect = [response(), response(self.payload), response(), response(), response(), response(b'{}')]
        with self.assertRaisesRegex(CheckFailed, 'diverso'):
            check(self.session, self.data, True)
