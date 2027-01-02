"""Publish a validated snapshot to the dedicated Drive file only."""
from datetime import datetime
import json
import os
import re

from google.auth.transport.requests import AuthorizedSession
from google.oauth2.service_account import Credentials

from .capacity import validate

ACCOUNT = 'guardian-sheets-reader@gen-lang-client-0621235202.iam.gserviceaccount.com'
FILE_ID = '1ck5gn5FgnhVQdh5W4L3AAgrfWzaQmvCT'
API = 'https://www.googleapis.com/drive/v3/files/' + FILE_ID
UPLOAD = 'https://www.googleapis.com/upload/drive/v3/files/' + FILE_ID


def verify_previous(current, data):
    if current.strip() == b'{}':
        return
    previous = json.loads(current)
    validate(previous)
    meta = previous['metadata']
    if (meta['run_id'] != 'demo' and
            datetime.fromisoformat(meta['generated_at']) > datetime.fromisoformat(data['metadata']['generated_at'])):
        raise CheckFailed('Il dataset su Drive è più recente. Nessuna scrittura.')


class CheckFailed(Exception):
    pass


def allowed_recipients():
    """Pin the owner and explicitly approved readers. Never infer trust from Drive."""
    lines = [line.strip().lower() for line in os.getenv('CAPACITY_DRIVE_ALLOWLIST', '').splitlines()
             if line.strip()]
    allowed = {('user', ACCOUNT): 'writer'}
    for i, line in enumerate(lines):
        kind = 'group' if line.startswith('group:') else 'user'
        address = line.removeprefix('group:')
        if (not re.fullmatch(r'[a-z0-9._+%-]+@[a-z0-9.-]+\.[a-z]{2,}', address)
                or (i == 0 and kind != 'user') or address == ACCOUNT or (kind, address) in allowed):
            raise CheckFailed('CAPACITY_DRIVE_ALLOWLIST non valida. Nessuna scrittura.')
        allowed[kind, address] = 'owner' if i == 0 else 'reader'
    if not lines:
        raise CheckFailed('Configurare CAPACITY_DRIVE_ALLOWLIST. Nessuna scrittura.')
    return allowed


def verify_recipients(permissions, allowed):
    seen = set()
    for entry in permissions:
        if not isinstance(entry, dict) or entry.get('type') not in ('user', 'group'):
            raise CheckFailed('Condivisione pubblica, di dominio o sconosciuta. Nessuna scrittura.')
        email = entry.get('emailAddress')
        key = (entry['type'], email.lower() if isinstance(email, str) else '')
        if (entry.get('deleted') or entry.get('pendingOwner') or key not in allowed
                or entry.get('role') != allowed[key]):
            raise CheckFailed('Destinatario o ruolo Drive non autorizzato. Nessuna scrittura.')
        seen.add(key)
    if any(key not in seen for key, role in allowed.items() if role in ('owner', 'writer')):
        raise CheckFailed('Proprietario o service account non verificabile. Nessuna scrittura.')


def check(session, data, publish=False):
    allowed = allowed_recipients()
    validate(data)
    payload = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(',', ':')).encode()

    def request(method, url, step, **kwargs):
        response = session.request(method, url, timeout=30, allow_redirects=False, **kwargs)
        if response.status_code != 200:
            hint = {401: 'Verificare autenticazione.', 403: 'Verificare Drive API, permessi e policy.',
                    404: 'File non visibile al service account.', 412: 'File modificato durante la prova.'}
            raise CheckFailed(f'{step} HTTP {response.status_code}. {hint.get(response.status_code, "")}')
        return response

    def metadata():
        result = request('GET', API, 'Metadati', params={
            'fields': ('id,name,trashed,version,size,permissions(type,emailAddress,role,deleted,pendingOwner),'
                       'capabilities(canEdit,canModifyContent,canShare)')
        })
        info = result.json()
        if (info.get('id') != FILE_ID or info.get('name') != 'capacity-data.json'
                or info.get('trashed') is not False or not info.get('version')):
            raise CheckFailed('Identità o stato del file inatteso.')
        caps = info.get('capabilities') or {}
        if not (caps.get('canEdit') and caps.get('canModifyContent')):
            raise CheckFailed('Il service account non può modificare il contenuto.')
        # My Drive exposes the complete permissions field only to callers who can share.
        permissions = info.get('permissions')
        if caps.get('canShare') is not True or not isinstance(permissions, list) or not permissions:
            raise CheckFailed('Elenco permessi Drive non verificabile. Nessuna scrittura.')
        verify_recipients(permissions, allowed)
        return info, result.headers.get('ETag')

    info, _ = metadata()
    print('OK · File identificato e permessi di modifica verificati.')
    if not 0 < int(info.get('size', -1)) <= 10_000_000 or len(payload) > 10_000_000:
        raise CheckFailed('Dimensione inattesa. Nessuna scrittura.')
    current = request('GET', API, 'Lettura iniziale', params={'alt': 'media'}).content
    verify_previous(current, data)
    latest, etag = metadata()
    if latest['version'] != info['version']:
        raise CheckFailed('Versione cambiata. Nessuna scrittura.')
    if not etag or not re.fullmatch(r'"[^"\r\n]+"', etag):
        raise CheckFailed('ETag Drive assente o non valido. Nessuna scrittura.')
    if not publish:
        print('OK · Controllo in sola lettura. Scrittura non eseguita.')
        return
    headers = {'Content-Type': 'application/json', 'If-Match': etag}
    request('PATCH', UPLOAD, 'Aggiornamento', params={'uploadType': 'media'}, headers=headers, data=payload)
    print('OK · Dataset aggiornato.')
    result = request('GET', API, 'Rilettura', params={'alt': 'media'}, headers={'Cache-Control': 'no-cache'})
    if result.content != payload:
        raise CheckFailed('Contenuto riletto diverso dal dataset. Verificare il file su Drive.')
    print('OK · Contenuto riletto identico al JSON generato.')


def publish_data(account, data, publish):
    probe = os.getenv('PROBE_DRIVE_FILE') == 'true'
    scope = 'drive.file' if publish or probe else 'drive.readonly'
    credentials = Credentials.from_service_account_info(
        account, scopes=['https://www.googleapis.com/auth/' + scope])
    with AuthorizedSession(credentials, refresh_timeout=20, max_refresh_attempts=1) as session:
        check(session, data, publish and not probe)
