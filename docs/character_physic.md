# Character Asset Decomposition, Alpha Extraction & Rig Manifest Specification

**Workflow Order:** Layer Contract (`character*.md`) → §1 Canonical Master Sheet → §3 Band-by-Band Isolation → §4 Python Extraction & Manifest Emission (`scripts/process_*_rig.py`).

The layer inventory is never hardcoded in this specification; `N` is derived solely from the active character's `character*.md` contract (`N = max(zIndex) + 1`).

---

## 1. Canonical Master Reference Sheet

Every character pipeline begins by locking a single **frontal neutral master image** (`864 × 1152`, `3:4` aspect ratio):
- **Pose**: Symmetrical frontal A-pose or relaxed standing posture with arms separated from the torso silhouette so sleeves do not fuse with the bodice or skirt.
- **Expression & Lighting**: Neutral expression (open eyes, forward gaze, closed relaxed mouth) rendered in flat, even anime cel-shading with crisp dark-indigo or charcoal lineart.
- **Alpha Requirement**: Native lossless 8-bit **RGBA PNG** with true exterior transparency (`alpha = 0`). Avoid opaque `#FFFFFF` or `#00FF00` backgrounds whenever possible; JPEG 4:2:0 chroma subsampling introduces dark-olive ringing artifacts along dark lineart that degrade edge quality during keying. Reserve `#00FF00` chroma green strictly as a fallback (§3.2) for image backends incapable of native alpha output, and never use white backgrounds.

---

## 2. Layer Hierarchy Contract (`character*.md`)

All part identifiers, semantic groups, tessellation densities (`meshCols × meshRows`), `zIndex` slots, and derived part counts `N` live exclusively in the character's contract file (`character0.md`, `character_pink_demon.md`, `character_blue_rose.md`).

**Adding or swapping a character requires replacing only its contract file and asset directory—never modifying the rendering engine.**

Extraction and runtime binding enforce four structural invariants:
1. **Contiguous Slot Allocation**: `zIndex` spans `0..N-1` with strictly one part per slot (no gaps, no duplicates).
2. **Row Self-Consistency**: Each table row's `zIndex` interval length equals both its part count and its mesh-dimension count.
3. **Immutable Band Ordering**: The 10 depth bands (defined in `character*.md` §2) are traversed deepest-first during generation and compositing.
4. **Asymmetry Guard (`†`)**: Parts tagged `†` are unilateral or asymmetric; mirror twins must never be generated or written to `parts/`.

---

## 3. Pixel-Locked Layer Isolation Strategy

1. **Reference-Locked Generation**: Pass the canonical master sheet as the visual anchor for every depth band (deepest-first). Unmarked `L/R` pairs are generated together in a single pass to guarantee consistent line weight and shading; `†` parts are generated once in place.
2. **Generous Under-Paint Margins**:
   - `body_inner`: Extend the neck column `+24 px` above the jawline so extreme head tilts never expose background gaps.
   - `face_base`: Synthesize clean skin tone behind bangs, ocular sockets, brows, and mouth.
   - `back_hair`: Fill continuously behind the cervical and shoulder silhouettes.

### 3.1 Primary Prompt Constraint (Native RGBA + Full-Canvas Lock)
Append both constraint blocks verbatim to every generation prompt:

```text
Output: a PNG with a completely transparent background and a true alpha channel.
Everything outside the requested part must be fully transparent (alpha 0).
No checkerboard grid pattern, no solid white, black, grey or green background,
no drop shadow, no ground shadow, no frame or border.

Canvas lock: preserve 100% of the exact full-canvas 3:4 framing of the reference image
(864x1152), with the same pixel coordinates, scale and empty margins.
Do not crop, zoom, resize, rotate or recenter the part; it must sit exactly where it sits
in the reference so it can be stacked back onto the master sheet without moving.
```

**Pre-Rigging Quality Gates**:
1. **True PNG Signature & Alpha**: Verify the file begins with the PNG magic header (rejecting misnamed JPEG `FF D8 FF` streams) and contains zeroed exterior alpha (`alpha == 0`).
2. **No Baked Checkerboard**: Reject any opaque image containing a painted grey/white editor grid.
3. **Spatial Alignment**: Downscale higher-resolution `3:4` outputs to `864 × 1152` and verify that part alpha bounding boxes align within `1–2 px` of the master reference.

### 3.2 Fallback Chroma-Key Mode (`#00FF00`)
If an image backend outputs opaque RGB frames, replace the transparency block with a uniform `#00FF00` background instruction while retaining the canvas-lock block. Do not use green chroma-keying on characters with green hair or green garments.

---

## 4. Deterministic Python Extraction Pipeline (`scripts/process_*_rig.py`)

Each character's slicing script (`process_rig.py`, `process_silver_crown_rig.py`, `process_blue_rose_rig.py`, `process_cyber_diva_rig.py`) uses **Python 3 + NumPy + Pillow** to execute a reproducible extraction pass:

1. **Alpha Validation & Keying**: Native RGBA sheets pass through without re-keying; opaque chroma-green fallback sheets undergo spill-suppressed green-screen extraction.
2. **Canonical Coordinate Alignment**: Aligns sub-sheets to the `864 × 1152` reference frame.
3. **Ocular & Oral Sub-Layer Segmentation**: Separates sclera, iris, dual specular highlights, upper/lower lashes, eyelid crease, closed lids, mouth cavity, teeth, tongue, and lip contours.
4. **Padded Tight-Bounds Cropping**: Crops each layer to its minimal non-zero alpha bounding box with an `8 px` transparent margin (`pad = 8`) to prevent bilinear texture-sampling bleed at quad edges.
5. **Asset & Manifest Emission**: Writes cropped RGBA sprites to `assets/<char_dir>/parts/<id>.png` and emits `assets/<char_dir>/rig.json` containing `canvasWidth`, `canvasHeight`, `partCount`, kinematic `anchors` (`bodyPivot`, `neckPivot`, `headPivot`), `parts` (`id`, `group`, `zIndex`, `meshCols`, `meshRows`, `bounds`, `pivot`, `src`), and `waveArms`.
6. **Expression Augmentation (`scripts/add_expression_layers.py`)**: Appends `shy_blush`, `sleep_zzz`, and bone-bound `skirt_press_fx` layers across all character models.
7. **Contract Verification**: Validates that `parts` covers `0..N-1` contiguously and that no prohibited mirror twins exist for `†`-marked entries.
