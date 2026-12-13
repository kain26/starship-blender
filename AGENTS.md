# Starship Blender contributor guide

Start with the [runbook](implement.md) and [project log](documentation.md). Check the branch, local changes and remote state. Use the [specification](spec.md) and [milestones](plans.md) to identify the first unfinished task. Update affected acceptance criteria when the scope changes.

- Use English for every repository file, code comment, scene label, embedded note, preview caption, commit message and release.
- Run the generator with Blender's Python. One unit is one meter. The ship points along +Z, with its skirt at Z = 0, heat shield facing −Y and service side facing +Y.
- Build with `blender -b --factory-startup --python-exit-code 1 -P src/build.py`. Reopen the saved file in a fresh process. Inspect a full view and a close-up of the affected area. Preserve hand-edited files.
- Distinguish published specifications, photographic estimates and artistic choices. Record each meaningful update in documentation.md with the change, checks actually run, limits and next step. Keep private conversation, credentials, personal paths and machine settings out of the repository.
- Commit and push each verified milestone to the authorized branch. Inspect the staged diff and effective author and committer identities first. Preserve unrelated edits. Compare local HEAD with the live remote branch after each push. Avoid force pushes.
- Track source, documentation and selected previews. Distribute the generated scene through GitHub Releases. Exclude installers, caches, reference photos, third-party models and backups.

Before publishing, run `blender -b build/Starship-V2.blend --python-exit-code 1 -P src/verify.py`. Keep the saved scene portable and check the release asset for machine-specific file paths.
