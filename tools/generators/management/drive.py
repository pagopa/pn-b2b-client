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
VERSION_API = 'https://www.googleapis.com/drive/v2/files/' + FILE_ID
UPLOAD = 'https://www.googleapis.com/upload/drive/v2/files/' + FILE_ID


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
        return info

    info = metadata()
    print('OK · File identificato e permessi di modifica verificati.')
    if not 0 < int(info.get('size', -1)) <= 10_000_000 or len(payload) > 10_000_000:
        raise CheckFailed('Dimensione inattesa. Nessuna scrittura.')
    current = request('GET', API, 'Lettura iniziale', params={'alt': 'media'}).content
    verify_previous(current, data)
    latest = metadata()
    if latest['version'] != info['version']:
        raise CheckFailed('Versione cambiata. Nessuna scrittura.')
    # Drive v2 exposes the resource ETag in JSON. Match it to the checked v3 revision.
    revision = request('GET', VERSION_API, 'Versione Drive v2',
                       params={'fields': 'id,version,etag'}).json()
    if revision.get('id') != FILE_ID or revision.get('version') != info['version']:
        raise CheckFailed('Identità o versione Drive v2 diversa. Nessuna scrittura.')
    etag = revision.get('etag')
    if not isinstance(etag, str) or not re.fullmatch(r'"[^"\r\n]+"', etag):
        raise CheckFailed('ETag Drive assente o non valido. Nessuna scrittura.')
    print('OK · Versione Drive v2 coerente ed ETag disponibile.')
    if not publish:
        print('OK · Controllo in sola lettura. Scrittura non eseguita.')
        return
    headers = {'Content-Type': 'application/json', 'If-Match': etag}
    request('PUT', UPLOAD, 'Aggiornamento', params={'uploadType': 'media'}, headers=headers, data=payload)
    print('OK · Dataset aggiornato.')
    result = request('GET', API, 'Rilettura', params={'alt': 'media'}, headers={'Cache-Control': 'no-cache'})
    if result.content != payload:
        raise CheckFailed('Contenuto riletto diverso dal dataset. Verificare il file su Drive.')
    print('OK · Contenuto riletto identico al JSON generato.')


def check_access(session):
    """Count only, without collecting file names, content or recipient identities."""
    params = {'fields': 'nextPageToken,incompleteSearch,files(id,capabilities(canEdit))',
              'pageSize': 100, 'corpora': 'user', 'includeItemsFromAllDrives': 'true',
              'supportsAllDrives': 'true'}
    total = others = 0
    found = False
    tokens = set()
    while True:
        response = session.request('GET', 'https://www.googleapis.com/drive/v3/files',
                                   params=params.copy(), timeout=30, allow_redirects=False)
        if response.status_code != 200:
            raise CheckFailed(f'Verifica accessi Drive HTTP {response.status_code}.')
        page = response.json()
        if page.get('incompleteSearch') or not isinstance(page.get('files'), list):
            raise CheckFailed('Elenco Drive incompleto.')
        for item in page['files']:
            editable = item.get('capabilities', {}).get('canEdit')
            if not item.get('id') or not isinstance(editable, bool):
                raise CheckFailed('Permessi Drive non verificabili.')
            total += 1
            if item['id'] == FILE_ID:
                found = True
            elif editable:
                others += 1
        token = page.get('nextPageToken')
        if not token:
            break
        if token in tokens:
            raise CheckFailed('Paginazione Drive incompleta.')
        tokens.add(token)
        params['pageToken'] = token
    print(f'Elementi Drive elencati {total}. Altri elementi modificabili {others}.')
    if not found or others:
        raise CheckFailed('Verificare il perimetro di accesso del service account prima di usare drive.')


def publish_data(account, data, publish):
    probe = os.getenv('PROBE_DRIVE_FILE') == 'true'
    write_scope = os.getenv('CAPACITY_DRIVE_WRITE_SCOPE') or 'drive.file'
    if write_scope not in ('drive.file', 'drive'):
        raise CheckFailed('CAPACITY_DRIVE_WRITE_SCOPE non valido.')
    scope = 'drive.file' if probe else (write_scope if publish else 'drive.readonly')

    def connect(permission):
        credentials = Credentials.from_service_account_info(
            account, scopes=['https://www.googleapis.com/auth/' + permission])
        return AuthorizedSession(credentials, refresh_timeout=20, max_refresh_attempts=1)

    allowed_recipients()
    if scope == 'drive':
        with connect('drive.readonly') as reader:
            check_access(reader)
    with connect(scope) as session:
        check(session, data, publish and not probe)
        if scope == 'drive.readonly':
            check_access(session)
