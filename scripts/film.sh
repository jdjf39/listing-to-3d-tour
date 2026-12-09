#!/bin/zsh
cd "${PROJECT_ROOT:-$PWD}"
run() { for i in 1 2 3 4 5 6; do blender -b house.blend -P scenes/film.py -- $1 > logs/film_$2.log 2>&1; grep -q FILM_DONE logs/film_$2.log && break; sleep 5; done }
run p14,p05,p02 a &
run p11,p01,p06 b &
wait
ls renders/film | wc -l
