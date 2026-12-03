"""Headless Chrome session for seekable films. CPU only: WebGL runs in SwiftShader, never on the GPU.

    with Session("film.html", 1280, 720) as s:
        s.seek(3.5); open("f.png", "wb").write(s.png())

The page must define window.__seek(t) (t in seconds; may return a promise) and window.__DURATION.
The folder is served over http (ES modules do not load from file://), rooted at the nearest
ancestor that holds lib/, so pages can import from lib/ wherever they live in the studio.
"""
import base64, functools, http.server, json, os, shutil, socket, subprocess, tempfile, threading, time, urllib.request
import websocket

CHROME_FLAGS = ["--headless=new", "--no-first-run", "--no-default-browser-check", "--disable-background-networking",
                "--disable-component-update", "--disable-sync", "--disable-extensions", "--hide-scrollbars",
                "--mute-audio", "--disable-gpu", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]


class FilmError(RuntimeError):
    pass


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def _free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0)); return s.getsockname()[1]


def root_for(path):
    d = os.path.dirname(os.path.abspath(path))
    for cand in (d, os.path.dirname(d), os.path.dirname(os.path.dirname(d))):
        if os.path.isdir(os.path.join(cand, "lib")):
            return cand
    return d


class Session:
    def __init__(self, html_path, width=1280, height=720, load_timeout=30, query=""):
        if not os.path.isfile(html_path):
            raise FilmError(f"no such file: {html_path}")
        self.path, self.w, self.h, self.load_timeout = os.path.abspath(html_path), int(width), int(height), load_timeout
        self.errors, self._id, self._events, self.query = [], 0, [], query

    # --- lifecycle
    def __enter__(self):
        root = root_for(self.path)
        self.httpd = http.server.ThreadingHTTPServer(("127.0.0.1", _free_port()),
                                                     functools.partial(_Quiet, directory=root))
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{self.httpd.server_address[1]}/{os.path.relpath(self.path, root)}"
        if self.query: url += "?" + self.query
        self.prof = tempfile.mkdtemp(prefix="studio-chrome-")
        self.proc = subprocess.Popen(["google-chrome", *CHROME_FLAGS, "--remote-debugging-port=0",
                                      f"--user-data-dir={self.prof}", f"--window-size={self.w},{self.h}", "about:blank"],
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            self._connect()
            self._call("Runtime.enable"); self._call("Page.enable"); self._call("Log.enable")
            self._call("Emulation.setDeviceMetricsOverride", width=self.w, height=self.h, deviceScaleFactor=1, mobile=False)
            self._call("Page.navigate", url=url)
            self._wait_ready()
        except Exception:
            self.__exit__(None, None, None); raise
        return self

    def __exit__(self, *exc):
        try: self.ws.close()
        except Exception: pass
        try: self.proc.kill(); self.proc.wait(5)
        except Exception: pass
        try: self.httpd.shutdown()
        except Exception: pass
        shutil.rmtree(getattr(self, "prof", ""), ignore_errors=True)

    def _connect(self):
        port_file, deadline = os.path.join(self.prof, "DevToolsActivePort"), time.time() + 20
        while time.time() < deadline:
            if os.path.exists(port_file) and open(port_file).read().strip():
                port = open(port_file).read().split()[0]
                try:
                    targets = json.load(urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list", timeout=2))
                    page = next(t for t in targets if t.get("type") == "page")
                    self.ws = websocket.create_connection(page["webSocketDebuggerUrl"], timeout=120, suppress_origin=True)
                    return
                except (StopIteration, OSError):
                    pass
            time.sleep(0.1)
        raise FilmError("Chrome did not start")

    # --- DevTools plumbing
    def _call(self, method, **params):
        self._id += 1; my = self._id
        self.ws.send(json.dumps({"id": my, "method": method, "params": params}))
        while True:
            msg = json.loads(self.ws.recv())
            if msg.get("id") == my:
                if "error" in msg:
                    raise FilmError(f"{method}: {msg['error'].get('message')}")
                return msg.get("result", {})
            self._event(msg)

    def _event(self, msg):
        m, p = msg.get("method"), msg.get("params", {})
        if m == "Runtime.exceptionThrown":
            d = p.get("exceptionDetails", {})
            self.errors.append((d.get("exception") or {}).get("description") or d.get("text", "exception"))
        elif m == "Log.entryAdded" and p.get("entry", {}).get("level") == "error" \
                and not p["entry"].get("url", "").endswith("/favicon.ico"):
            e = p["entry"]; self.errors.append(f"{e.get('text', '')} {e.get('url', '')}".strip())
        elif m == "Runtime.consoleAPICalled" and p.get("type") == "error":
            self.errors.append("console.error: " + " ".join(str(a.get("value", a.get("description", ""))) for a in p.get("args", [])))

    def _eval(self, expr):
        r = self._call("Runtime.evaluate", expression=expr, awaitPromise=True, returnByValue=True)
        if "exceptionDetails" in r:
            d = r["exceptionDetails"]
            raise FilmError((d.get("exception") or {}).get("description") or d.get("text", "exception"))
        return r.get("result", {}).get("value")

    def _wait_ready(self):
        deadline = time.time() + self.load_timeout
        while time.time() < deadline:
            if self._eval("typeof window.__seek === 'function'"):
                return
            if self.errors:
                raise FilmError("page error while loading: " + self.errors[0])
            time.sleep(0.2)
        raise FilmError("window.__seek missing (page did not define it within %ds)" % self.load_timeout)

    # --- public
    def duration(self):
        d = self._eval("window.__DURATION")
        if not isinstance(d, (int, float)) or d <= 0:
            raise FilmError("window.__DURATION missing or not a positive number of seconds")
        return float(d)

    def seek(self, t):
        n = len(self.errors)
        self._eval(f"(async () => {{ await window.__seek({float(t)!r});"
                   " await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))); return 1; })()")
        if len(self.errors) > n:
            raise FilmError(self.errors[n])

    def evaluate(self, expr):
        """Evaluate a JavaScript expression in the page and return its value (promises are awaited)."""
        return self._eval(expr)

    def png(self):
        return base64.b64decode(self._call("Page.captureScreenshot", format="png")["data"])
