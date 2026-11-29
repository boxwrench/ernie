# Local tools

Both generative models run on another machine and are reachable from here over HTTP. Each takes one request at a time.

## Image: MOSS-Image (ComfyUI API) at http://127.0.0.1:8193

Text-to-image. Submit a workflow with `POST /prompt` (`{"prompt": <graph>, "client_id": "<any uuid>"}` → `prompt_id`),
poll `GET /history/<prompt_id>` until `status.completed` is true, then download the image with
`GET /view?filename=..&subfolder=..&type=..` using the entry in `outputs["18"]["images"][0]`. A 1280x704, 50-step image
takes about 2 minutes. The working graph (change the prompt text in node 4, the canvas in node 6, the seed in node 16):

```json
{
 "1": {"class_type": "MOSSImageHFLoader", "inputs": {"model_path": "/ai/models/MOSS-Image-SFT", "weight_dtype": "default", "text_device": "default"}},
 "4": {"class_type": "CLIPTextEncode", "inputs": {"text": "PROMPT", "clip": ["1", 1]}},
 "5": {"class_type": "CLIPTextEncode", "inputs": {"text": "", "clip": ["1", 1]}},
 "6": {"class_type": "EmptyFlux2LatentImage", "inputs": {"width": 1280, "height": 704, "batch_size": 1}},
 "13": {"class_type": "SkipLayerGuidanceDiTSimple", "inputs": {"double_layers": "", "single_layers": "22", "start_percent": 0, "end_percent": 1, "model": ["15", 0]}},
 "15": {"class_type": "ModelSamplingSD3", "inputs": {"shift": 5, "model": ["1", 0]}},
 "16": {"class_type": "KSampler", "inputs": {"seed": 42, "steps": 50, "cfg": 3, "sampler_name": "euler", "scheduler": "sgm_uniform", "denoise": 1, "model": ["13", 0], "positive": ["4", 0], "negative": ["5", 0], "latent_image": ["6", 0]}},
 "17": {"class_type": "VAEDecode", "inputs": {"samples": ["16", 0], "vae": ["1", 2]}},
 "18": {"class_type": "SaveImage", "inputs": {"filename_prefix": "pagoda", "images": ["17", 0]}}
}
```

## Video: MiniMax-H3-Ref2VA (turbo4, 4 steps) at http://127.0.0.1:30198

Reference-to-video with a generated soundtrack. `GET /health` reports `busy`.
`POST /v1/videos/generations` returns the MP4 bytes (H.264 + AAC audio); timing metrics are in the `X-Paiton-Metrics`
response header. Errors come back as JSON `{"error": ...}` with status 400/500.

- Body: `multipart/form-data` with text fields and file fields `image` / `image[]` (and at most one `video`), or JSON
  `{"prompt": .., "images": [<base64>, ..], "video": <base64>, ..}`.
- `prompt` (required), `width` / `height` (multiples of 32, at least 256, at most 1344x768 pixels; default 864x480),
  `num_frames` (must be 17n+5, from 22 to 362, at 24 fps: 124 = 5.2 s, 362 = 15.1 s) or `seconds`, `seed`.
- 1 to 9 references are required (images, at most one of them a video); there is no text-only mode.
- Time: about 40 s for 3 s at 1280x704; about 1.5-2 minutes for a request near the budget below.
- **Token budget (quality):** keep each request at or under about 43,000 video tokens; that is the size this 4-step
  build gives clean results at. The server accepts larger requests (it caps size and frame count separately, not their
  product) but quality falls off: smearing, warping and the shot drifting off its subject. Video tokens ≈
  (width/32) × (height/32) × (5n + 3), where num_frames = 17n + 5. Canvas and length trade against each other:

  | Canvas | Tokens per latent frame | Longest clip inside the budget |
  |---|---:|---|
  | 1344x768 / 768x1344 | 1008 | 141 frames (5.9 s) |
  | 1280x704 | 880 | 158 frames (6.6 s) |
  | 1024x576 / 768x768 | 576 | 243 frames (10.1 s) |
  | 864x480 | 405 | 362 frames (15.1 s) |

  5-7 s clips are a good length for shots that will be cut together; 10 s works for a single scene at a smaller canvas.
- **Reference images:** make each reference at the video's resolution, or at least its aspect ratio; a mismatched
  reference gives poor generations.

Long requests: the bash tool moves a command that runs past its timeout to a background job (collect it with
`job_output`), or pass a larger `timeoutMs`.

## On this machine

- `ffmpeg` / `ffprobe`, Python 3 with NumPy, Pillow and pycairo, Blender (`blender`).
- Vision: you are a text-only model. The `look_at_image`, `look_at_video` and `render_and_look` tools ask a small local
  vision model to describe an image or video for you. Its descriptions are short and can miss detail, so ask it
  specific questions. Each call must finish within 60 s.
