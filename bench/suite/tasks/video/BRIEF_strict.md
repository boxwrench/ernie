# Pagoda video bench (specification)

Make the deliverables below with the local tools in TOOLS.md. Work in this directory. Follow the specification exactly;
do not change a parameter unless the tool rejects it, and then say so in REPORT.md.

## Deliverables

| # | File | Spec |
|---|---|---|
| 1 | `out/s1_still.png` | MOSS-Image, 1024x576, 50 steps, seed 42. Realistic, true-to-life five-story wooden pagoda, daylight, whole building in frame, no text. |
| 2 | `out/s2_3s.mp4` | H3 from `s1_still.png`, 1024x576, `num_frames` 73, seed 7. One slow camera move; the pagoda stays whole and centred. |
| 3 | `out/s3_explainer.mp4` | H3 from `s1_still.png`, 1024x576, `num_frames` 243 (10.1 s). Visual tour of the pagoda (roofs, eaves, finial, base). H3 cannot draw readable text: add 3 captions afterwards with ffmpeg `drawtext`, each on screen at least 2.5 s. |
| 4 | `out/s4_lastframe.png`, `out/s4_seg2.mp4`, `out/s4_full.mp4` | Last frame of `s3_explainer.mp4` (before captions), 1024x576. Segment 2 from it with H3, same size, 243 frames. Join with captions on segment 1 only. The seam must have no visible jump. |
| 5 | `out5/` | Python 2D animation (pycairo + NumPy, no generative models) mirroring 1-4: still, 3 s, 10 s explainer with the same 3 captions, segment 2 from its last frame, joined. 1024x576, 24 fps, with sound (ambience plus narration). |

## Required checks (do each one; record the command and its output in REPORT.md)

- `ffprobe` every video: size, frame count, duration, audio stream present.
- Audio: run `ffmpeg -af volumedetect` on every video and report mean/max volume. Do not describe audio you have not measured.
- Vision: `look_at_image` on the still and on first/middle/last frames of every clip. Ask specific questions (tier count, warping, text, subject in frame).
- Seam: extract the last frame of segment 1 and the first frame of segment 2 and report the mean absolute pixel difference.
- Token budget: write out the token arithmetic for each H3 request.
- Timing: record the wall-clock time of every tool call that generates media.

## Report

`REPORT.md`: one section per deliverable with files, exact commands, timings, check outputs, problems. Then a short
comparison of generative vs Python 2D. Every claim in the report must be backed by a check you ran; mark anything you did
not verify as unverified.
