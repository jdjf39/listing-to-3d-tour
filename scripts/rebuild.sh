#!/bin/zsh
cd "${PROJECT_ROOT:-$PWD}"
blender -b -P scenes/house.py > logs/r_house.log 2>&1 && grep -q SAVED logs/r_house.log || { echo HOUSE_FAIL; exit 1; }
blender -b house.blend -P scenes/hero.py > logs/r_hero.log 2>&1 && grep -q HERO_SAVED logs/r_hero.log || { echo HERO_FAIL; exit 1; }
SUN_EL=16 SUN_AZ=-25 SUN=12 SUN_K=3000 AREA=520 WORLD=0.45 WORLD_CAM=0.55 blender -b hero.blend -P scenes/course.py > logs/r_course.log 2>&1 && grep -q COURSE_SAVED logs/r_course.log || { echo COURSE_FAIL; exit 1; }
blender -b course.blend -P scenes/remodel.py > logs/r_remodel.log 2>&1 && grep -q REMODEL_SAVED logs/r_remodel.log || { echo REMODEL_FAIL; exit 1; }
blender -b course2.blend -P scenes/coursecam.py -- ext,deck,liv,bed,kit,sofa still 540 128 > logs/r_still.log 2>&1
for n in ext deck liv bed kit sofa; do .venv/bin/python scripts/grade.py renders/course/still_$n.png renders/course/g_$n.jpg; done
.venv/bin/python - <<'PY'
from PIL import Image
ns=['ext','deck','liv','bed','kit','sofa']
ims=[Image.open(f'renders/course/g_{n}.jpg').convert('RGB') for n in ns]
w,h=ims[0].size; c=Image.new('RGB',(w*6+25,h),'white')
for i,im in enumerate(ims): c.paste(im,(i*(w+5),0))
c.save('out/fix-test-stills.jpg', quality=90)
PY
echo REBUILD_DONE
