# scenes: rebuild the house in Blender (5.x, Cycles)

Everything is a script, run headless: `blender -b <in.blend> -P scenes/<script>.py -- <args>`.
Run from the repo root. Blender must run **outside any sandbox** (Metal kernel cache) and **≤ 2 renders at once**.

## Build order
```bash
blender -b -P scenes/house.py                 # -> house.blend   walls, openings, deck, roof, furniture, exterior (procedural)
blender -b house.blend -P scripts/export_ue.py   # -> out/unreal/den.glb (only for Unreal; textures come from make_textures.py)
blender -b house.blend -P scenes/hero.py      # -> hero.blend    real scanned materials (Poly Haven), real plants/trees/mirror/cabinet, golden-hour sky
blender -b hero.blend -P scenes/course.py     # -> course.blend  archviz lighting rig, light-passing glass, render settings
blender -b course.blend -P scenes/remodel.py  # -> course2.blend cloth-simulated duvet + knit throw + couch throw, remodelled stools
```
`scripts/rebuild.sh` runs the chain and makes a still sheet. Needs `scripts/fetch_polyhaven.py` + `scripts/make_textures.py` first.

## How the house was measured (from photos only)
1. Solve each photo's camera (`scripts/vp.py`, `scripts/geo.py`, `scripts/solvecam.py`, `scripts/pose.py`, see photo3d/README.md §5).
2. Read real sizes off things of standard size (interior doors, kitchen counters, outlets), cast rays
   from the solved cameras to the floor and walls, and write the footprint into `house.py` (`H`, `X1`, `Y1`, the plan in the docstring).
3. Render the model from each solved camera (`scenes/photocam.py`) and compare side by side with the photo
   (`scripts/pair.py`). Fix and repeat until walls, doors and furniture line up.

`house.py`, `furniture.py`, `exterior.py` are the Den on Daniels example: for another house, keep `lib.py`
(helpers: boxes, walls with openings, materials, `srgb()`) and rewrite the plan.

## Scripts
| Script | What it does |
|---|---|
| `lib.py` | shared helpers: walls with door/window holes, boxes, bevels, Principled materials, colour from hex |
| `house.py` → `furniture.py`, `exterior.py` | the rebuild (architecture, furniture, deck/roof/yard/trees/sky) |
| `hero.py` | swaps stand-ins for scanned materials + real models, golden-hour HDRI sky |
| `course.py` | archviz lighting: photographer rig (sun + area lights at windows), glass that passes light, Cycles settings. Env: `SUN_EL SUN_AZ SUN SUN_K AREA WORLD WORLD_CAM` |
| `remodel.py` | cloth simulation for textiles, stool remodel |
| `photocam.py` | render from the exact solved camera of a listing photo (to check the model) |
| `depthmaps.py` | planar depth from each solved camera (used by `photo3d/merge.py` and `scripts/pose.py`) |
| `proj.py`, `proj_common.py`, `walk.py` | project the real photos onto the 3D rooms; Matterport-style glide between photo viewpoints, blending the two nearest photos with depth tests |
| `cam.py`, `film.py`, `herocam.py`, `coursecam.py` | stills and camera-move films (level cameras, lens shift instead of tilting) |
| `pano.py` | 360° equirectangular panoramas per standing spot (see pano-tour/) |
| `checkcam.py` | quick camera sanity check |
Helpers in `scripts/`: `grade.py` (post: S-curve, bloom, dispersion, vignette), `accent.py` (push-in/pan edit straight
from the full-res photos), `shot.py` (depth-displaced photo mesh fly-through), `rug.py` (procedural rug texture),
`patch_defs.py` (swap top-level functions in a script), `contact.py`/`grid.py`/`pair.py` (contact sheets, pixel grids, side-by-sides).

## Lessons
- Interior cameras: never tilt. Raise the camera and use lens shift (verticals stay vertical, like real-estate photos).
- Light through glass: give window glass a light-passing setup or interiors go dark and noisy (`course.py`).
- Golden hour: a low warm sun (~16° elevation, ~3000 K) plus a soft cool sky fill; exposure set per spot.
- Textiles read as real only with geometry: cloth-simulate the duvet and throws, then add a knit height map.
- Check renders against the photos at every step; small errors in ceiling height or lens show up as "it looks fake".
