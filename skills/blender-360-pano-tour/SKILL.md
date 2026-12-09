---
name: blender-360-pano-tour
description: Render 360° equirectangular panoramas of a Blender house at standing spots and serve them as a clickable web tour (drag to look, floor hotspots to walk between rooms, minimap, fades), the iMeshh method. Use when someone wants "a 360 tour", "panorama tour", "virtual tour like Matterport from the 3D model", "hotspots to walk between rooms", or when the photo tour isn't enough and a fully controllable tour is wanted.
metadata:
  tags: [360-tour, panorama, equirectangular, blender, webgl, virtual-tour, hotspots]
---

# 360° panorama tour from Blender

Guide: `pano-tour/README.md`. Renderer: `scenes/pano.py`. Viewer: `pano-tour/index.html`.

## Steps
1. Spots in `scenes/pano.py` `SPOTS`: one per zone and in doorways, eye height ~1.55 m, ≥ 1 m from walls/furniture.
   Outdoors: set `outside=True` (hides interior window lamps) and a lower exposure.
2. Test at 1024 px / 24 spp (~25 s each) and check hotspot placement in the viewer.
3. Final at 8192 px / 64 spp (~10–12 min each; ≤ 2 at once). 1024 looks blurry; 4096 is OK; 8192 is sharp when zoomed.
4. Copy to `pano-tour/pano/<spot>.jpg`, set `SPOTS`/`LINKS`/`VIA`/`ORDER` in `index.html`, serve with `python3 -m http.server`.

## Rules
- Hotspot angle = world azimuth − spot yaw. If a straight line to the next spot crosses a wall, add a `VIA` doorway point.
- Keep the horizon level: camera rotation `(π/2, 0, yaw − π/2)`.
- Optional upsell: variant layers (finishes, day/night) rendered as holdout PNGs over the base panorama (see NOTES).
