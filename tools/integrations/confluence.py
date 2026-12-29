"""Confluence REST v2 access and versioned page publication."""

from http.client import HTTPException
import json
import os
import re
from urllib import error, parse, request
from uuid import UUID


class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def identifier(value):
    value = str(value)
    if not re.fullmatch(r'[0-9]+', value):
        raise ValueError('ID Confluence non valido.')
    return value


class ConfluenceClient:
    def __init__(self):
        token = os.getenv('CONFLUENCE_API_TOKEN', '')
        try:
            cloud = str(UUID(os.getenv('JIRA_CLOUD_ID', '')))
        except ValueError:
            raise ValueError('Configurare JIRA_CLOUD_ID con il Cloud ID valido.') from None
        if not token:
            raise ValueError('Configurare CONFLUENCE_API_TOKEN.')
        self.base = f'https://api.atlassian.com/ex/confluence/{cloud}/wiki/api/v2'
        self.headers = {'Authorization': f'Bearer {token}', 'Accept': 'application/json',
                        'Content-Type': 'application/json'}
        self.opener = request.build_opener(NoRedirect())

    def call(self, method, path, payload=None):
        if not path.startswith('/') or path.startswith('//'):
            raise ValueError('Percorso API non valido.')
        req = request.Request(self.base + path, method=method, headers=self.headers,
                              data=None if payload is None else json.dumps(payload).encode('utf-8'))
        try:
            with self.opener.open(req, timeout=30) as response:
                result = json.load(response)
            if not isinstance(result, dict):
                raise ValueError('Risposta non valida')
            return result
        except error.HTTPError as exc:
            raise ValueError(f'Confluence HTTP {exc.code}: verificare accesso, scope e contenuti; nessun retry automatico.') from None
        except (OSError, ValueError, HTTPException):
            raise ValueError('Connessione o risposta Confluence non valida. Esito della scrittura eventualmente incerto: verificare prima di riprovare.') from None

    def pages(self, space, title):
        # Never follow a server-supplied URL with credentials: extract only its cursor.
        query = {'space-id': space, 'status': ['current', 'archived'], 'title': title, 'limit': 100}
        seen = set()
        while True:
            batch = self.call('GET', '/pages?' + parse.urlencode(query, doseq=True))
            results = batch.get('results')
            if not isinstance(results, list) or not all(isinstance(p, dict) for p in results):
                raise ValueError('Elenco pagine Confluence non valido.')
            yield from results
            links = batch.get('_links', {})
            if not isinstance(links, dict):
                raise ValueError('Paginazione Confluence non valida.')
            next_url = links.get('next')
            if next_url is None:
                break
            if not isinstance(next_url, str):
                raise ValueError('Paginazione Confluence non valida.')
            try:
                cursors = parse.parse_qs(parse.urlsplit(next_url).query).get('cursor', [])
            except ValueError:
                raise ValueError('Paginazione Confluence non valida.') from None
            if len(cursors) != 1 or cursors[0] in seen:
                raise ValueError('Paginazione Confluence non valida.')
            query['cursor'] = cursors[0]
            seen.add(cursors[0])

    def parent_space(self, parent_type, parent_id):
        if parent_type not in ('folder', 'page'):
            raise ValueError('Tipo di contenitore Confluence non valido.')
        parent_id = identifier(parent_id)
        parent = self.call('GET', f'/{parent_type}s/{parent_id}')
        if str(parent.get('id')) != parent_id:
            raise ValueError('Contenitore Confluence inatteso.')
        return identifier(parent.get('spaceId'))

    def publication_page(self, space, parent_id, title):
        """Only a genuinely absent page permits creation. Never replace a moved or archived page."""
        matches = []
        for page in self.pages(space, title):
            if not isinstance(page.get('title'), str) or not page['title'].strip():
                raise ValueError('Titolo pagina Confluence mancante.')
            if page['title'] == title:
                matches.append(page)
        if len(matches) > 1:
            raise ValueError('Più pagine Confluence con lo stesso titolo: risolvere i duplicati prima di pubblicare.')
        if not matches:
            return None
        page_id = identifier(matches[0].get('id'))
        page = self.call('GET', f'/pages/{page_id}?body-format=storage')
        if str(page.get('id')) != page_id or str(page.get('spaceId')) != space or page.get('title') != title:
            raise ValueError('Identità della pagina modificata durante la pubblicazione.')
        if page.get('status') != 'current':
            raise ValueError('Pagina Confluence non attiva: ripristinarla prima di pubblicare.')
        if str(page.get('parentId')) != parent_id:
            raise ValueError('Pagina Confluence spostata: verificare il contenitore prima di aggiornare.')
        return page

    def save_page(self, *, space, parent_id, title, existing, content, message):
        """Write once using the same version that supplied the content for reconciliation."""
        payload = {'status': 'current', 'title': title,
                   'body': {'representation': 'storage', 'value': content}}
        if existing is None:
            payload.update(spaceId=space, parentId=parent_id)
            return identifier(self.call('POST', '/pages', payload).get('id'))
        page_id = identifier(existing.get('id'))
        payload.update(id=page_id, version={'number': page_version(existing) + 1, 'message': message})
        result = self.call('PUT', f'/pages/{page_id}', payload)
        if str(result.get('id')) != page_id:
            raise ValueError('Conferma aggiornamento non valida: verificare la pagina.')
        return page_id


def page_version(page):
    version = page.get('version')
    number = version.get('number') if isinstance(version, dict) else None
    if type(number) is not int or number < 1:
        raise ValueError('Versione Confluence non valida.')
    return number
