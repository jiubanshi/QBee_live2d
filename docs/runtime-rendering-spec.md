# Modular WebGL2 2.5D Rigging, Verlet Dynamics & Stencil Compositing Specification

This document describes the modular, MIT-licensed 2.5D rendering and animation runtime located in `runtime/` and bundled into standalone HTML by `scripts/build_preview.py`.

## 1. Runtime Module Layout (`runtime/`)

Instead of embedding monolithic math and physics code inside a build script, the core engine is split into four focused, readable JavaScript modules:

| Module | Responsibility | 
| ----- | ----- | 
| `runtime/math_deformers.js` | **Uniform Cubic B-Spline 2D Cage (`evalBSplineCage2D`)** & **Catmull-Rom 1D Spine (`evalCatmullRom1D`)** | 
| `runtime/verlet_physics.js` | **Position-Based Verlet Strand Solver (`VerletStrand`)** for hair, ribbons, tails, skirts, and eye highlights | 
| `runtime/rig_skeleton.js` | **Hierarchical 2D Bone & Smoothstep Skinning (`RigSkeleton`)** for Torso → Neck → Cranium kinematics | 
| `runtime/stencil_compositor.js` | **Declarative Clip Groups (`CLIP_GROUP`) & Shader Passes (`SHADER_PASS`)** for hardware stencil masking | 

## 2. Parametric Deformation Primitives

### 2.1 Uniform Cubic B-Spline 2D Cage (`evalBSplineCage2D`)

Facial cheek/jaw volumetric deformation uses a 4×4 control cage evaluated with **Uniform Cubic B-Spline basis functions** ($N_0 \dots N_3$), providing $C^2$ continuity and local convex-hull stability without Bernstein Bézier polynomials.

### 2.2 Catmull-Rom 1D Spine Curve (`evalCatmullRom1D`)

Eyelash arches and eyebrow contours are interpolated using a **1D Catmull-Rom spline**, where the curve passes directly through the interior anchor points $(p_1, p_2)$ rather than pulling toward off-curve Bézier handles.

## 3. Position-Based Verlet Secondary Dynamics (`VerletStrand`)

Secondary motion for hair, ribbons, ahoge, skirts, and specular eye highlights is simulated using **discrete Verlet particle chains**:

* Each node stores `(x, prevX, mass, gain, drag, stiffness, scale)`.

* Velocity is derived implicitly from `(x - prevX) * (1 - drag)`, yielding unconditional numerical stability without angular ODE tuning.

## 4. Hierarchical Smoothstep Skinning (`RigSkeleton`)

1. **`RigSkeleton.evalTorsoPoint`**: Applies upper/lower torso sway, hip shift, vertical bounce, and chest breathing.

2. **`RigSkeleton.evalNeckPoint`**: Blends head Euler offsets across the cervical band using a continuous `smoothstep01` curve.

3. **`RigSkeleton.evalCraniumPoint`**: Applies cranial foreshortening, roll, and per-layer parallax around `craniumAnchor`.

## 5. Declarative Stencil Clip Groups (`CLIP_GROUP` & `SHADER_PASS`)

All WebGL2 stencil passes use named constants instead of raw integers:

* `CLIP_GROUP.EYE_R` (`1`), `CLIP_GROUP.EYE_L` (`2`): Sclera masks iris, highlights, and starry overlays.

* `CLIP_GROUP.MOUTH` (`3`): Oral cavity masks tongue and teeth.

* `CLIP_GROUP.NECK` (`4`): `body_inner` masks `neck_shadow`.

* `CLIP_GROUP.FACE` (`5`): `face_base` masks the fringe shadow pass (`SHADER_PASS.SHADOW_MULTIPLY`).