"""Vision tools for a text-only model: an MCP stdio server that sends images to a small vision model on the NPU
(FastFlowLM, OpenAI-compatible, default qwen3.5:0.8b on :52625) and returns its text description.

Tools:
  look_at_image(path, question)        describe an image file (png/jpg/webp/gif)
  render_and_look(path, question, ...)  render an .html or .svg file in headless Chrome, save <file>.render.png, describe it

Env: VISION_URL (default http://127.0.0.1:52625/v1), VISION_MODEL (default qwen3.5:0.8b), VISION_MAX_SIDE (1024).
"""
from __future__ import annotations

import base64
import io
import json
import os
import subprocess
import tempfile
import urllib.request

from mcp.server.fastmcp import FastMCP
from PIL import Image

URL = os.environ.get("VISION_URL", "http://127.0.0.1:52625/v1")
MODEL = os.environ.get("VISION_MODEL", "qwen3.5:0.8b")
MAX_SIDE = int(os.environ.get("VISION_MAX_SIDE", "1024"))
SYSTEM = ("You are the eyes of another AI that cannot see. Describe exactly what is visible: layout, objects, colors, "
          "text (quote it), numbers and anything that looks broken or wrong. Do not guess beyond the image. Be concise.")

mcp = FastMCP("vision", instructions="You cannot see images yourself. Use these tools to have a small vision model "
              "describe an image or a rendered HTML/SVG file. Its descriptions can contain small errors.")


def _describe(png_or_path: str | bytes, question: str) -> str:
    im = Image.open(io.BytesIO(png_or_path) if isinstance(png_or_path, bytes) else png_or_path).convert("RGB")
    im.thumbnail((MAX_SIDE, MAX_SIDE))
    buf = io.BytesIO()
    im.save(buf, "PNG")
    body = {"model": MODEL, "max_tokens": 700, "temperature": 0.2, "messages": [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": [
            {"type": "image_url", "image_url": {"url": "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()}},
            {"type": "text", "text": question or "Describe this image in detail."}]}]}
    req = urllib.request.Request(URL + "/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.load(r)["choices"][0]["message"]["content"].strip()


@mcp.tool()
def look_at_image(path: str, question: str = "Describe this image in detail.") -> str:
    """Have the vision model look at an image file and answer a question about it (or describe it)."""
    path = os.path.abspath(os.path.expanduser(path))
    if not os.path.isfile(path):
        return f"error: no such file {path}"
    return _describe(path, question)


@mcp.tool()
def render_and_look(path: str, question: str = "Describe what this page looks like in detail, including anything that looks broken.",
                    width: int = 1024, height: int = 768, wait_ms: int = 2000) -> str:
    """Render a local .html or .svg file in headless Chrome (after wait_ms of animation/scripts), save the screenshot
    next to it as <file>.render.png, and have the vision model describe it."""
    path = os.path.abspath(os.path.expanduser(path))
    if not os.path.isfile(path):
        return f"error: no such file {path}"
    out = path + ".render.png"
    with tempfile.TemporaryDirectory() as prof:
        cmd = ["google-chrome", "--headless=new", "--disable-gpu", "--no-first-run", "--hide-scrollbars",
               f"--user-data-dir={prof}", f"--window-size={width},{height}", f"--virtual-time-budget={wait_ms}",
               f"--screenshot={out}", "file://" + path]
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if not os.path.isfile(out):
        return f"error: render failed: {p.stderr[-500:]}"
    return f"[screenshot saved: {out}]\n" + _describe(out, question)


if __name__ == "__main__":
    mcp.run()
