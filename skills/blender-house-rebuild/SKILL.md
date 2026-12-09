---
name: blender-house-rebuild
description: Rebuild a real house in Blender from its listing photos (scripted, headless Cycles), with measured walls and openings, furniture, scanned Poly Haven materials colour-matched to the photos, archviz lighting, cloth-simulated textiles and a golden-hour film. Use when someone wants "the house in 3D", "a Blender model of the Airbnb", "a realistic 3D render of the property", "a golden-hour flythrough", or a house model for depth maps, 360 panoramas or Unreal.
metadata:
  tags: [blender, archviz, 3d-modeling, cycles, real-estate, poly-haven, golden-hour]
---

# Rebuild the house in Blender

Guide: `scenes/README.md`. Example house: `scenes/house.py` (Den on Daniels).

## Steps
1. Cameras first (`solve-photo-cameras` skill). Measure the footprint, ceiling and openings from them.
2. `scenes/house.py` (with `lib.py`): plan in metres in the docstring, walls with holes, deck, roof. Then
   `furniture.py` and `exterior.py`. `blender -b -P scenes/house.py` → house.blend.
3. Check against every photo: `scenes/photocam.py` + `scripts/pair.py`. Fix and repeat.
4. Materials: `scripts/fetch_polyhaven.py`, eyedropper the photos' colours into `scripts/make_textures.py`, then `scenes/hero.py`.
5. Light: `scenes/course.py` (sun ~16° high, ~3000 K, area lights at windows, light-passing glass), then `scenes/remodel.py` (cloth).
6. Stills/films: `scenes/coursecam.py` or `herocam.py`, graded with `scripts/grade.py`. Or use `scripts/rebuild.sh` for the chain.

## Rules
- Run Blender outside any sandbox, ≤ 2 renders at once, `caffeinate -i` and AC power for long renders.
- Interior cameras level; lens shift, never tilt.
- Preview cheap (540–720 px, 24–64 spp), show a still sheet, get a yes, then render full.
- Renders can die under GPU pressure: film scripts skip frames already on disk, so just rerun them.
