# Starship V2 in Blender

A full-scale, editable reconstruction of the second-generation SpaceX Starship upper stage. The scene includes a 52-meter ship, a ten-second turntable and a procedural Earth horizon.

[**Download the Blender scene**](https://github.com/kain26/starship-blender/releases/latest/download/Starship-V2.blend) · [Full-resolution images and checksums](https://github.com/kain26/starship-blender/releases/latest) · [Sources and assumptions](spec.md)

![Starship V2 seen from the aft quarter over the curved blue horizon of Earth](images/orbit.jpg)

## Explore the scene

Open **Starship-V2.blend** in Blender 5.3.1. Press **Space** to rotate the ship or **F12** to render the current frame. The main illustration uses frame 1. The viewport hides the Earth and lights so you can work on the vehicle in isolation.

| Camera | What to look for |
| --- | --- |
| 01 · Earthrise | Full vehicle, atmospheric limb and procedural clouds |
| 02 · Engine bay | Three large vacuum bells around three smaller sea-level bells |
| 03 · Nose | Swept forward flaps and the changing tile pattern on the curved nose |
| 04 · Service side | Payload door, segmented raceways, external fittings and weld seams |
| 05 · Heat shield | Windward coverage and the outline of all four flaps |
| 06 · Aft hinge | Beveled tiles, hinge joints and the tapered flap edge |

For a studio view, select a detail camera and disable the **EARTH** collection for rendering. To edit a single tile, select its band, enter Edit Mode and press **L** with the pointer over the tile. Mirrored flaps and bells of the same size share mesh data. Make a single-user copy before changing just one of them.

| Engine bay | Forward flaps | Aft hinge |
| :---: | :---: | :---: |
| [![Six engine bells and the ribbed skirt](images/engines.jpg)](images/engines.jpg) | [![Stainless nose and swept flaps](images/nose.jpg)](images/nose.jpg) | [![Hexagonal tiles and a hinge joint](images/tiles.jpg)](images/tiles.jpg) |

## Rebuild from source

The generator uses Blender's bundled Python, NumPy, Cycles and Studio HDRI. No add-ons or network access are required. Run these commands from the repository root. On macOS, replace `blender` with `/Applications/Blender.app/Contents/MacOS/Blender` if it is outside your PATH.

```sh
blender -b --factory-startup --python-exit-code 1 -P src/build.py
blender -b build/Starship-V2.blend --python-exit-code 1 -P src/verify.py
blender -b build/Starship-V2.blend --python-exit-code 1 -P src/render.py
```

The first command writes the scene to `build/`. The second checks dimensions, parts, embedded assets and framing across all 240 frames. The last renders a 3840 × 2400 orbital view and three 1920 × 1200 details in PNG and JPEG. Save manual edits under a different name before rebuilding.

## Scope and credits

The model uses published dimensions and photographic estimates. It represents the upper stage only. The 21,916 ceramic pieces include cropped tiles and mirrored geometry. This count describes the model. Flight physics, internal systems and the Super Heavy booster are outside its scope.

This independent visualization is not affiliated with or endorsed by SpaceX. The original code, model and renders are available under the [MIT License](LICENSE). Blender's bundled Studio HDRI is a CC0 asset by Greg Zaal of [Poly Haven](https://polyhaven.com/). Reference photography and trademarks belong to their respective owners.

[Contributor guide](AGENTS.md) · [Build and handoff](implement.md) · [Milestones](plans.md) · [Project log](documentation.md)
