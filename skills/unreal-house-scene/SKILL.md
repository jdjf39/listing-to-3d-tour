---
name: unreal-house-scene
description: Move the Blender house into Unreal Engine 5 headlessly (glb export, Python import, lights and cameras from the solved photo cameras, level sequence, Movie Render Queue path-traced film) so it can be explored and fine-tuned in real time. Use when someone wants "the house in Unreal", "a real-time version", "play with it in a game engine", "path-traced Unreal render", or to tweak lighting interactively.
metadata:
  tags: [unreal-engine, ue5, real-time, archviz, python, movie-render-queue]
---

# The house in Unreal Engine 5

Guide: `unreal/README.md`. Tested on UE 5.8 (Mac).

## Steps
1. `python3 scripts/make_textures.py`, then `blender -b house.blend -P scripts/export_ue.py` → `out/unreal/den.glb` + `scene.json`.
2. Blank UE project with Python, Editor Scripting, Sequencer Scripting and Movie Render Pipeline plugins.
3. Headless: `hello.py` (API check) → `import_house.py` → `setup_scene.py` → `render.py` (needs `py/job.json`).
4. Open the project in the editor to fine-tune: lights in `py/light_cfg.json`, Lumen vs path tracer, cameras in the sequence.

## Rules
- Read `unreal/py_log.txt` after each step: the scripts log there (`RENDER_FINISHED True` = done).
- Path tracer for the final film (`"pt": true`, `spatial` 32–64); Lumen to explore interactively.
- Compare against the photos with the same solved cameras the Blender version uses.
