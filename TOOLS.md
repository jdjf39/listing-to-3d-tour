# Tools for 3D house tours: free and paid

Prices and free tiers change often: treat "free tier" / "paid" as a guide and check the site before you commit.

## 1. You can go to the house: scan it (most accurate)

Walk through with a phone and the app builds the real 3D. Nothing is guessed.

| Tool | Cost | What you get | Notes |
|---|---|---|---|
| **Scaniverse** (Niantic) | free | Gaussian-splat or mesh scans on iPhone/Android, processed on the phone | best free option to try first |
| **Polycam** | free tier, paid Pro | room scans (LiDAR), splats from photos/video, floor plans | Pro unlocks exports + more captures |
| **Luma AI** | free tier, paid | splats / NeRFs from a phone video, web embeds | very realistic, light to share |
| **KIRI Engine** | free tier, paid | photo and video scans, splats, meshes | |
| **Matterport** | free app (limited), paid plans | the classic real-estate tour: dollhouse, floor plan, click-to-walk | what realtors use; iPhone works, their camera is better |
| **Zillow 3D Home** | free | 360 photo tours from an iPhone or 360 camera | for listings on Zillow |
| **Jawset Postshot** | free tier, paid | trains high-quality splats from photos/video on your own PC | Windows + NVIDIA GPU |
| **Brush** | free, open source | trains splats on your own computer, runs on Mac | github.com/ArthurBrussee/brush |
| **Nerfstudio / gsplat** | free, open source | research-grade splat/NeRF training | needs an NVIDIA GPU |
| **COLMAP / GLOMAP** | free, open source | camera positions from overlapping photos (the step before training) | needs photos that overlap a lot |

## 2. You only have the listing photos (what this repo does)

Listing photos barely overlap, so scanning tools fail. These make 3D from one photo at a time.

| Tool | Cost | What you get | Notes |
|---|---|---|---|
| **Apple SHARP** (`photo3d/run_sharp.py`) | free, runs on a Mac | one photo → 3D splat in about a minute | research licence; looks real near the original angle, stretches if you move far |
| **World Labs Marble** | free tier, paid | one or more photos → a walkable 3D world | invents what the photo doesn't show, so rooms are close but not exact |
| **Higgsfield** (3D / outpaint) | credits | image → 3D object, outpainting | the 3D is for objects, not whole rooms |
| **This repo's merge** (`photo3d/merge.py`) | free | photos placed where they were taken, filling each other's gaps | needs a solved camera per photo + a rough house model |

## 3. Making photos wider (outpainting), for more room to look around

| Tool | Cost | Notes |
|---|---|---|
| **SDXL inpainting, local** (`widen.py --backend sdxl`) | free | ~7 GB download, runs on Apple GPU or NVIDIA; OpenRAIL++ licence allows commercial use |
| **ComfyUI** + any inpaint/outpaint model | free | most control; use with `widen.py prep` / `finish` |
| **Photoshop Generative Expand / Adobe Firefly** | paid (Adobe) | best realism for interiors in our experience; use `prep` / `finish` |
| **Higgsfield outpaint, Krea, Clipdrop** | credits / paid | use `prep` / `finish` |
| **OpenCV inpaint** (`widen.py --backend cv2`) | free | instant blurry fill, only for testing the pipeline |

## 4. 360° panorama tours (from real 360 photos or Blender renders)

| Tool | Cost | Notes |
|---|---|---|
| **`pano-tour/` (this repo)** | free | WebGL viewer: drag, zoom, hotspots on the floor, minimap, fades |
| **Pannellum**, **Marzipano** | free, open source | drop-in 360 viewers with hotspots |
| **Kuula** | free tier, paid | upload 360 photos, add hotspots, share a link |
| **CloudPano**, **Ricoh360 Tours**, **iGUIDE** | paid | real-estate 360 platforms (iGUIDE uses its own camera) |
| **iMeshh-style platforms** | paid | 360 tours with a finish/colour configurator (see `pano-tour/NOTES-imeshh-method.md`) |

## 5. Building the house in 3D yourself

| Tool | Cost | Used for |
|---|---|---|
| **Blender 5.x** | free | the full rebuild (`scenes/`), Cycles renders, 360 panoramas, depth maps |
| **Unreal Engine 5** | free (Epic Games Launcher) | real-time version, path-traced film (`unreal/`); free for archviz, royalties only apply to big-revenue games |
| **Poly Haven** | free, CC0 | textures, HDRI sky, plants/trees/furniture models (`scripts/fetch_polyhaven.py`) |
| **Depth Anything V2** | free | depth from one photo, used in the camera solve (`scripts/depth.py`) |
| **OpenCV, SciPy** | free | vanishing-point / pose camera solving (`scripts/vp.py`, `scripts/pose.py`) |

## 6. Viewing and sharing splats

| Tool | Cost | Notes |
|---|---|---|
| **Spark** (sparkjs.dev) | free, MIT | the three.js splat renderer our viewer uses |
| **SuperSplat** (PlayCanvas) | free, open source | web editor: crop, clean, compress, publish a splat |
| **Luma / Polycam web embeds** | free tier | if you captured with those apps |

## Licences

- **Apple SHARP model**: "Apple Machine Learning Research Model" licence, meant for research. Using its output to
  market a rental is commercial use: read `tools/ml-sharp/LICENSE_MODEL` (or ask Apple) before publishing.
  For commercial work, use a phone scan (section 1) or Marble instead.
- **Depth Anything V2**: the Small model is Apache-2.0; Base/Large (which `scripts/depth.py` uses) are CC-BY-NC-4.0
  (non-commercial). Swap to the Small model for commercial work.
- **SDXL inpainting**: CreativeML OpenRAIL++-M, commercial use allowed within its use rules.
- **Poly Haven**: CC0. **Blender**: GPL (your renders are yours). **Unreal**: Epic EULA.
- **Spark, three.js**: MIT.
- **Music** for the video: bring a track you have the rights to (`edit.py --music`).
