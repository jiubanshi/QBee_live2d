/**
 * Uniform cubic B-spline basis weight for knot index i in {0, 1, 2, 3}.
 * Guarantees C2 continuity and local convex-hull stability.
 */
function bsplineBasis3(t, i) {
  const t2 = t * t;
  const t3 = t2 * t;
  if (i === 0) {
    const u = 1 - t;
    return (u * u * u) / 6;
  }
  if (i === 1) return (3 * t3 - 6 * t2 + 4) / 6;
  if (i === 2) return (-3 * t3 + 3 * t2 + 3 * t + 1) / 6;
  return t3 / 6;
}

/**
 * Evaluates a 4x4 control-cage displacement field using Uniform Cubic B-Splines.
 * @param {number} u - Normalized horizontal coordinate [0, 1]
 * @param {number} v - Normalized vertical coordinate [0, 1]
 * @param {Array<[number, number]>} cage - 16-element row-major displacement lattice
 * @returns {[number, number]} Displaced [dx, dy] offset in canvas pixels
 */
function evalBSplineCage2D(u, v, cage) {
  let dx = 0;
  let dy = 0;
  for (let row = 0; row < 4; row++) {
    const wv = bsplineBasis3(v, row);
    for (let col = 0; col < 4; col++) {
      const w = bsplineBasis3(u, col) * wv;
      const pt = cage[row * 4 + col];
      dx += pt[0] * w;
      dy += pt[1] * w;
    }
  }
  return [dx, dy];
}

/**
 * Evaluates a 1D Catmull-Rom interpolating spline through (p1 -> p2)
 * with tangent endpoints p0 and p3. Unlike Bezier curves, the contour
 * passes directly through p1 and p2, making lip/lash shaping intuitive.
 *
 * @param {number} t - Normalized parameter [0, 1]
 * @param {number} p0 - Entry tangent control value
 * @param {number} p1 - Start anchor value
 * @param {number} p2 - End anchor value
 * @param {number} p3 - Exit tangent control value
 * @returns {number} Interpolated scalar offset
 */
function evalCatmullRom1D(t, p0, p1, p2, p3) {
  const t2 = t * t;
  const t3 = t2 * t;
  return 0.5 * (
    (2 * p1) +
    (-p0 + p2) * t +
    (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 +
    (-p0 + 3 * p1 - 3 * p2 + p3) * t3
  );
}
