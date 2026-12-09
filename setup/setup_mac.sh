#!/bin/zsh
# One-time setup on a Mac (Apple Silicon). Run from the repo root:   zsh setup/setup_mac.sh [--with-sdxl]
# Installs: Homebrew tools (Blender, ffmpeg, uv, node), a Python env with Apple SHARP + everything the scripts need,
# the viewer packages (three.js + Spark), the video recorder (puppeteer-core), and the free Poly Haven assets.
# Unreal Engine is NOT installed here: get it free from the Epic Games Launcher (we used UE 5.8), see unreal/README.md.
set -e
cd ${0:A:h}/..
command -v brew >/dev/null || { echo "Install Homebrew first: https://brew.sh"; exit 1; }
brew list --cask blender >/dev/null 2>&1 || brew install --cask blender
for p in ffmpeg uv node git; do brew list $p >/dev/null 2>&1 || brew install $p; done

# Python env (3.13) with SHARP (Apple, research licence: read tools/ml-sharp/LICENSE_MODEL before any commercial use)
mkdir -p tools
[ -d tools/ml-sharp ] || git clone --depth 1 https://github.com/apple/ml-sharp.git tools/ml-sharp
[ -d .venv ] || uv venv -p 3.13 .venv
uv pip install -p .venv -e tools/ml-sharp
uv pip install -p .venv -r setup/requirements.txt
if [[ "$1" == "--with-sdxl" ]]; then uv pip install -p .venv -r setup/requirements-sdxl.txt; fi

# viewer + recorder packages
(cd photo3d/viewer && npm install --silent)
(cd photo3d/video && npm install --silent)

# free CC0 textures/HDRI/models used by the Blender scenes
.venv/bin/python scripts/fetch_polyhaven.py
.venv/bin/python scripts/make_textures.py

mkdir -p photos renders logs out splat check depth
echo
echo "Done. Blender: $(blender --version 2>/dev/null | head -1)"
echo "Next: put the listing photos in photos/ (p01.jpg, p02.jpg ...) and follow README.md"
echo "Tip: Blender must run outside any sandbox and with at most 2 renders at once (Metal kernel cache, memory)."
