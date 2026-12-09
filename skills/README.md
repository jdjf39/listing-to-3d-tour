# Skills (Claude Code)

Each folder is a skill: a `SKILL.md` with a name, a description (when to use it) and tags in `metadata.tags`.

| Skill | Tags | Use it for |
|---|---|---|
| `listing-photos-to-3d-tour` | 3d-tour, gaussian-splatting, real-estate, free, **main** | listing photos → walkable 3D tour |
| `widen-photos-outpaint` | outpainting, preprocessing | wider photos so the tour can look around without black |
| `solve-photo-cameras` | camera-calibration, photogrammetry | where each photo was taken (lens, position, direction) |
| `blender-house-rebuild` | blender, archviz, golden-hour | the full 3D house in Blender |
| `blender-360-pano-tour` | 360-tour, panorama, hotspots | 360° tour rendered from the Blender house |
| `tour-video-export` | video, ffmpeg | the 3D tour as a finished video |
| `unreal-house-scene` | unreal-engine, real-time | the house in Unreal Engine 5 |
| `pick-3d-tour-tool` | tools, free, paid, licensing | which tool or path to use, free vs paid |

Install (all of them, for every project):
```bash
mkdir -p ~/.claude/skills && cp -R skills/*/ ~/.claude/skills/
```
or only inside this repo: `mkdir -p .claude/skills && cp -R skills/*/ .claude/skills/`.
The skills assume you run commands from the repo root.
