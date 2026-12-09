# pano-tour: 360° tour from the Blender house

The iMeshh method (notes in `NOTES-imeshh-method.md`): one panoramic camera per standing spot, rendered as a 2:1
equirectangular image, then a web viewer where you drag to look, click dots on the floor to walk, and see a minimap.

## Render the panoramas
Edit `SPOTS` at the top of `scenes/pano.py`: `name: (x, y, eye z, facing yaw°, exposure, outdoors?)`, in metres in the
Blender world. Put spots in the middle of each zone and in doorways, at least ~1 m from walls and furniture.
```bash
caffeinate -i blender -b course2.blend -P scenes/pano.py -- liv,kit,bed 1024 24 _test   # ~25 s each: check placement
caffeinate -i blender -b course2.blend -P scenes/pano.py -- liv,kit,bed,deck,front 8192 64 _8k   # ~10-12 min each on an M-series Mac
mkdir -p pano-tour/pano && for n in liv kit bed deck front; do cp renders/pano/${n}_8k.jpg pano-tour/pano/$n.jpg; done
python3 -m http.server 5240 -d pano-tour      # http://localhost:5240
```
4096 wide is OK for a quick look; 8192 is what makes it sharp when you zoom (1024 looks blurry).

## Configure the viewer (`index.html`)
- `SPOTS`: same positions + `floor` height per spot (the hotspot circles sit on that floor).
- `LINKS`: which spots you can walk to from each spot.
- `VIA`: put a hotspot in a doorway when a straight line to the next spot would cross a wall: `'liv>deck': [x, y, floor]`.
- `ORDER`: order of the room buttons.
Direction convention: the panorama centre faces the spot's yaw; a hotspot's angle = world azimuth − spot yaw.
Images larger than the GPU's max texture size are downscaled automatically.
