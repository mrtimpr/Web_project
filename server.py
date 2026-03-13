from __future__ import annotations

from http.server import BaseHTTPRequestHandler, HTTPServer
from mimetypes import guess_type
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

HOST = "127.0.0.1"
PORT = 8000
BASE_DIR = Path(__file__).resolve().parent

PAGES = {
    "/": "index.html",
    "/index": "index.html",
    "/index.html": "index.html",
    "/catalog": "catalog.html",
    "/catalog.html": "catalog.html",
    "/category": "category.html",
    "/category.html": "category.html",
    "/contacts": "contacts.html",
    "/contacts.html": "contacts.html",
}


class AppHandler(BaseHTTPRequestHandler):
    def _send_file(self, file_path: Path, status_code: int = 200) -> None:
        content_type, _ = guess_type(str(file_path))
        if content_type is None:
            content_type = "application/octet-stream"

        with open(file_path, "rb") as file:
            content = file.read()

        self.send_response(status_code)
        self.send_header("Content-type", f"{content_type}; charset=utf-8" if content_type.startswith("text/") else content_type)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def _send_html_page(self, filename: str, status_code: int = 200) -> None:
        page_path = BASE_DIR / filename
        self._send_file(page_path, status_code=status_code)

    def _send_static_file(self, path: str) -> bool:
        relative_path = unquote(path).lstrip("/")
        file_path = (BASE_DIR / relative_path).resolve()

        if BASE_DIR not in file_path.parents and file_path != BASE_DIR:
            self._send_not_found()
            return True

        if file_path.is_file():
            self._send_file(file_path)
            return True

        return False

    def _send_not_found(self) -> None:
        html = """
        <!doctype html>
        <html lang="ru">
        <head>
          <meta charset="utf-8">
          <meta name="viewport" content="width=device-width, initial-scale=1">
          <title>404</title>
          <link href="/bootstrap/css/bootstrap.min.css" rel="stylesheet">
        </head>
        <body class="bg-light">
          <div class="container-fluid py-3" style="max-width: 720px; margin: 0 auto;">
            <div class="alert shadow-sm" style="background:#fff3cd;border:1px solid #ffe69c;border-radius:.375rem;padding:1rem;">
              <h1 class="h3 mb-3">Страница не найдена</h1>
              <p class="mb-3">Запрошенный адрес отсутствует в приложении.</p>
              <a class="btn btn-primary" href="/">На главную</a>
            </div>
          </div>
        </body>
        </html>
        """
        encoded = html.encode("utf-8")

        self.send_response(404)
        self.send_header("Content-type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def do_GET(self) -> None:  # noqa: N802
        path = urlparse(self.path).path

        if path.startswith("/bootstrap/"):
            if self._send_static_file(path):
                return
            self._send_not_found()
            return

        filename = PAGES.get(path)
        if filename is None:
            self._send_not_found()
            return

        self._send_html_page(filename)

    def do_POST(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        content_length = int(self.headers.get("Content-Length", 0))
        raw_body = self.rfile.read(content_length).decode("utf-8")
        data = {
            key: values[0] if len(values) == 1 else values
            for key, values in parse_qs(raw_body).items()
        }

        print(f"Получены данные формы для пути: {path or '/'}")
        if data:
            for key, value in data.items():
                print(f"{key}: {value}")
        else:
            print("Данные не переданы")

        if path in ("/contacts", "/contacts.html", "/"):
            self._send_html_page("contacts.html")
        else:
            self._send_not_found()


if __name__ == "__main__":
    server = HTTPServer((HOST, PORT), AppHandler)
    print(f"Сервер запущен: http://{HOST}:{PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nСервер остановлен")
    finally:
        server.server_close()