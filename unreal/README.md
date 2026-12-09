# unreal: the house in Unreal Engine 5 (to play with and fine-tune)

Tested with **UE 5.8** on an Apple Silicon Mac. Unreal is free: install the Epic Games Launcher, then Unreal Engine.

## 1. Export from Blender
```bash
python3 scripts/make_textures.py                       # colour-matched textures + sky (once)
blender -b house.blend -P scripts/export_ue.py         # -> out/unreal/den.glb + out/unreal/scene.json (cameras, lights, sun)
```

## 2. Make a project
Create a blank project (e.g. `unreal/Den/Den.uproject`) with these plugins enabled:
`PythonScriptPlugin`, `EditorScriptingUtilities`, `SequencerScripting`, `MovieRenderPipeline`.

## 3. Import, set up, render (all headless)
```bash
UE="/Users/Shared/Epic Games/UE_5.8/Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor"
P="$PWD/unreal/Den/Den.uproject"
"$UE" "$P" -ExecutePythonScript="$PWD/unreal/py/hello.py" -unattended -nosplash -nopause     # checks the Python API
"$UE" "$P" -ExecutePythonScript="$PWD/unreal/py/import_house.py" -unattended -nosplash -nopause
"$UE" "$P" -ExecutePythonScript="$PWD/unreal/py/setup_scene.py" -unattended -nosplash -nopause
"$UE" "$P" -ExecCmds="py $PWD/unreal/py/render.py" -nosplash -nopause                          # Movie Render Queue
cat unreal/py_log.txt
```
- `import_house.py`: imports the glb, spawns every mesh into `/Game/Den/DenMap`.
- `setup_scene.py`: sun, sky, fill lights, cameras from the solved listing-photo cameras, a level sequence.
  Light levels live in `py/light_cfg.json` (`sun, point, fill, can, exp_in, exp_out, fstop`).
- `render.py`: reads `py/job.json` (copy `py/job.example.json`) and renders it with Movie Render Queue. Example job:
  `{"seq": "DenFilm", "out": "unreal/out/film", "w": 1600, "h": 900, "pt": true, "spatial": 36, "warm": 2, "aa_none": true}`
  (`pt` = path tracer; `spatial` = samples per pixel).
- Set `PROJECT_ROOT` to the repo folder if you launch Unreal from elsewhere (`py/common.py` reads it).

Then open the project in the editor and fine-tune by hand: materials, Lumen vs path tracer, the sequence cameras.
