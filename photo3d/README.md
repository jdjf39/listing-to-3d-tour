# photo3d: listing photos → walkable 3D tour

What it does: every listing photo becomes a small 3D scene (a "Gaussian splat") made by Apple's free SHARP model.
The viewer frames each scene exactly like the original photo, so it looks real. The camera drifts or you drag,
and the room has depth. Photos with a known camera position are placed in one shared house, so looking
around fills in from the other photos of that room.

```
photos/*.jpg ──run_sharp.py──▶ splat/out2/*.ply ─────────────────────────────▶ viewer (single photos)
      │                               │
      ├─ widen.py (optional) ─────────┘
      │
      └─ camera solve (scripts/vp.py, pose.py) ─▶ cams_all.json ─┐
         Blender house ─ scenes/depthmaps.py ─▶ renders/depth ───┴─ merge.py ─▶ splat/world ─ spotfill.py ─▶ viewer ("look around")
                                                                                          viewer ─ video/record.mjs ─ video/edit.py ─▶ out/*.mp4
```

## 1. Photos
Download every photo of the listing (Airbnb's "Show all photos" page has them all) into `photos/`, named
`p01.jpg, p02.jpg …`. 2560 px wide is the size Airbnb serves and what the scripts assume for lens numbers.

## 2. Lens (the #1 cause of warping)
Listing photos have no EXIF, and SHARP then guesses 30 mm. Real-estate photographers shoot 14–18 mm, so the guess
makes rooms look stretched. Fix it:
- **Quick:** `--default-f35 16` (16 mm equivalent) works for most wide room shots; use ~24 for vertical
  detail shots and ~35 for close-ups.
- **Exact:** solve the camera (section 5) and write `focal.json` = `{ "p01": 1193.4, ... }` (focal in pixels for a
  2560-wide photo). Rule of thumb: `f_px = 2560 × f_mm / 36`.

```bash
.venv/bin/python photo3d/run_sharp.py --in photos --out splat/out2 --focal focal.json --default-f35 16
```
About 45–60 s a photo on an M-series Mac (MPS). Output: one ~66 MB `.ply` per photo (~1.2 M splats).

## 3. Viewer
```bash
cp photo3d/tour.example.json tour.json   # [["p23","Outside"],["p21","Stairs"],...] in walking order
zsh photo3d/serve.sh                     # http://localhost:5241
```
- Next/back arrows (or arrow keys) walk through `tour.json`. Drag to look around. "Auto drift" moves the camera slowly.
- **No black edges:** the viewer's field of view is fitted *inside* the photo's own field of view, and it zooms in
  slightly as you look further off-axis. A view wider than the photo always shows black.
- **No warping:** motion is kept small for single photos (SHARP is accurate near the original viewpoint and
  stretches if you move far).

<a name="widening"></a>
## 4. Widening (outpainting): more room to look around
A photo only contains what the lens saw, so you hit its edge quickly. The fix is to make a wider, realistic
version of the photo first:

1. `widen.py prep` puts the photo in the middle of a canvas 1.4× bigger (even padding, so the lens centre stays centred)
   and writes a mask of the border.
2. Any outpaint tool fills the border: free local SDXL (`--backend sdxl`), ComfyUI, Photoshop Generative Expand, Krea, Higgsfield…
3. `widen.py finish` pastes the **untouched original** back on top with a soft seam and writes `<name>.widen.json`.
4. `run_sharp.py` builds the 3D from the wide image with the **original** focal length (same pixel scale),
   so the original part sits exactly where it was and the generated border extends the room around it.
5. The viewer still frames the original shot, but with `widen.json` = `{ "p01": 1.4 }` it allows bigger looks/drift
   with less safety zoom, because there is real (generated) room past the edges.

```bash
.venv/bin/python photo3d/widen.py auto photos/p01.jpg wide --ratio 1.4 --backend sdxl   # free, local
# or with any other tool:
.venv/bin/python photo3d/widen.py prep photos/p01.jpg wide --ratio 1.4   # -> wide/p01_canvas.png + wide/p01_mask.png
#   ...fill it in your tool, save wide/p01_filled.png...
.venv/bin/python photo3d/widen.py finish photos/p01.jpg wide/p01_filled.png wide
.venv/bin/python photo3d/run_sharp.py --in wide --out splat/out2 --focal focal.json --only p01
```
Tips: keep the ratio 1.3–1.5 (more = more invented room). Prompt for "the same room continuing". Check the fill by
eye: a wrong door or window in the border will show up when you look around. Don't widen photos that you place in
the house (step 6): there, the other photos fill the gaps with real content.

## 5. Camera solve (where each photo was taken)
Needed only for step 6 (placing photos in one house) and for the Blender rebuild.
- `scripts/vp.py photo` finds vanishing points in a vertical-corrected (real-estate) photo → lens, heading, horizon.
- `scripts/geo.py` turns those into level cameras (`CAL` there is the Den on Daniels example: replace with yours).
- `scripts/depth.py in_names out_names` → metric depth per photo (Depth Anything V2) for `scripts/solvecam.py`
  (fits floor/wall/ceiling planes → camera pose in the room).
- `scripts/pose.py cams_in.json cams_out.json p09,p10` solves new photos (full rotation + focal) by matching SIFT
  features against already-solved photos and lifting them to 3D with the house depth renders.
- Check a solve: render the Blender house from it (`scenes/photocam.py`) and compare side by side (`scripts/pair.py`).

Camera file format (`cams_all.json`, see `examples/den-on-daniels/`): either a level camera
`{pos:[x,y,z], psi: heading°, f, yh: horizon row}` or a full one `{pos, R: 3x3 world-from-camera (Blender axes), f, cx, cy, W, H}`.
World: metres, z up, Blender coordinates.

## 6. One house: merge + filler
```bash
blender -b house.blend -P scenes/depthmaps.py -- cams_all.json p01,p02,...   # house depth from each photo's camera
.venv/bin/python photo3d/merge.py          # -> splat/world/<n>.ply, <n>_fill.ply, manifest.json
.venv/bin/python photo3d/spotfill.py p14,p15   # list the OUTDOOR spots; -> splat/world/<n>_spot.ply
```
What merge does per photo: projects every splat into the photo, compares its depth with the house depth at that
pixel, takes the median ratio as the **scale** (Den on Daniels: 0.82–1.17, a good sign the lens + pose are right),
then moves the splats into world coordinates (OpenCV camera → Blender camera → world).

The viewer at a placed spot shows: that photo in full + a **spot filler** built from the other photos, which:
- keeps only splats that sit on the real house surface (depth within 12%), away from the photo edges, and small;
- drops anything inside the current photo's view (so nothing doubles over the real photo);
- drops anything within 1.5 m of the camera (floaters right in front of the lens);
- never mixes indoor and outdoor photos (indoor splats seen through windows made black blobs on the deck).

## 7. Video
```bash
cd photo3d/video && npm install && cd -
cp photo3d/video/shots.example.json tour_shots.json   # id, label, seconds, yaw/pitch/zoom/push moves per shot
PREVIEW=1 node photo3d/video/record.mjs tour_shots.json   # 3 frames a shot: check framing first
node photo3d/video/record.mjs tour_shots.json             # ~10 s a shot at 1080p30 on an M-series Mac
.venv/bin/python photo3d/video/edit.py --shots tour_shots.json --music my_track.wav --title "Den on Daniels" --out out/tour.mp4
```
`edit.py`: 0.7 s crossfades, a title card on the first shot, room names lower-left, fade in/out, music trimmed with
fades, loudness −16 LUFS. Text is drawn as PNG overlays (works with any ffmpeg build). For phones, make a 1280-wide
copy: `ffmpeg -i out/tour.mp4 -vf scale=1280:-2 -crf 24 out/tour-phone.mp4`.

## Lessons (bugs we hit, so you don't)
| Symptom | Cause | Fix |
|---|---|---|
| Black around the picture | viewer field of view wider than the photo | `fitFov` inside the photo frustum + zoom as you look away |
| Rooms look stretched/warped | SHARP's 30 mm lens guess | real focal per photo (`focal.json`) |
| Dark specks all over walls/ceiling | splats thinned for speed, background shows through | keep all splats of the photo you stand in |
| Ghost second coffee table | another photo's splats inside this photo's view | spot filler drops anything inside the current view |
| Black blob in glass reflections / far trees | splats over 40 m away were filtered out | keep far splats in the main photo; distance cap only on filler |
| Black blobs on the deck | indoor photos' splats seen through windows | outdoor spots borrow only from outdoor photos |
| One photo has scale NaN | its camera sits in a doorway, so the house depth hits the door frame | fall back to scale 1.0 |
| Viewer blank for a while | 66 MB files still loading / GPU busy rendering video | wait; the "Loading…" pill shows progress |
