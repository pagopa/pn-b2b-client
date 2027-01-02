"""Manual Drive smoke test. Never read the allocation sheet or print Drive content."""
import json
import os
from pathlib import Path
import sys

from google.auth.exceptions import GoogleAuthError
from google.auth.transport.requests import AuthorizedSession
from google.oauth2.service_account import Credentials
from jsonschema import Draft202012Validator, FormatChecker, ValidationError
from requests.exceptions import RequestException

from tools.release_recap.schedule import read_credentials

ACCOUNT = 'guardian-sheets-reader@gen-lang-client-0621235202.iam.gserviceaccount.com'
FILE_ID = '1ck5gn5FgnhVQdh5W4L3AAgrfWzaQmvCT'
API = 'https://www.googleapis.com/drive/v3/files/' + FILE_ID
UPLOAD = 'https://www.googleapis.com/upload/drive/v3/files/' + FILE_ID
CONTRACT = Path(__file__).with_name('contract')


def sample():
    data = json.loads((CONTRACT / 'capacity-data.example.json').read_text(encoding='utf-8'))
    schema = json.loads((CONTRACT / 'capacity-data.schema.json').read_text(encoding='utf-8'))
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(data)
    if data['metadata']['run_id'] != 'demo':
        raise ValueError('Expected demo fixture')
    return json.dumps(data, ensure_ascii=False, separators=(',', ':')).encode()


class CheckFailed(Exception):
    pass


def check(session, payload, publish=False):
    def request(method, url, step, **kwargs):
        response = session.request(method, url, timeout=30, allow_redirects=False, **kwargs)
        if response.status_code != 200:
            hint = {401: 'Verificare autenticazione.', 403: 'Verificare Drive API, permessi e policy.',
                    404: 'File non visibile al service account.', 412: 'File modificato durante la prova.'}
            raise CheckFailed(f'{step} HTTP {response.status_code}. {hint.get(response.status_code, "")}')
        return response

    def metadata():
        return request('GET', API, 'Metadati', params={
            'fields': 'id,name,trashed,version,size,capabilities(canEdit,canModifyContent)'
        })

    info = metadata().json()
    if (info.get('id') != FILE_ID or info.get('name') != 'capacity-data.json'
            or info.get('trashed') is not False or not info.get('version')):
        raise CheckFailed('Identità o stato del file inatteso.')
    caps = info.get('capabilities', {})
    if not (caps.get('canEdit') and caps.get('canModifyContent')):
        raise CheckFailed('Il service account non può modificare il contenuto.')
    print('OK · File identificato e permessi di modifica verificati.')
    if int(info.get('size', -1)) not in range(max(64, len(payload)) + 1):
        raise CheckFailed('Dimensione inattesa. Nessuna scrittura.')
    current = request('GET', API, 'Lettura iniziale', params={'alt': 'media'}).content
    if current.strip() != b'{}' and current != payload:
        raise CheckFailed('Il file contiene dati diversi dal segnaposto o dalla demo. Nessuna scrittura.')
    if not publish:
        print('OK · Controllo in sola lettura. Scrittura non eseguita.')
        return
    latest = metadata()
    if latest.json().get('version') != info['version']:
        raise CheckFailed('Versione cambiata. Nessuna scrittura.')
    headers = {'Content-Type': 'application/json'}
    if latest.headers.get('ETag'):
        headers['If-Match'] = latest.headers['ETag']
    request('PATCH', UPLOAD, 'Aggiornamento', params={'uploadType': 'media'}, headers=headers, data=payload)
    print('OK · JSON dimostrativo caricato.')
    result = request('GET', API, 'Rilettura', params={'alt': 'media'}, headers={'Cache-Control': 'no-cache'})
    if result.content != payload:
        raise CheckFailed('Contenuto riletto diverso dalla demo. Verificare il file su Drive.')
    print('OK · Contenuto riletto identico al JSON generato.')


def main():
    try:
        payload = sample()
        print('OK · JSON dimostrativo generato e validato.')
        account = read_credentials()
        if account.get('client_email') != ACCOUNT:
            raise CheckFailed('Il secret non corrisponde al service account previsto.')
        publish = os.getenv('PUBLISH_DEMO') == 'true'
        scope = 'drive' if publish else 'drive.readonly'
        credentials = Credentials.from_service_account_info(
            account, scopes=['https://www.googleapis.com/auth/' + scope])
        with AuthorizedSession(credentials, refresh_timeout=20, max_refresh_attempts=1) as session:
            check(session, payload, publish)
    except CheckFailed as error:
        sys.exit(str(error))
    except (ValueError, KeyError, TypeError, ValidationError, GoogleAuthError, RequestException):
        sys.exit('Verifica fallita. Controllare esempio, secret GOOGLE_SERVICE_ACCOUNT_JSON e accesso Google.')


if __name__ == '__main__':
    main()
