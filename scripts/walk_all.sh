#!/bin/zsh
cd "${PROJECT_ROOT:-$PWD}"
blender -b house.blend -P scenes/walk.py -- deck p15,p14 > logs/walk_deck.log 2>&1
blender -b house.blend -P scenes/walk.py -- liv p09,p02,p11 > logs/walk_liv.log 2>&1
HOLD=3.0 DRIFT=0.22 blender -b house.blend -P scenes/walk.py -- tv p05 > logs/walk_tv.log 2>&1
blender -b house.blend -P scenes/walk.py -- bed p01,p16,p06 > logs/walk_bed.log 2>&1
grep -h -E "WALK_DONE|Error" logs/walk_*.log
ls renders/walk | wc -l
