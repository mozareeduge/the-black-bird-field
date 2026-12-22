"""One static server and one browser for every browser test file."""
import http.server, io, os, socketserver, threading
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

from support import DIST


# ------------------------------------------------------------------ fixtures
class Handler(http.server.SimpleHTTPRequestHandler):
    """Static server that answers unknown paths with 404.html and a real 404 status, like GitHub Pages."""

    def __init__(self, *a, **k):
        super().__init__(*a, directory=str(DIST), **k)

    def log_message(self, *a):
        pass

    def send_head(self):
        path = self.translate_path(self.path)
        if os.path.isfile(path) or (os.path.isdir(path) and os.path.isfile(os.path.join(path, 'index.html'))):
            return super().send_head()
        nf = DIST / '404.html'
        body = nf.read_bytes() if nf.is_file() else b'Not found'
        self.send_response(404)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        return io.BytesIO(body)


class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True


@pytest.fixture(scope='session')
def server():
    with Server(('127.0.0.1', 0), Handler) as httpd:
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        yield f'http://127.0.0.1:{httpd.server_address[1]}'
        httpd.shutdown()


@pytest.fixture(scope='session')
def browser():
    with sync_playwright() as pw:
        system = Path('/usr/bin/chromium')
        b = pw.chromium.launch(headless=True, executable_path=str(system), args=['--no-sandbox']) if system.exists() else pw.chromium.launch(headless=True)
        yield b
        b.close()
