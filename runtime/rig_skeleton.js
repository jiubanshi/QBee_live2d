/** Rest-space torso, cervical and cranial skinning, plus two-bone arms. */
function smoothstep01(t) {
  const c = Math.max(0, Math.min(1, t));
  return c * c * (3 - 2 * c);
}

const RigSkeleton = {
  createFrame(bodyPivot, neckPivot, headPivot, state, hip, bounce, breath) {
    const radians = Math.PI / 180;
    const bodyRoll = state.BodyAngleZ * radians;
    const headRoll = state.AngleZ * radians;
    const yaw = state.AngleX * radians;
    const pitch = state.AngleY * radians;
    const rotate = (x, y, angle) => [
      x * Math.cos(angle) - y * Math.sin(angle),
      x * Math.sin(angle) + y * Math.cos(angle),
    ];
    const bodyAngleAt = y => bodyRoll *
      (0.25 + 0.75 * smoothstep01((bodyPivot[1] - y) / 180));
    function torso(x, y) {
      const p = rotate(x - bodyPivot[0], y - bodyPivot[1], bodyAngleAt(y));
      const plant = smoothstep01((1000 - y) / 280);
      const lower = y >= bodyPivot[1] ? smoothstep01((980 - y) / 500) : 1;
      const chest = y > 240 && y < 440 ? Math.sin((440 - y) / 200 * Math.PI) : 0;
      return [
        bodyPivot[0] + p[0] * (1 + breath * 0.009 * chest) + hip * lower * plant,
        bodyPivot[1] + p[1] + bounce * plant - breath * 2.2 * chest,
      ];
    }
    const neckWorld = torso(...neckPivot);
    const headBody = torso(...headPivot);
    const headDelta = rotate(headBody[0] - neckWorld[0], headBody[1] - neckWorld[1], headRoll);
    const turn = rotate(Math.sin(yaw) * 16, -Math.sin(pitch) * 11, bodyAngleAt(headPivot[1]));
    const headWorld = [neckWorld[0] + headDelta[0] + turn[0], neckWorld[1] + headDelta[1] + turn[1]];
    const worldRoll = bodyAngleAt(headPivot[1]) + headRoll;
    function head(x, y, parallaxX = 1, parallaxY = parallaxX) {
      const dx = (x - headPivot[0]) * (0.93 + 0.07 * Math.cos(yaw)) +
        Math.sin(yaw) * 19 * (parallaxX - 1);
      const dy = (y - headPivot[1]) * (0.95 + 0.05 * Math.cos(pitch)) -
        Math.sin(pitch) * 14 * (parallaxY - 1);
      const p = rotate(dx, dy, worldRoll);
      return [headWorld[0] + p[0], headWorld[1] + p[1]];
    }
    function neck(x, y) {
      const w = smoothstep01((neckPivot[1] - y) / Math.max(1, neckPivot[1] - headPivot[1]));
      const a = torso(x, y), b = head(x, y);
      return [a[0] + (b[0] - a[0]) * w, a[1] + (b[1] - a[1]) * w];
    }
    function arm(x, y, shoulder, elbow, upperAngle, foreAngle, bendSpan) {
      const s = torso(...shoulder);
      const upper = rotate(x - shoulder[0], y - shoulder[1], upperAngle);
      const e = rotate(elbow[0] - shoulder[0], elbow[1] - shoulder[1], upperAngle);
      const fore = rotate(x - elbow[0], y - elbow[1], upperAngle + foreAngle);
      const w = smoothstep01((y - elbow[1] + bendSpan) / (bendSpan * 2));
      const local = rotate(
        upper[0] + (e[0] + fore[0] - upper[0]) * w,
        upper[1] + (e[1] + fore[1] - upper[1]) * w, bodyAngleAt(shoulder[1]));
      return [s[0] + local[0], s[1] + local[1]];
    }
    return { torso, neck, head, arm, headPivot: headWorld, neckPivot: neckWorld };
  },
};
