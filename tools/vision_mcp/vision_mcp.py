"""Vision tools for a text-only model: an MCP stdio server that sends images to a small vision model on the NPU
(FastFlowLM, OpenAI-compatible, default qwen3.5:0.8b on :52625) and returns its text description.

Tools:
  look_at_image(path, question)          describe an image file (png/jpg/webp/gif)
  render_and_look(path, question, ...)    serve an .html/.svg file over a local http server, screenshot it in headless
                                          Chrome (DevTools protocol, real-time wait, GPU WebGL), save <file>.render.png,
                                          and return page errors + pixel statistics + the description
  screenshot_and_look(question)          screenshot the desktop and describe it
  look_at_video(path, question, frames)  describe evenly sampled frames of a video

Env: VISION_URL (default http://127.0.0.1:52625/v1), VISION_MODEL (default qwen3.5:0.8b), VISION_MAX_SIDE (1024).
"""
from __future__ import annotations

import base64
import functools
import http.server
import io
import json
import os
import shutil
import subprocess
import tempfile
import threading
import time
import urllib.parse
import urllib.request

import websocket

from mcp.server.fastmcp import FastMCP
from PIL import Image

URL = os.environ.get("VISION_URL", "http://127.0.0.1:52625/v1")
MODEL = os.environ.get("VISION_MODEL", "qwen3.5:0.8b")
MAX_SIDE = int(os.environ.get("VISION_MAX_SIDE", "1024"))
SYSTEM = ("You are the eyes of another AI that cannot see. Describe exactly what is visible: layout, objects, colors, "
          "text (quote it), numbers and anything that looks broken or wrong. Name colors explicitly (e.g. 'orange-red', "
          "'dark navy'). If the image is mostly one flat color or black, say that first. Do not guess beyond the image. "
          "Be concise.")

mcp = FastMCP("vision", instructions="You cannot see images yourself. Use these tools to have a small vision model "
              "describe an image or a rendered HTML/SVG file. Its descriptions can contain small errors.")


def _missing(path: str) -> str:
    msg = f"error: no such file {path}"
    if path.startswith("/tmp/"):
        msg += (" (this tool runs outside your shell sandbox, whose /tmp is private to each command; save the file inside "
                "the workspace and pass that path)")
    return msg


