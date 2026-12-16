# Contributing to Jiu Live2D Studio

Jiu Live2D Studio is licensed under the **MIT License** (`LICENSE`). Contributions to the rendering runtime, asset scripts, documentation, and character packs are welcome.

## Project Structure
- `runtime/` — Modular WebGL2 math, Verlet physics, 2D skeleton skinning, and stencil compositing modules (plain ES6+ JS, zero external dependencies).
- `scripts/` — Python 3 asset extraction and single-file HTML bundling scripts (`build_preview.py`, `process_*_rig.py`).
- `assets/` — Character `rig.json` manifests and `parts/*.png` sprite layers.
- `docs/` — Architecture and asset pipeline specifications.
- `dist/` — Built offline HTML previews.

## Local Development & Verification
1. Edit any module under `runtime/` and verify JS syntax:
   ```bash
   for f in runtime/*.js; do node --check "$f"; done
   ```
2. Rebuild the standalone HTML previews:
   ```bash
   python3 scripts/build_preview.py --char all
   ```
3. Open `index.html` or `dist/pink_demon_rig_preview.html` in any WebGL2-enabled browser.
