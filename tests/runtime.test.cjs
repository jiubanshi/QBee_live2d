const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const root = path.resolve(__dirname, '..');
const source = ['rig_skeleton.js', 'verlet_physics.js', 'character_motion.js']
  .map(f => fs.readFileSync(path.join(root, 'runtime', f), 'utf8')).join('\n');
const api = vm.runInNewContext(source + '\n({ RigSkeleton, VerletStrand, BlinkController, motionBlend });');
const { RigSkeleton, VerletStrand, BlinkController, motionBlend } = api;
const close = (a, b, eps = 1e-7) => assert.ok(Math.abs(a - b) < eps, `${a} differs from ${b}`);
const closePoint = (a, b) => a.forEach((v, i) => close(v, b[i]));

for (const folder of ['model', 'silver_crown_model', 'blue_rose_model', 'cyber_diva_model']) {
  const rig = JSON.parse(fs.readFileSync(path.join(root, 'assets', folder, 'rig.json')));
  assert.equal(rig.partCount, rig.parts.length);
  const ids = new Set(rig.autoRig.bones.map(b => b.id));
  assert.equal(ids.size, 7);
  const state = { BodyAngleZ: 0, AngleX: 0, AngleY: 0, AngleZ: 0 };
  const { bodyPivot: body, neckPivot: neck, headPivot: head } = rig.anchors;
  let frame = RigSkeleton.createFrame(body, neck, head, state, 0, 0, 0);
  rig.parts.forEach(p => {
    assert.ok(ids.has(p.binding.bone), p.id);
    const b = p.bounds;
    closePoint(frame.torso(b.x, b.y), [b.x, b.y]);
    closePoint(frame.neck(b.x, b.y), [b.x, b.y]);
    closePoint(frame.head(b.x, b.y), [b.x, b.y]);
  });
  for (const yaw of [-20, 0, 20]) for (const pitch of [-15, 15]) for (const roll of [-12, 12]) {
    Object.assign(state, { BodyAngleZ: 10, AngleX: yaw, AngleY: pitch, AngleZ: roll });
    frame = RigSkeleton.createFrame(body, neck, head, state, 4, 3, 1);
    for (const x of [head[0] - 80, head[0], head[0] + 80]) {
      closePoint(frame.neck(x, head[1]), frame.head(x, head[1]));
      closePoint(frame.neck(x, neck[1]), frame.torso(x, neck[1]));
    }
    closePoint(frame.head(...head), frame.headPivot);
    const shoulder = [350, 280], elbow = [300, 420];
    closePoint(frame.arm(...shoulder, shoulder, elbow, 0.4, -0.2, 20), frame.torso(...shoulder));
  }
}
console.log('PASS four manifests, rest pose, cervical endpoints and shoulder anchors');

const config = [
  { length: 0.8, reaction: 1.5, damping: 2.5, stiffness: 42, scale: 18 },
  { length: 1.2, reaction: 1.8, damping: 2.3, stiffness: 24, scale: 32 },
];
const simulate = fps => {
  const chain = new VerletStrand(config);
  for (let i = 0; i < fps; i++) chain.step(1 / fps, 8);
  for (let i = 0; i < fps; i++) chain.step(1 / fps, -4);
  return chain.nodes.map(n => [n.x, n.velocity]);
};
const reference = simulate(60);
for (const fps of [24, 30, 60, 120, 144, 240]) {
  const actual = simulate(fps);
  actual.forEach((n, i) => n.forEach((v, j) => close(v, reference[i][j], 1e-6)));
}
const moving = new VerletStrand(config), stationary = new VerletStrand(config);
moving.impulse(100);
assert.equal(moving.accumulator, 0);
for (let i = 0; i < 1200; i++) moving.step(1 / 60, 0);
assert.ok(Math.abs(moving.offset) < 1e-5);
assert.equal(stationary.offset, 0);
for (let i = 0; i < 2000; i++) moving.step(i % 2 ? 0.001 : 0.05, 1e8);
moving.nodes.forEach(n => assert.ok(Number.isFinite(n.x) && Math.abs(n.x) <= n.limit));
assert.equal(moving.sample(0), 0);
for (const t of [0.5 - 1e-6, 0.5, 0.5 + 1e-6]) assert.ok(Number.isFinite(moving.sample(t)));
assert.ok(Math.abs(moving.sample(0.5 - 1e-6) - moving.sample(0.5 + 1e-6)) < 1e-5);
console.log('PASS frame-rate equivalence at 24/30/60/120/144/240 FPS, impulses, decay, limits and isolation');

const blink = new BlinkController(() => 0.8);
blink.wait = 0;
const values = Array.from({ length: 50 }, () => blink.update(1 / 120, true, 1));
assert.ok(Math.min(...values) === 0);
assert.ok(values.at(-1) === 1);
assert.equal(blink.update(0.016, false, 0), 0);
assert.equal(blink.update(0.016, false, 1), 1);
let a = 0, b = 0;
for (let i = 0; i < 30; i++) a += (1 - a) * motionBlend(7, 1 / 30);
for (let i = 0; i < 144; i++) b += (1 - b) * motionBlend(7, 1 / 144);
close(a, b);
console.log('PASS blink closure/reopening, expression recovery and time-based smoothing');
