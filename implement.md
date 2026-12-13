# Build and handoff runbook

## Resume work

Read the [scope](spec.md), [milestones](plans.md) and [last recorded checks](documentation.md). Inspect `git status -sb`, `git log -3 --oneline` and `git remote -v`. Preserve local edits. Follow the maintainer's Git settings and use fast-forward-only synchronization when behind.

## Rebuild and inspect

Use the Blender 5.3.1 executable from the repository root. The [README](README.md) gives the macOS path. Run the generator in a separate background process to keep interactive work safe. Back up manual edits outside the generated directory.

```sh
blender -b --factory-startup --python-exit-code 1 -P src/build.py
blender -b build/Starship-V2.blend -f 1
```

Fixed seeds control procedural variation. Compare geometry, object grouping and composition across platforms. Renderers and denoisers can produce small pixel differences.

## Ship each verified change

1. Update the project log with evidence, outstanding limitations and a concrete next step. Check the staged files and run `git diff --cached --check`.
2. Confirm `git var GIT_AUTHOR_IDENT` and `git var GIT_COMMITTER_IDENT` before committing. Follow the local machine's identity and GitHub routing instructions.
3. Push the authorized branch. Compare `git rev-parse HEAD` with the first field of `git ls-remote origin refs/heads/main`. Record any unresolved failure and the recovery point. Use `git log --oneline -- documentation.md` to trace milestones.

## Verify a saved scene

```sh
blender -b build/Starship-V2.blend --python-exit-code 1 -P src/verify.py
```

The check reads the saved geometry, finds the six bells and four hinge pivots, verifies the packed reflection map and checks camera clearance throughout the turntable. The last key at frame 241 closes the loop and stays outside the playback range. Camera clearance uses the projected corners of part bounds. Inspect the final frames for shading and overlaps separately.

## Render and release

Run `blender -b build/Starship-V2.blend --python-exit-code 1 -P src/render.py` from the repository root. The script switches cameras in memory, renders the three close-ups against a plain background, restores the orbital setting and renders frame 1. It does not resave the scene.

Inspect the four images, including the selected JPEGs under `images/`. Check render metadata for local file paths. Blender can include the active filename by default, so the generator disables that metadata field. Only publish the verified blend, the four PNGs and their SHA-256 manifest as release assets. Confirm the tag target, download the published assets and compare checksums before marking a release verified.
