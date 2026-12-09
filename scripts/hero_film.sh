#!/bin/zsh
cd "${PROJECT_ROOT:-$PWD}"
for i in 1 2 3 4; do blender -b hero.blend -P scenes/herocam.py -- ext,liv,bed,kit,deck,sofa film 1080 64 > logs/hero_film.log 2>&1; grep -q HEROCAM_DONE logs/hero_film.log && break; sleep 5; done
ls renders/hero | grep -c "_00"
