# Project log

## 2026-12-13 · M1 · Hull and surface

- Built and reopened the scene in Blender 5.3.1 using the [background build](implement.md). Generator assertions passed. The model contains 21 steel courses, four flap pivots and 21,916 ceramic pieces. Of those, 17,116 are on the body and 4,800 on the flaps and hinge covers.
- Inspected the service side, nose, heat shield and [aft hinge detail](images/heat-shield.png). Reduced reflections to preserve the weld pattern and changed the tile spacing by nose band to limit stretching. Rendered frame 1 after reopening at 35% resolution and six samples.
- The skirt was still open at this stage. Next, integrate the aft assembly and check turntable framing and file portability.

## 2026-12-13 · Public documentation

- Adopted English across the repository, including contributor instructions and future embedded scene notes. Checked relative links and scanned the tracked text for non-English labels.
- M1 was pushed and its remote commit matched local HEAD. M2 is the next modeling checkpoint.

## 2026-12-13 · M2 · Aft assembly and scene checks

- Added three linked meshes of each bell size, a fluted skirt, segmented close-out panels and service lines. Added an English scene guide and five cameras. Moved the horizon below the aft flap and widened the underside view after the first crop clipped one nozzle.
- Ran the background build, then [verify.py](src/verify.py) in a fresh Blender 5.3.1 process. It found all four pivots, three bells per size and 21,916 tile pieces. The projected bounds stayed inside the camera with a minimum margin of 5.4% over a full turn. The 241st key closes the motion. No unpacked dependencies were found.
- Inspected all five camera views. The modeling viewport hides the planet and lights. The main render includes them. Removed local directory references from the packed asset and file browser. The restricted test environment could not cache an OS thumbnail, but the scene reopened and rendered successfully.
- Next, validate a clean source build and distribute the original scene and renders from the same revision.