def _pixel_stats(png: bytes) -> str:
    im = Image.open(io.BytesIO(png)).convert("RGB")
    px = list(im.resize((128, max(1, round(128 * im.height / im.width)))).getdata())
    n = len(px)
    lum = [0.299 * r + 0.587 * g + 0.114 * b for r, g, b in px]
    buckets = len({(r // 32, g // 32, b // 32) for r, g, b in px})
    mean = [sum(c[i] for c in px) // n for i in range(3)]
    s = (f"pixels: {sum(v < 20 for v in lum) / n:.0%} near-black, {sum(v > 235 for v in lum) / n:.0%} near-white, "
         f"{buckets} color buckets, mean #{mean[0]:02x}{mean[1]:02x}{mean[2]:02x}")
    if buckets <= 3:
        s += " -> one flat color: if you expected a scene, nothing drew; check the page errors"
    return s


def _describe(png_or_path: str | bytes, question: str, max_tokens: int = 700) -> str:
    im = Image.open(io.BytesIO(png_or_path) if isinstance(png_or_path, bytes) else png_or_path).convert("RGB")
    im.thumbnail((MAX_SIDE, MAX_SIDE))
    buf = io.BytesIO()
    im.save(buf, "PNG")
    body = {"model": MODEL, "max_tokens": max_tokens, "temperature": 0.2, "messages": [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": [
            {"type": "image_url", "image_url": {"url": "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()}},
            {"type": "text", "text": question or "Describe this image in detail."}]}]}
    req = urllib.request.Request(URL + "/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)["choices"][0]["message"]["content"].strip()


@mcp.tool()
def look_at_image(path: str, question: str = "Describe this image in detail.") -> str:
    """Have the vision model look at an image file and answer a question about it (or describe it)."""
    path = os.path.abspath(os.path.expanduser(path))
    if not os.path.isfile(path):
        return _missing(path)
    return _describe(path, question)


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def _chrome_render(path: str, width: int, height: int, wait_ms: int, budget_s: float = 38.0) -> tuple[bytes, list[str]]:
    """Serve path's directory on 127.0.0.1, open it in headless Chrome over the DevTools protocol, wait wait_ms of real
    time after the load event, and screenshot. Returns (png, page errors and warnings)."""
    directory, name = os.path.split(path)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_QuietHandler, directory=directory))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_address[1]}/{urllib.parse.quote(name)}"
    prof = tempfile.mkdtemp(prefix="vision-chrome-")
    # Standard automation flags (as Puppeteer's defaults): no background networking, which otherwise stalls a fresh
    # profile's first navigation. WebGL renders in software (SwiftShader) only: GPU work on a machine that is also
    # serving the model can corrupt the model server, so the GPU is never used here.
    proc = subprocess.Popen(["google-chrome", "--headless=new", "--no-first-run", "--no-default-browser-check",
                             "--disable-background-networking", "--disable-component-update", "--disable-sync",
                             "--disable-extensions", "--disable-default-apps", "--password-store=basic",
                             "--use-mock-keychain", "--hide-scrollbars", "--disable-gpu", "--use-angle=swiftshader",
                             "--enable-unsafe-swiftshader",
                             "--remote-debugging-port=0", f"--user-data-dir={prof}", f"--window-size={width},{height}",
                             "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    logs: list[str] = []
    deadline = time.time() + budget_s
    try:
        port_file = os.path.join(prof, "DevToolsActivePort")
        while not (os.path.exists(port_file) and open(port_file).read().strip()):
            if time.time() > deadline - 30:
                raise RuntimeError("Chrome did not start")
            time.sleep(0.1)
        port = int(open(port_file).read().split()[0])
        page = next(t for t in json.load(urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list", timeout=5))
                    if t.get("type") == "page")
        ws = websocket.create_connection(page["webSocketDebuggerUrl"], timeout=10, suppress_origin=True)
        ids = [0]

        def send(method, **params):
            ids[0] += 1
            ws.send(json.dumps({"id": ids[0], "method": method, "params": params}))
            return ids[0]

        def pump(until, end):  # read events (collecting errors) until message id / event name `until`, or time `end`
            while time.time() < end:
                ws.settimeout(max(0.05, end - time.time()))
                try:
                    m = json.loads(ws.recv())
                except websocket.WebSocketTimeoutException:
                    return None
                ev, p = m.get("method"), m.get("params", {})
                if ev == "Runtime.exceptionThrown":
                    d = p["exceptionDetails"]
                    logs.append("uncaught: " + (d.get("exception", {}).get("description") or d.get("text", "")).split("\n")[0][:300])
                elif ev == "Runtime.consoleAPICalled" and p["type"] in ("error", "warning", "assert"):
                    logs.append(f"console.{p['type']}: " + " ".join(str(a.get("value", a.get("description", ""))) for a in p["args"])[:300])
                elif (ev == "Log.entryAdded" and p["entry"]["level"] in ("error", "warning")
                      and not p["entry"].get("url", "").endswith("/favicon.ico")):
                    e = p["entry"]
                    logs.append(f"{e['source']} {e['level']}: {e['text'][:300]}" + (f" [{e['url']}]" if e.get("url") else ""))
                if until is not None and (m.get("id") == until or ev == until):
                    return m
            return None

        for method in ("Runtime.enable", "Log.enable", "Page.enable"):
            pump(send(method), deadline)
        pump(send("Emulation.setDeviceMetricsOverride", width=width, height=height, deviceScaleFactor=1, mobile=False), deadline)
        send("Page.navigate", url=url)
        if pump("Page.loadEventFired", min(deadline - 12, time.time() + 15)) is None:
            logs.append("note: the page's load event did not fire within 15 s (slow or blocked resources)")
        pump(None, min(deadline - 12, time.time() + wait_ms / 1000))  # real-time wait for scripts / WebGL to draw
        shot = pump(send("Page.captureScreenshot", format="png"), deadline)
        ws.close()
        if not shot or "result" not in shot:
            raise RuntimeError("screenshot timed out: the page did not finish a frame within the time budget")
        return base64.b64decode(shot["result"]["data"]), list(dict.fromkeys(logs))[:15]
    finally:
        proc.kill()
        proc.wait(timeout=10)
        srv.shutdown()
        shutil.rmtree(prof, ignore_errors=True)


@mcp.tool()
def render_and_look(path: str, question: str = "Describe what this page looks like in detail, including anything that looks broken.",
                    width: int = 1024, height: int = 768, wait_ms: int = 3000) -> str:
    """Render a local .html or .svg file and have the vision model describe it. The file's folder is served over
    http://127.0.0.1 (so ES modules, import maps with relative paths and fetch() of local files work, as on a real
    site; opened by double-click as file://, Chrome blocks local module imports), opened in headless Chrome
    (hardware WebGL when a GPU is available), given wait_ms (max 15000) of real time after load, then screenshotted
    to <file>.render.png.
    Returns the page's console errors and uncaught exceptions, pixel statistics (flags a blank render), and the
    description."""
    path = os.path.abspath(os.path.expanduser(path))
    if not os.path.isfile(path):
        return _missing(path)
    try:
        png, logs = _chrome_render(path, int(width), int(height), max(0, min(int(wait_ms), 15000)))
    except Exception as exc:
        return f"error: render failed: {exc}"
    out = path + ".render.png"
    with open(out, "wb") as f:
        f.write(png)
    head = [f"[screenshot saved: {out}]",
            "[page errors: " + ("none]" if not logs else f"{len(logs)}]\n  " + "\n  ".join(logs)),
            "[" + _pixel_stats(png) + "]"]
    return "\n".join(head) + "\n" + _describe(png, question, max_tokens=450)


@mcp.tool()
def screenshot_and_look(question: str = "Describe what is on the screen in detail.", save_to: str = "") -> str:
    """Take a screenshot of the user's desktop (the whole screen), save it (save_to, or a temp file), and have the vision
    model describe it or answer the question."""
    out = os.path.abspath(os.path.expanduser(save_to)) if save_to else tempfile.mktemp(prefix="screen-", suffix=".png")
    p = subprocess.run(["gnome-screenshot", "-f", out], capture_output=True, text=True, timeout=60)
    if not os.path.isfile(out):
        p = subprocess.run(["import", "-window", "root", out], capture_output=True, text=True, timeout=60)
    if not os.path.isfile(out):
        return f"error: screenshot failed: {p.stderr[-500:]}"
    return f"[screenshot saved: {out}]\n" + _describe(out, question)


@mcp.tool()
def look_at_video(path: str, question: str = "Describe what happens in this frame.", frames: int = 6) -> str:
    """Sample `frames` evenly spaced frames from a local video file (ffmpeg), have the vision model describe each one,
    and return the descriptions with their timestamps. The saved frames are listed so they can be inspected again."""
    path = os.path.abspath(os.path.expanduser(path))
    if not os.path.isfile(path):
        return _missing(path)
    frames = max(1, min(int(frames), 24))
    probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                           capture_output=True, text=True, timeout=60)
    try:
        duration = float(probe.stdout.strip())
    except ValueError:
        return f"error: cannot read video duration: {probe.stderr[-300:]}"
    outdir = tempfile.mkdtemp(prefix="frames-")
    lines = [f"[video: {duration:.1f} s, {frames} frames saved in {outdir}]"]
    for i in range(frames):
        t = duration * (i + 0.5) / frames
        f = os.path.join(outdir, f"t{t:07.2f}.png")
        subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", path, "-frames:v", "1", "-y", f],
                       capture_output=True, timeout=120)
        lines.append(f"\n## t = {t:.1f} s\n" + (_describe(f, question) if os.path.isfile(f) else "error: frame not extracted"))
    return "\n".join(lines)


if __name__ == "__main__":
    mcp.run()
