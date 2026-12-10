#!/usr/bin/env python3
import os
import sys
import mimetypes
import urllib.parse
from http.server import HTTPServer, BaseHTTPRequestHandler

# Setup proper MIME types
mimetypes.add_type('application/wasm', '.wasm')
mimetypes.add_type('model/gltf-binary', '.glb')
mimetypes.add_type('model/gltf+json', '.gltf')
mimetypes.add_type('application/json', '.json')
mimetypes.add_type('font/woff2', '.woff2')
mimetypes.add_type('font/woff', '.woff')
mimetypes.add_type('image/webp', '.webp')
mimetypes.add_type('image/svg+xml', '.svg')
mimetypes.add_type('application/octet-stream', '.bin')
mimetypes.add_type('application/octet-stream', '.hdr')
mimetypes.add_type('application/octet-stream', '.exr')

DIR = os.path.dirname(os.path.realpath(__file__))
WEB_ROOT = os.path.join(DIR, 'santalarch.com') if os.path.exists(os.path.join(DIR, 'santalarch.com', 'index.html')) else DIR

class SantalarchHandler(BaseHTTPRequestHandler):
    def end_headers(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, HEAD, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', '*')
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(204)
        self.end_headers()

    def do_HEAD(self):
        self.handle_file(send_body=False)

    def do_GET(self):
        self.handle_file(send_body=True)

    def handle_file(self, send_body=True):
        parsed = urllib.parse.urlparse(self.path)
        req_path = urllib.parse.unquote(parsed.path)

        if req_path.startswith('/santalarch.com'):
            req_path = req_path[len('/santalarch.com'):] or '/'

        if req_path == '/':
            req_path = '/index.html'

        rel_path = req_path.lstrip('/')
        file_path = os.path.realpath(os.path.join(WEB_ROOT, rel_path))

        # Traversal protection
        try:
            inside_web_root = os.path.commonpath((WEB_ROOT, file_path)) == WEB_ROOT
        except ValueError:
            inside_web_root = False
        if not inside_web_root:
            self.send_error(403, 'Forbidden')
            return

        if os.path.isdir(file_path):
            file_path = os.path.join(file_path, 'index.html')

        if not os.path.exists(file_path) or not os.path.isfile(file_path):
            ext = os.path.splitext(rel_path)[1]
            if ext:
                self.send_error(404, f'File Not Found: {rel_path}')
                return
            # Fallback to SPA index.html
            file_path = os.path.join(WEB_ROOT, 'index.html')

        total_size = os.path.getsize(file_path)
        mime_type, _ = mimetypes.guess_type(file_path)
        if not mime_type:
            mime_type = 'application/octet-stream'

        # Range request support
        range_header = self.headers.get('Range')
        start = 0
        end = total_size - 1

        if range_header and range_header.startswith('bytes='):
            try:
                parts = range_header[6:].split('-')
                if parts[0]:
                    start = int(parts[0])
                if len(parts) > 1 and parts[1]:
                    end = int(parts[1])
                self.send_response(206)
                self.send_header('Content-Range', f'bytes {start}-{end}/{total_size}')
            except Exception:
                self.send_response(200)
                start = 0
                end = total_size - 1
        else:
            self.send_response(200)

        length = end - start + 1
        self.send_header('Content-Type', mime_type)
        self.send_header('Content-Length', str(length))
        self.send_header('Accept-Ranges', 'bytes')
        self.send_header('Cache-Control', 'public, max-age=86400')
        self.end_headers()

        if send_body:
            with open(file_path, 'rb') as f:
                f.seek(start)
                remaining = length
                chunk_size = 64 * 1024
                while remaining > 0:
                    read_bytes = min(remaining, chunk_size)
                    data = f.read(read_bytes)
                    if not data:
                        break
                    self.wfile.write(data)
                    remaining -= len(data)

def run(port=3000):
    for p in range(port, port + 20):
        try:
            server = HTTPServer(('0.0.0.0', p), SantalarchHandler)
            url = f'http://localhost:{p}'
            print('\n' + '=' * 50)
            print(f'   LITHIO Website Server Running (Python)!')
            print(f'   URL:      {url}')
            print(f'   WebRoot:  {WEB_ROOT}')
            print('=' * 50 + '\n')
            print('Press Ctrl+C to stop the server.\n')

            if '--open' in sys.argv and os.environ.get('NO_OPEN') != '1':
                import webbrowser
                webbrowser.open(url)

            server.serve_forever()
            break
        except OSError as e:
            if e.errno == 98:  # Address already in use
                continue
            raise

if __name__ == '__main__':
    port = 3000
    if '--port' in sys.argv:
        idx = sys.argv.index('--port')
        if idx + 1 < len(sys.argv):
            port = int(sys.argv[idx + 1])
    try:
        run(port)
    except KeyboardInterrupt:
        print('\nServer stopped.')
