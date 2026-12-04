"""Retrieve directly linked Confluence pages from a Jira description."""

import hashlib
import json
import re
from http.client import HTTPException
from urllib.parse import parse_qs, urlsplit
from urllib.request import Request, urlopen
from urllib.error import URLError
from http_client import open_authenticated


def collect_pages(description, cloud_id, token):
    serialized = json.dumps(description, ensure_ascii=False)
    urls = sorted(set(re.findall(
        r'https://pagopa\.atlassian\.net/wiki/[^\s"<>\\]+', serialized)))
    pages = []
    for url in urls[:10]:
        entry = {'url': url, 'status': 'unavailable'}
        if not token:
            pages.append({**entry, 'reason': 'CONFLUENCE_API_TOKEN non configurato.'})
            continue
        try:
            resolved = url
            if '/wiki/x/' in url:
                # Resolve the share link without sending credentials to its target.
                with urlopen(url, timeout=20) as response:
                    resolved = response.url
            parsed = urlsplit(resolved)
            match = re.search(r'/pages/([0-9]+)', parsed.path)
            page_id = match.group(1) if match else parse_qs(parsed.query).get('pageId', [''])[0]
            if not page_id.isdigit():
                pages.append({**entry, 'reason': 'Identificativo pagina non ricavabile dal link.'})
                continue
            request = Request(
                f'https://api.atlassian.com/ex/confluence/{cloud_id}/wiki/api/v2/pages/{page_id}?body-format=storage',
                headers={'Authorization': f'Bearer {token}', 'Accept': 'application/json'},
            )
            with open_authenticated(request, timeout=30) as response:
                page = json.load(response)
            body = page['body']['storage']['value']
            if not isinstance(body, str) or not body.strip():
                raise ValueError('Contenuto pagina vuoto.')
            # Keep Confluence storage markup to preserve tables, links and headings.
            entry.update(status='available', page_id=page_id, title=page['title'],
                         version=page['version']['number'],
                         sha256=hashlib.sha256(body.encode()).hexdigest(),
                         content=body[:150000], truncated=len(body) > 150000,
                         format='confluence-storage')
        except (URLError, OSError, HTTPException, ValueError, KeyError, TypeError):
            entry['reason'] = 'Lettura Confluence fallita o risposta non valida.'
        pages.append(entry)
    if len(urls) > 10:
        pages.append({'status': 'unavailable', 'reason': 'Ulteriori link oltre il limite di 10 pagine.'})
    return pages
