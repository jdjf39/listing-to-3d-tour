# Listing photos → 3D tour

Turn the photos of a house (an Airbnb or real-estate listing) into:

1. **A 3D photo tour** you can walk through and drag to look around (the main thing, free, runs on a Mac).
2. **A tour video** recorded from that 3D tour, with fades, room titles and music.
3. **A full 3D rebuild of the house in Blender**: golden-hour film, 360° panorama tour, and an Unreal Engine version to play with.

Everything here is the *method and the code*. No photos, renders or models are included: you bring the photos.

> Built and tested on the "Den on Daniels" listing (27 photos, Orlando). The camera solutions for that house
> are in `examples/den-on-daniels/` so you can see what the files look like.

---

## Which path do you want?

| You want | Path | Cost | Time |
|---|---|---|---|
| A real walkthrough of a house you can visit | Scan it: Polycam / Luma / Scaniverse / Matterport (see [TOOLS.md](TOOLS.md)) | free → paid | 20 min walking |
| 3D from **only the listing photos** | **`photo3d/`** (this repo, Apple SHARP) | free | ~1 min a photo |
| Room-to-room tour + more room to look around | `photo3d/` + **camera solve** + **Blender house** | free | a day |
| A cinematic film / 360° tour you fully control | `scenes/` (Blender rebuild) + `pano-tour/` | free | days |
| Play with it in a game engine | `unreal/` | free | hours |

---

## Quick start (photos → 3D tour, free)

```bash
zsh setup/setup_mac.sh                      # Blender, ffmpeg, Python env with SHARP, viewer packages, free assets
cp ~/Downloads/listing/*.jpg photos/        # name them p01.jpg, p02.jpg ... in walking order if you can
.venv/bin/python photo3d/run_sharp.py --in photos --out splat/out2 --default-f35 16
cp photo3d/tour.example.json tour.json      # edit: [["p01","Living room"], ...] in walking order
zsh photo3d/serve.sh                        # open http://localhost:5241
```

That already gives you every photo as a 3D scene, a next/back walkthrough, drag-to-look, and auto drift.

### Make it better (each step is optional)

1. **Use the real lens.** Listing photos are ultra-wide (14–18 mm). A wrong guess = stretched, warped rooms.
   Solve each photo's lens with `scripts/vp.py` / `scripts/pose.py`, put them in `focal.json`, rerun `run_sharp.py --focal focal.json`.
2. **Widen the photos (outpaint) so there's room to look around.** `photo3d/widen.py` makes a wider, realistic
   version of each photo, the 3D is built from the wide one, and the viewer still frames the ORIGINAL shot.
   Dragging now shows believable room instead of black. See [photo3d/README.md](photo3d/README.md#widening).
3. **Put the photos in one house.** With a solved camera per photo and a rough 3D house (Blender), `photo3d/merge.py`
   places every photo where it was taken, so photos of the same room fill each other's gaps.
4. **Record a video.** `photo3d/video/` records the tour frame by frame and edits it with titles and music.

Full method, every lesson and every bug we hit: **[photo3d/README.md](photo3d/README.md)**.

---

## Repo map

```
README.md            you are here
TOOLS.md             every free and paid tool for 3D tours / splats / scans / 360, and what each is for
setup/               setup_mac.sh, requirements
photo3d/             MAIN: photos -> 3D splats -> viewer -> video
  run_sharp.py         SHARP with the real lens per photo (and widened photos)
  widen.py             outpaint photos wider (any tool, free local SDXL, or quick test fill)
  merge.py             place calibrated photos in the shared house frame (needs house depth renders)
  spotfill.py          per-spot filler so neighbouring photos fill gaps without ghosting
  viewer/              index.html = the walkthrough, tour.html = scripted renderer for video
  video/               record.mjs (headless Chrome) + edit.py (fades, titles, music)
  serve.sh             wires a project's files into the viewer and serves it
scripts/             camera solve (vp.py, pose.py, solvecam.py, depth.py, geo.py), grading, accent edit,
                     Unreal export, Poly Haven download, helpers
scenes/              Blender: house rebuild (house/furniture/exterior/lib), materials (hero), archviz lighting
                     (course, remodel), cameras/films, photo projection walk, depth maps, 360 panoramas (pano.py)
pano-tour/           360° panorama tour viewer (hotspots, minimap) + notes on the iMeshh method
unreal/              import + scene setup + Movie Render Queue scripts for Unreal Engine 5
skills/              Claude Code skills for each part (tagged), copy into ~/.claude/skills/
examples/            Den on Daniels camera solutions (focal.json, cams_all.json)
```

Workspace folders (`photos/ renders/ splat/ out/ ph/ logs/ check/ depth/ tools/ .venv/`) are created as you work
and are ignored by git. Run every command from the repo root (or set `PROJECT_ROOT`).

## Ground rules that cost us hours

- **Blender**: run outside any sandbox (Cycles/Metal needs to write its kernel cache), and never more than **2 renders
  at once** on a 24 GB Mac (5 at once crashed the machine). Long renders: plug in, `caffeinate -i`.
- **Never trust a guessed lens** on listing photos. Solve it or estimate 16 mm.
- **Look at the result.** Every step here was checked by eye in the viewer, not just "the script ran".
- **Licences**: Apple SHARP's model is for research use; Depth Anything V2 Large is non-commercial. Read
  [TOOLS.md › Licences](TOOLS.md#licences) before using results commercially (an Airbnb listing is commercial).
