#!/bin/zsh
cd "${PROJECT_ROOT:-$PWD}"
for i in 1 2 3 4 5; do blender -b course2.blend -P scenes/coursecam.py -- ext,liv,kit,sofa,bed,deck film 720 64 > logs/course_film.log 2>&1; grep -q COURSECAM_DONE logs/course_film.log && break; sleep 5; done
mkdir -p renders/course/g
for f in renders/course/{ext,liv,kit,sofa,bed,deck}_*.png; do b=$(basename $f .png); [ -f renders/course/g/$b.jpg ] || .venv/bin/python scripts/grade.py $f renders/course/g/$b.jpg; done
in=""; for s in ext liv kit sofa bed deck; do in="$in -framerate 24 -i renders/course/g/${s}_%04d.jpg"; done
ffmpeg -y -loglevel error ${=in} -filter_complex "[0][1]xfade=transition=fade:duration=0.35:offset=2.15[a];[a][2]xfade=transition=fade:duration=0.35:offset=4.3[b];[b][3]xfade=transition=fade:duration=0.35:offset=6.45[c];[c][4]xfade=transition=fade:duration=0.35:offset=8.6[d];[d][5]xfade=transition=fade:duration=0.35:offset=10.75,scale=1080:1920:flags=lanczos,fade=t=in:d=0.4,fade=t=out:st=12.65:d=0.5,format=yuv420p[v]" -map "[v]" -an -c:v libx264 -crf 15 -preset slow out/den-on-daniels-3d-golden-hour.mp4
echo FILM_DONE
