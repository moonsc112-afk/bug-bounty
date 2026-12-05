# macOS .pkg static extraction

Use when a target ships a macOS `.pkg` and the deliverable is `app.asar`, a
bundle, or an installer script, and you must not run the installer. The same
procedure works on Windows and Linux if full `7z` is installed.

## Format

- A `.pkg` is a XAR archive, not a zip. `7z l` and `7z x` handle XAR.
- A package commonly contains `Distribution`, `Resources`, `Scripts`, and
  `Payload`.
- `Scripts` is often a gzipped cpio archive, not a directory. Skip it unless you
  are auditing preinstall/postinstall behavior.
- `Payload` can be a gzipped cpio or a nested XAR. Run `file <payload>` before
  choosing the next step.

## Procedure

1. Hash the package: `sha256sum <name>.pkg`. Record the size and hash.
2. Inventory: `7z l <name>.pkg`.
3. Extract the outer archive: `7z x <name>.pkg -o<pkg-dir>`.
4. If `file <pkg-dir>/Payload` says XAR, extract it as another package:
   `7z x <pkg-dir>/Payload -o<nested-dir>`, then inspect the nested `Payload`
   and repeat until the leaf is a gzip cpio.
5. Extract the leaf payload:
   `7z x <leaf-payload> -o<app-dir>`.
   If `7z` does not unpack it, use
   `gunzip -c <leaf-payload> | (cd <app-dir> && cpio -idmv)`.
6. Locate the application bundle:
   `find <app-dir> -path '*Contents/Resources/app.asar'`.
7. Unpack the asar:
   `npx --yes @electron/asar extract app.asar app`.
8. Hash the `.pkg`, `app.asar`, and the main JS bundle. Record the exact paths.

## Budget and cleanup

A 300 MB package can expand to roughly 2.5 GB while you walk nested XAR and
cpio layers. Keep the original `.pkg`, the extracted `.app`, `app.asar`, and the
asar output; delete the intermediate XAR/cpio directories after the hashes are
recorded.

## Pitfalls

- Do not look for a `.zip` or a `.dmg` inside the `.pkg`; the layers are XAR and
  cpio.
- Do not treat `Scripts` as the payload. It is the installer script archive.
- Do not run `installer`, `pkgutil`, or the app. This is a static extraction.
- A missing `.js.map` in the bundle is not an extraction failure; the map may
  never have shipped.
