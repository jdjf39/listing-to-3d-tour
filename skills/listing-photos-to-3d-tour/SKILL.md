---
name: listing-photos-to-3d-tour
description: Turn the photos of a house listing (Airbnb, Zillow, real-estate) into a walkable 3D photo tour that runs free on a Mac, using Apple SHARP Gaussian splats, the real lens per photo, a next/back walkthrough viewer with drag-to-look, and no black edges or warping. Use when someone wants a "3D tour from listing photos", "make the photos 3D", "walk through the house from the pictures", "Gaussian splat of the listing", or a free alternative to Matterport when nobody can visit the house.
metadata:
  tags: [3d-tour, gaussian-splatting, real-estate, airbnb, sharp, three-js, free, main]
---

# Listing photos → 3D tour

Repo: `listing-to-3d-tour` (run from its root). Full method: `photo3d/README.md`.

## Steps
1. Setup once: `zsh setup/setup_mac.sh`.
2. Every listing photo into `photos/` as `p01.jpg …` (2560 wide). Look at a contact sheet (`scripts/contact.py photos out.jpg`) and
   write `tour.json` = `[["p23","Outside"], …]` in walking order (outside → entry → living → kitchen → bedroom → bath).
3. Lens per photo in `focal.json` (px at 2560 wide). Quick: wide rooms 16 mm (`f = 2560·16/36 ≈ 1138`), verticals ~24 mm,
   close-ups ~35 mm. Exact: use the `solve-photo-cameras` skill.
4. `.venv/bin/python photo3d/run_sharp.py --in photos --out splat/out2 --focal focal.json` (~1 min a photo, MPS).
5. Optional, more room to look around: `widen-photos-outpaint` skill, then rerun step 4 for those photos.
6. Optional, one connected house: needs solved cameras + Blender house depth → `photo3d/merge.py`, then
   `photo3d/spotfill.py <outdoor,names>`.
7. `zsh photo3d/serve.sh` → http://localhost:5241. Check every stop by eye: drag to the limits, look for black, specks,
   doubles, blobs. Screenshot the views for the client.

## Rules
- Never let the view be wider than the photo (`fitFov` already does this); zoom in as the look moves off-axis.
- Keep motion small on single photos; SHARP stretches if you move far from the original viewpoint.
- At a placed spot: show that photo in full + filler from others outside its view, never inside it.
- Indoor and outdoor photos never fill each other.
- Keep far splats in the main photo (reflections, trees); cap distance only on filler.
- SHARP's model licence is research-only: say so before anyone uses the result commercially (`TOOLS.md › Licences`).

## Done means
Every stop in `tour.json` opens and is checked by eye at both drag limits, with no black edges. You have screenshots,
and the licence caveat has been passed on.
