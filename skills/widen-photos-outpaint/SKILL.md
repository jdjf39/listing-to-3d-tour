---
name: widen-photos-outpaint
description: Make a listing photo wider with realistic AI outpainting before turning it into 3D, so the 3D tour has believable room past the original frame and the viewer can crop back to the original shot. Use when a 3D photo tour shows black or stretched edges when you look around, when someone says "generate a larger image of the room", "extend the photo", "outpaint", "make it wider so we can crop back", or before running SHARP on photos that won't be placed in a shared house.
metadata:
  tags: [outpainting, preprocessing, 3d-tour, sdxl, image-generation, free-or-paid]
---

# Widen photos (outpaint) for 3D

Script: `photo3d/widen.py`. Background: `photo3d/README.md#widening`.

## Why it works
The 3D scene can only contain what the photo saw. Widen the photo first (AI continues the room), build the 3D from the
wide image with the ORIGINAL focal length, and the viewer still frames the original shot. Looking around now reveals
generated room instead of black.

## Steps
1. Pick photos that are shown on their own (not the ones merged into a shared house: there the other photos fill the gaps).
2. Choose the fill tool:
   - free, local: `.venv/bin/python photo3d/widen.py auto photos/p07.jpg wide --ratio 1.4 --backend sdxl`
     (install `setup/requirements-sdxl.txt`, ~7 GB model on first run)
   - any other tool (Photoshop Generative Expand, ComfyUI, Krea, Higgsfield…): `widen.py prep photos/p07.jpg wide`,
     fill `wide/p07_canvas.png` where `wide/p07_mask.png` is white, save as `wide/p07_filled.png`, then
     `widen.py finish photos/p07.jpg wide/p07_filled.png wide`.
   - pipeline test only: `--backend cv2` (blurry).
3. Look at `wide/p07_wide.jpg`. Reject fills that invent doors, windows or furniture that aren't there.
4. `.venv/bin/python photo3d/run_sharp.py --in wide --out splat/out2 --focal focal.json --only p07`
5. Add `"p07": 1.4` to `widen.json` in the project root and restart `photo3d/serve.sh`.

## Rules
- Pad evenly (the script does): the lens centre must stay the image centre.
- The original pixels are pasted back untouched; only the border is generated.
- Ratio 1.3–1.5. More means more invented room and more risk.
- Prompt: "the same room continuing naturally, same walls, floor, ceiling, lighting, real estate photography".
- Tell the client the border is generated. It's for looking around, not a claim about the real room.
