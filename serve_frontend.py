from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit


SITE_ROOT = Path(__file__).resolve().parent
PUBLIC_TYPES = {
    "pages": {".html"},
    "src": {".css", ".js"},
    "assets": {".jpg", ".png"},
}


class FrontendHandler(SimpleHTTPRequestHandler):
    def send_head(self):
        if urlsplit(self.path).path == "/":
            self.path = "/index.html"

        path = Path(self.translate_path(self.path)).resolve()
        if path.is_relative_to(SITE_ROOT):
            relative = path.relative_to(SITE_ROOT)
            if path.is_file() and (
                relative == Path("index.html")
                or path.suffix.lower() in PUBLIC_TYPES.get(relative.parts[0], ())
            ):
                return super().send_head()

        self.send_error(404, "File not found")
        return None


if __name__ == "__main__":
    handler = partial(FrontendHandler, directory=SITE_ROOT)
    with ThreadingHTTPServer(("127.0.0.1", 5500), handler) as server:
        print("BautroBook frontend is running at http://127.0.0.1:5500/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
