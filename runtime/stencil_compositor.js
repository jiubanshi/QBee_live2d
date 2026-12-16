/**
 * runtime/stencil_compositor.js
 *
 * Declarative WebGL2 Stencil Clip-Group & Shader-Pass Constants (MIT License).
 * Replaces opaque numeric stencil IDs and shader mode integers with named constants.
 */

const CLIP_GROUP = Object.freeze({
  NONE: 0,
  EYE_R: 1,
  EYE_L: 2,
  MOUTH: 3,
  NECK: 4,
  FACE: 5,
});

const SHADER_PASS = Object.freeze({
  STANDARD: 0,
  STENCIL_MASK: 1,
  OUTFIT_TINT: 2,
  SHADOW_MULTIPLY: 3,
  PROCEDURAL_BLUSH: 4,
  SLEEP_SEQUENCE: 5,
});

function beginClipWrite(gl, groupRef) {
  gl.enable(gl.STENCIL_TEST);
  gl.stencilFunc(gl.ALWAYS, groupRef, 0xff);
  gl.stencilOp(gl.KEEP, gl.KEEP, gl.REPLACE);
}

function beginClipTest(gl, groupRef) {
  gl.enable(gl.STENCIL_TEST);
  gl.stencilFunc(gl.EQUAL, groupRef, 0xff);
  gl.stencilOp(gl.KEEP, gl.KEEP, gl.KEEP);
}

function endClip(gl) {
  gl.disable(gl.STENCIL_TEST);
}
