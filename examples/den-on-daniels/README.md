# Example: Den on Daniels (Orlando, 27 listing photos)

The camera solutions from the house this kit was built on, so you can see the formats:
- `focal.json`: focal length in pixels (2560-wide photo) for all 27 photos. 11 are solved; the rest are estimates
  (wide rooms 1250, vertical details 2200, close-ups 2600).
- `cams_all.json`: 11 solved cameras in the shared house frame (metres, z up). Six are level cameras
  `{pos, psi, f, yh}` (vanishing points) and five are full poses `{pos, R, f, cx, cy, W, H}` (`scripts/pose.py`, with inlier stats).
`photo3d/merge.py` found scales of 0.82–1.17 between SHARP and the house model for these, which is what a good solve looks like.
The photos themselves are not included: download them from the listing.
