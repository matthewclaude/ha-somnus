# Releasing

1. Bump `"version"` in `custom_components/somnus/manifest.json` (for example
   `0.1.3`), and in `CHANGELOG.md` move the Unreleased entries into a
   `## [0.1.3] - YYYY-MM-DD` section.
2. Commit and push to `main`.
3. Save that version's CHANGELOG section to a file (for example
   `/tmp/notes.md`) and publish the release:

   ```sh
   gh release create v0.1.3 --title "v0.1.3" --notes-file /tmp/notes.md
   ```

The **Release** workflow (`.github/workflows/release.yml`) then checks that
the tag, without its leading `v`, equals the manifest version (it fails if
not), builds `somnus.zip` from the contents of `custom_components/somnus`, and
attaches it to the release. HACS installs that zip (`zip_release` in
`hacs.json`).
