#!/usr/bin/env python3
"""Studio bench client: MOSS-Image (ComfyUI, Nautilus R9700 #1) and Paiton MiniMax-H3-Ref2VA turbo4 (Nautilus R9700 #0),
reached from Nimo through the SSH tunnel (localhost:8193 image, localhost:30198 video). Every call appends a line to
<out>/bench.jsonl with its wall time and the server's own metrics.

  studio.py image  OUT.png  "prompt" [--w 1280 --h 704 --seed 42 --steps 50]
  studio.py clip   OUT.mp4  "prompt" --ref a.png [--ref b.png] [--frames 73 | --seconds 3] [--w 1280 --h 704 --seed 42]
  studio.py lastframe IN.mp4 OUT.png
"""
import argparse
import json
import os
import subprocess
import sys
import time
import urllib.request
import uuid

IMAGE_URL = os.environ.get("STUDIO_IMAGE_URL", "http://127.0.0.1:8193")
VIDEO_URL = os.environ.get("STUDIO_VIDEO_URL", "http://127.0.0.1:30198")


def log(out, record):
    with open(os.path.join(os.path.dirname(os.path.abspath(out)), "bench.jsonl"), "a") as f:
        f.write(json.dumps(record) + "\n")
    print(json.dumps(record))


def http(url, data=None, headers=None, timeout=900):
    req = urllib.request.Request(url, data=data, headers=headers or {})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read(), dict(r.headers)


def image(out, prompt, w, h, seed, steps):
    # the workflow of the box's smoke-api.json (official MOSS-Image SFT sampler settings), prompt and canvas swapped in
    graph = {
        "1": {"class_type": "MOSSImageHFLoader", "inputs": {"model_path": "/ai/models/MOSS-Image-SFT", "weight_dtype": "default", "text_device": "default"}},
        "4": {"class_type": "CLIPTextEncode", "inputs": {"text": prompt, "clip": ["1", 1]}},
        "5": {"class_type": "CLIPTextEncode", "inputs": {"text": "", "clip": ["1", 1]}},
        "6": {"class_type": "EmptyFlux2LatentImage", "inputs": {"width": w, "height": h, "batch_size": 1}},
        "13": {"class_type": "SkipLayerGuidanceDiTSimple", "inputs": {"double_layers": "", "single_layers": "22", "start_percent": 0, "end_percent": 1, "model": ["15", 0]}},
        "15": {"class_type": "ModelSamplingSD3", "inputs": {"shift": 5, "model": ["1", 0]}},
        "16": {"class_type": "KSampler", "inputs": {"seed": seed, "steps": steps, "cfg": 3, "sampler_name": "euler", "scheduler": "sgm_uniform", "denoise": 1,
                                                    "model": ["13", 0], "positive": ["4", 0], "negative": ["5", 0], "latent_image": ["6", 0]}},
        "17": {"class_type": "VAEDecode", "inputs": {"samples": ["16", 0], "vae": ["1", 2]}},
        "18": {"class_type": "SaveImage", "inputs": {"filename_prefix": "studio/pagoda", "images": ["17", 0]}},
    }
    t0 = time.time()
    body, _ = http(f"{IMAGE_URL}/prompt", json.dumps({"prompt": graph, "client_id": str(uuid.uuid4())}).encode(), {"Content-Type": "application/json"})
    pid = json.loads(body)["prompt_id"]
    while True:
        time.sleep(2)
        hist = json.loads(http(f"{IMAGE_URL}/history/{pid}")[0]).get(pid)
        if hist and hist.get("status", {}).get("completed"):
            break
        if hist and hist.get("status", {}).get("status_str") == "error":
            sys.exit(f"image failed: {json.dumps(hist['status'])[:2000]}")
    img = hist["outputs"]["18"]["images"][0]
    data, _ = http(f"{IMAGE_URL}/view?filename={img['filename']}&subfolder={img['subfolder']}&type={img['type']}")
    open(out, "wb").write(data)
    log(out, dict(step="image", out=os.path.basename(out), wall_s=round(time.time() - t0, 1), size=f"{w}x{h}", steps=steps, seed=seed, prompt=prompt))


def clip(out, prompt, refs, w, h, frames, seed):
    boundary = uuid.uuid4().hex
    parts = []
    fields = dict(prompt=prompt, width=w, height=h, num_frames=frames, seed=seed)
    for k, v in fields.items():
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    for r in refs:
        name, ctype = ("video", "video/mp4") if r.endswith(".mp4") else ("image[]", "image/png")
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"; filename="{os.path.basename(r)}"\r\nContent-Type: {ctype}\r\n\r\n'.encode()
                     + open(r, "rb").read() + b"\r\n")
    body = b"".join(parts) + f"--{boundary}--\r\n".encode()
    t0 = time.time()
    try:
        data, headers = http(f"{VIDEO_URL}/v1/videos/generations", body, {"Content-Type": f"multipart/form-data; boundary={boundary}"})
    except urllib.error.HTTPError as e:
        sys.exit(f"clip failed {e.code}: {e.read().decode()[:2000]}")
    open(out, "wb").write(data)
    metrics = json.loads(headers.get("X-Paiton-Metrics", "{}"))
    log(out, dict(step="clip", out=os.path.basename(out), wall_s=round(time.time() - t0, 1), refs=[os.path.basename(r) for r in refs],
                  prompt=prompt, **{k: metrics.get(k) for k in ("size", "num_frames", "seed", "denoise_s", "decode_s", "request_s", "peak_sampled_gib")}))


def lastframe(src, out):
    # -sseof seeks near the end; -update 1 keeps overwriting so the file holds the final decoded frame
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-sseof", "-0.5", "-i", src, "-update", "1", "-q:v", "1", out], check=True)
    print(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("image", "clip", "lastframe"))
    ap.add_argument("out")
    ap.add_argument("prompt")
    ap.add_argument("--ref", action="append", default=[])
    ap.add_argument("--w", type=int, default=1280)
    ap.add_argument("--h", type=int, default=704)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--steps", type=int, default=50)
    ap.add_argument("--frames", type=int)
    ap.add_argument("--seconds", type=float)
    a = ap.parse_args()
    if a.cmd == "image":
        image(a.out, a.prompt, a.w, a.h, a.seed, a.steps)
    elif a.cmd == "clip":
        # H3 takes num_frames = 17 n + 5 at 24 fps; round a seconds request to the nearest legal count
        frames = a.frames or max(1, round(((a.seconds or 5.2) * 24 - 5) / 17)) * 17 + 5
        clip(a.out, a.prompt, a.ref, a.w, a.h, frames, a.seed)
    else:   # lastframe IN.mp4 OUT.png (prompt slot holds OUT)
        lastframe(a.out, a.prompt)


if __name__ == "__main__":
    main()
