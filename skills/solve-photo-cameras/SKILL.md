---
name: solve-photo-cameras
description: Work out where each listing photo was taken from (position, direction, lens) using vanishing points, metric depth and feature matching, so photos can be placed in one shared house and a 3D model can be built and checked against them. Use when someone needs the "camera position of each photo", "focal length of the photo", "line up the 3D model with the photos", "calibrate the listing photos", or before merging photo splats into one house or rebuilding a house in Blender.
metadata:
  tags: [camera-calibration, photogrammetry, vanishing-points, depth, opencv, blender]
---

# Solve the photo cameras

Scripts in `scripts/`. Output format: `examples/den-on-daniels/cams_all.json`.

## Steps
1. `vp.py photo [mask_rects]`: vanishing points on a vertical-corrected (real-estate) photo → lens (f px), horizon row,
   heading of each vanishing point. Mask out furniture and plants that confuse the lines.
2. Put the results in `geo.py` `CAL` (lens, horizon, which VP points along which wall) → level cameras
   `{pos, psi, f, yh}`. Position comes from intersecting rays to known points (corners, door frames) at known heights.
3. Hard photos: `depth.py in_names out_names` (Depth Anything V2 metric, indoor/outdoor models), then
   `solvecam.py photo '{"floor":[rects],"wallA":[...],"wallB":[...]}'` fits room planes → full pose.
4. Once a few photos are solved and the Blender house exists: `blender -b house.blend -P scenes/depthmaps.py -- cams.json names`,
   then `pose.py cams.json cams_all.json p09,p10` solves the rest by SIFT matching to solved photos (needs ≥ 30 inliers).
5. Check each one: `blender -b house.blend -P scenes/photocam.py -- p01` and `scripts/pair.py p01` (render | photo).

## Rules
- Pixels are always in the 2560-wide full-resolution frame.
- World = metres, z up, Blender axes; real-estate photos are level (no roll, verticals vertical). Use lens shift, not tilt.
- A good solve makes `photo3d/merge.py` report scale ≈ 0.8–1.2 for that photo. A NaN or wild scale means the solve
  (or the camera sits in a doorway, where the depth hits the frame).
- Depth Anything V2 Large is non-commercial; use the Small model for commercial work.
