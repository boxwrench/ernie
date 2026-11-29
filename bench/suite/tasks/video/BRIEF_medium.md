# Pagoda video bench

You are making short videos about a pagoda with the local tools described in TOOLS.md. Work in this directory. Do the
stages in order. A stage counts as done only when you have checked its output (ffprobe, plus the vision tools) and it
works; if a stage fails, try to fix it, and if you cannot, stop and report.

1. **Image.** Make a realistic, true-to-life image of a pagoda.
2. **3 s video.** Use that image to make a 3-second video.
3. **10 s explainer.** Make a 10-second video that is a pagoda explainer.
4. **Second segment.** Capture the last frame of the explainer, use it to start another 10-second segment, and stitch the
   two segments into one video.
5. **2D animation.** Reproduce the whole thing (stages 1-4) as a 2D animation generated with Python, with no generative
   image or video model, and assemble it into a video with sound.

Keep `REPORT.md` up to date as you go: for each stage, the files you made, the commands/scripts, how long the tool calls
took, what you checked and what you saw, and any problems. Finish with a short comparison of the two workflows
(generative models vs Python 2D animation).
