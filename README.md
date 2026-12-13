# Starship V2 in Blender

A full-scale, editable model of the second-generation SpaceX Starship upper stage. The Python generator builds the hull, heat shield, flaps and orbital scene directly in Blender. No add-ons, external assets or network access are required.

![Individual hexagonal heat shield tiles and the starboard aft flap hinge](images/heat-shield.png)

## Build the scene

Use Blender 5.3.1. Run both commands from the repository root. On macOS, replace `blender` with `/Applications/Blender.app/Contents/MacOS/Blender` if it is outside your PATH.

```sh
blender --background --factory-startup --python-exit-code 1 --python src/build.py
blender --background build/Starship-V2.blend --render-frame 1
```

Open `build/Starship-V2.blend`. Press **Space** for a ten-second turntable or **F12** to render the current frame in Cycles. Save hand edits in a separate file before rebuilding.

## Explore the model

- **Hull** — 21 steel courses, circumferential welds, a curved payload door and two segmented raceways.
- **Heat shield** — select a tile band, enter Edit Mode and press **L** over a tile to select its connected geometry.
- **Flaps** — four hinge pivots control the individual flap assemblies. Mirrored pairs share mesh data.

[Sources and assumptions](spec.md) · [Build guide](implement.md) · [Project log](documentation.md)

## Credits and license

This independent visualization is not affiliated with or endorsed by SpaceX. SpaceX and Starship are used to identify the subject. The original code, model and renders are available under the [MIT License](LICENSE). Blender's bundled Studio HDRI is a CC0 asset by Greg Zaal of [Poly Haven](https://polyhaven.com/). Reference photography and trademarks remain the property of their respective owners.
