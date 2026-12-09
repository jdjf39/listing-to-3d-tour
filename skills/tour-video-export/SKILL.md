---
name: tour-video-export
description: Record the 3D photo tour into a finished walkthrough video (headless Chrome frame capture of the splat viewer, slow look-around moves per room, crossfades, title card, room names, music, phone-size copy). Use when someone wants "a video of the 3D tour", "a walkthrough video for the listing", "something I can post or text to the owner", or a video version of the interactive tour.
metadata:
  tags: [video, ffmpeg, puppeteer, 3d-tour, real-estate, editing]
---

# 3D tour → video

Scripts: `photo3d/viewer/tour.html` (scripted renderer), `photo3d/video/record.mjs`, `photo3d/video/edit.py`.

## Steps
1. Viewer data ready (`listing-photos-to-3d-tour` skill) and `photo3d/serve.sh` running.
2. Shot list `tour_shots.json` (start from `photo3d/video/shots.example.json`): per stop `id, label, dur` and the move:
   placed spots `yaw ±0.12–0.18, push 0→0.18 m`, single photos `yaw ±0.045, zoom 1.04→1.12`. About 3.6–4.8 s a stop.
3. `PREVIEW=1 node photo3d/video/record.mjs tour_shots.json`: 3 frames a shot. Make a contact sheet and check it.
4. Full: `node photo3d/video/record.mjs tour_shots.json` (1080p30, ~10 s a shot on an M-series Mac).
5. `.venv/bin/python photo3d/video/edit.py --shots tour_shots.json --music track.wav --title "…" --out out/tour.mp4`
6. Phone copy under 30 MB: `ffmpeg -i out/tour.mp4 -vf scale=1280:-2 -crf 24 -c:a aac -b:a 128k out/tour-phone.mp4`.
7. Watch it (contact sheet every ~3 s + a loudness check) before sending.

## Rules
- Music: only tracks you have rights to. A calm cinematic or soft piano bed suits a rental.
- Text is drawn as PNG overlays, so it works on ffmpeg builds without drawtext.
- Recording and the live viewer both use the GPU: don't judge the live viewer's speed while recording.
