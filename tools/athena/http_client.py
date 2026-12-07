"""HTTP opener for authenticated API calls, with redirects disabled."""

from urllib.request import HTTPRedirectHandler, build_opener


class RejectRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def open_authenticated(request, timeout=30):
    return build_opener(RejectRedirects()).open(request, timeout=timeout)
