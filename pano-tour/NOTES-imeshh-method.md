# How to Make a 360 Tour in Blender (iMeshh): frame-by-frame notes

Watched from 40 frame sheets (one frame every 4 s, the whole 23.5 min), not the transcript.

## What the product is
- A web 360 tour: the client drags to look around a room, clicks dots on the floor to jump to the next spot, and a floor-plan minimap (bottom right) shows where they are standing.
- Example 1: a kitchen/diner with 5 spots. Example 2: a big AKW showroom with dozens of spots across 2 floors.
- Upsell: a "configurator" panel that swaps finishes live (island colour, main cabinet colour, worktop, floor). This is what he means by "charge more".

## Blender camera setup
- Camera type **Panoramic**, panorama type **Equirectangular**.
- Latitude -90 to 90, longitude -180 to 180 (full sphere). Shift 0. Clip start 0.1 m.
- Resolution **6000 x 3000** (always 2:1), 100 %.
- One camera per standing spot, all at eye height, duplicated and moved around in top orthographic view over the floor plan. Spots: middle of each zone, about 1.5 to 2.5 m apart, and in doorways so the jump between rooms feels natural.
- Cameras kept in their own "Cameras" collection, named by spot (Hero, Hero.001 ...).
- Checks each spot with a rendered viewport through the camera; the preview looks warped, which is normal for an equirectangular image.
- Moves cameras away from walls and furniture so nothing is right in the lens (a camera too close to a wall gives a huge, blurry wall in the tour).

## Variants (the configurator)
- Scene is split into collections by swappable part: Feature colour (island), Main colour (wall cabinets), Worktop colour, Floor, plus an "ALWAYS" collection.
- Renders the full base panorama once per spot.
- For each finish option, renders ONLY the changed part: every other collection set to **Holdout**, Film **Transparent** on, output **PNG RGBA 16-bit**, and uses a **render region** to crop to the part, so it renders in a fraction of the time.
- Reflections and shadows still come out right, because the hidden parts still exist in the scene; they are just cut out of the image.
- Layers those transparent PNGs over the base in Photoshop to check they line up. The web platform then stacks them live when the client clicks a colour.
- Worktop variant: changes the base colour in the material, re-renders just that layer.

## Platform side (his iMeshh web app)
- Upload the base panorama per scene, set the starting view direction, and add hotspots (target scene, label).
- Upload the floor plan, drop a marker for each scene.
- Configure tab: category (Feature colour ...), options with a swatch and the layer image for each scene, plus price and product info per option.
- A matrix grid shows which option layers exist for which scene.
- Branding: logo, colours. Share as a link or embed.

## How it applies to Den on Daniels
- The house is already fully modelled and lit (golden hour). Add panoramic cameras at about 1.6 m eye height:
  living room centre, kitchen by the island, bedroom foot of the bed, deck, and maybe the entry/front.
- Render each one at 6000 x 3000 (or 4096 x 2048 for a lighter first test).
- Build a simple local viewer (drag to look, dots to jump rooms, small floor plan) to preview it, no outside platform needed.
- Configurator is optional for an Airbnb. A "day / golden hour" switch is the natural version for a listing.
