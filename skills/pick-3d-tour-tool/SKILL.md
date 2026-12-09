---
name: pick-3d-tour-tool
description: Recommend the right way to get a 3D or virtual tour of a house (phone scan, photos-only 3D, 360 panoramas, Blender/Unreal rebuild, or a paid platform), with free and paid options and licence caveats. Use when someone asks "is there a tool that turns house photos into 3D", "what's the cheapest way to get a 3D tour", "Matterport alternatives", "free virtual tour", or which tool to use for a listing.
metadata:
  tags: [3d-tour, tools, recommendation, real-estate, free, paid, licensing]
---

# Pick the 3D tour tool

Reference: `TOOLS.md` (full free vs paid list) and the decision table in `README.md`.

## Decide
1. Can someone walk through the house with a phone? → **scan it**: Scaniverse (free) first, then Polycam / Luma /
   KIRI (free tiers), Matterport for the classic real-estate tour. Most accurate, nothing invented.
2. Only the listing photos? → **this repo's `photo3d/`** (free, Apple SHARP), or World Labs Marble (free tier, invents more).
   Add `widen-photos-outpaint` for more room to look around.
3. Want full control, a film, or a 360 tour with hotspots? → Blender rebuild (`blender-house-rebuild`) +
   `blender-360-pano-tour`; Unreal (`unreal-house-scene`) to play with it in real time.
4. Already have 360 photos? → Kuula (free tier), Pannellum/Marzipano (free), or `pano-tour/`.

## Always say
- Prices and free tiers change; check before committing.
- Commercial use: Apple SHARP is research-licensed, and Depth Anything V2 Large is non-commercial. A phone scan has no such issue.
- What's real and what's generated (outpainted borders, guessed geometry).
