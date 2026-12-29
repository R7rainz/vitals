"""A small local web server for the web tool tests. It prints two ports: the one tests may reach and
a "private" one that must never be reached. It stops when its input closes."""

import gzip
import http.server
import sys
import threading

LIST = b"""<html><head><title>Shop</title></head><body>
<nav><a href="/about">About</a></nav>
<h1>Items</h1>
<ul class="results">
  <li class="item" data-id="7"><a href="/item/7">Blue kettle</a> <span class="price">12</span></li>
  <li class="item sold" data-id="8"><a href="item/8">Red pot</a> <span class="price">30</span></li>
</ul>
</body></html>"""

# What JavaScript adds is only there for a real browser.
SCRIPTED = b"""<html><head><title>Scripted</title></head><body>
<div id="out"></div>
<script>document.getElementById('out').textContent = 'written by script'</script>
</body></html>"""

private_hits = []


class Handler(http.server.BaseHTTPRequestHandler):
    def send(self, code, body, kind="text/html; charset=utf-8", headers=()):
        self.send_response(code)
        self.send_header("Content-Type", kind)
        for name, value in headers:
            self.send_header(name, value)
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def redirect(self, to):
        self.send(302, b"", headers=[("Location", to)])

    def do_GET(self):
        path = self.path.split("?")[0]
        private = "http://127.0.0.1:%d/secret" % PRIVATE_PORT
        if path == "/lib.js":
            js = b"document.getElementById('out').textContent = 'loaded from another host'"
            return self.send(200, js, "text/javascript")
        if self.server.server_port == PRIVATE_PORT:
            private_hits.append(path)
            return self.send(200, b"<p>PRIVATE DATA</p>")
        if path == "/list":
            self.send(200, LIST)
        elif path == "/hop":
            self.redirect("/hop2")
        elif path == "/hop2":
            self.redirect("list")
        elif path == "/loop":
            self.redirect("/loop")
        elif path == "/to-metadata":
            self.redirect("http://169.254.169.254/latest/meta-data/")
        elif path == "/to-private":
            self.redirect(private)
        elif path == "/to-file":
            self.redirect("file:///etc/hosts")
        elif path == "/big":
            self.send(200, b"a" * 6_000_000, "text/plain")
        elif path == "/bomb":
            self.send(200, gzip.compress(b"a" * 30_000_000), "text/plain", [("Content-Encoding", "gzip")])
        elif path == "/gzip":
            self.send(200, gzip.compress(b"<p>was packed</p>"), headers=[("Content-Encoding", "gzip")])
        elif path == "/latin1":
            self.send(200, "<p>caf\xe9 \x93q\x94</p>".encode("latin-1"), "text/html; charset=ISO-8859-1")
        elif path == "/sjis":
            self.send(200, b"<p>x</p>", "text/html; charset=shift_jis")
        elif path == "/image":
            self.send(200, b"\x89PNG\r\n", "image/png")
        elif path == "/json":
            self.send(200, b'{"a": "<b>"}', "application/json")
        elif path == "/scripted":
            self.send(200, SCRIPTED)
        elif path == "/cross":
            page = '<div id="out"></div><script src="http://127.0.0.1:%d/lib.js"></script>' % PRIVATE_PORT
            self.send(200, page.encode())
        elif path == "/sneaky":
            # A page that tries to make the browser read from the private server.
            page = """<p>public words</p><img src="%s"><iframe src="%s"></iframe>
<script>fetch('%s').catch(()=>{}); location.replace('%s')</script>""" % ((private,) * 4)
            self.send(200, page.encode())
        elif path == "/moves":
            # Moving on by script a moment later is what stalls Chrome's fast timers.
            self.send(200, b"<p>before the move</p><script>setTimeout(()=>{location.href='/list'},50)</script>")
        elif path == "/linger":
            # A server that ignores `Connection: close` and keeps the line open.
            self.send(200, b"<p>lingering</p>")
            self.close_connection = False
        elif path == "/hits":
            self.send(200, ("hits=%d" % len(private_hits)).encode(), "text/plain")
        else:
            self.send(404, b"<title>Gone</title><p>nothing here</p>")

    def log_message(self, *args):
        pass


public = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
private = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
PRIVATE_PORT = private.server_port
for server in (public, private):
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
print("%d %d" % (public.server_port, PRIVATE_PORT), flush=True)
# Also give up after two minutes, in case a test died without closing us.
threading.Timer(120, lambda: __import__("os")._exit(0)).start()
sys.stdin.read()
__import__("os")._exit(0)
