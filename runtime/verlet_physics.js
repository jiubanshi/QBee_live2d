/**
 * Fixed-step damped secondary-motion chains.
 * The VerletStrand name is retained for existing rig integrations.
 * Units are seconds, normalized displacement, and canvas pixels.
 */
class VerletStrand {
  constructor(nodes) {
    this.fixedDt = 1 / 240;
    this.accumulator = 0;
    this.nodes = nodes.map(cfg => ({
      mass: Math.max(0.25, cfg.length ?? 1),
      gain: cfg.gain ?? cfg.reaction ?? 1,
      damping: Math.max(0.1, cfg.damping ?? 4.2),
      stiffness: Math.max(1, cfg.stiffness ?? 45),
      scale: cfg.scale ?? 1,
      limit: cfg.limit ?? 0.75,
      x: 0, velocity: 0,
    }));
  }
  step(dt, driveAcc) {
    if (!Number.isFinite(dt) || dt <= 0) return;
    const drive = Number.isFinite(driveAcc) ? Math.max(-180, Math.min(180, driveAcc)) : 0;
    this.accumulator += Math.min(dt, 0.1);
    const h = this.fixedDt;
    while (this.accumulator + 1e-10 >= h) {
      const positions = this.nodes.map(n => n.x);
      const velocities = this.nodes.map(n => n.velocity);
      for (let i = 0; i < this.nodes.length; i++) {
        const n = this.nodes[i];
        const coupling = i ? n.stiffness * 0.32 * positions[i - 1] + velocities[i - 1] * 0.65 : 0;
        const acceleration = (drive * n.gain + coupling - n.stiffness * n.x) / n.mass;
        n.velocity = (n.velocity + acceleration * h) * Math.exp(-n.damping * h);
        n.x += n.velocity * h;
        if (Math.abs(n.x) > n.limit) {
          n.x = Math.sign(n.x) * n.limit;
          if (n.velocity * n.x > 0) n.velocity *= -0.12;
        }
      }
      this.accumulator -= h;
    }
  }
  /** Apply velocity without advancing simulated time. */
  impulse(strength) {
    if (!Number.isFinite(strength)) return;
    this.nodes.forEach((n, i) => {
      n.velocity = Math.max(-12, Math.min(12,
        n.velocity + strength * 0.016 * n.gain / n.mass * Math.pow(0.82, i)));
    });
  }
  reset() {
    this.accumulator = 0;
    this.nodes.forEach(n => { n.x = 0; n.velocity = 0; });
  }
  get offset() {
    return this.nodes.reduce((sum, n) => sum + n.x * n.scale, 0);
  }
  linkOffset(idx) {
    const n = this.nodes[Math.max(0, Math.min(Math.floor(idx), this.nodes.length - 1))];
    return n ? n.x * n.scale : 0;
  }
  /** C1-continuous displacement from a locked root to the final segment. */
  sample(t) {
    if (!this.nodes.length) return 0;
    const s = Math.max(0, Math.min(1, t)) * this.nodes.length;
    const i = Math.min(this.nodes.length - 1, Math.floor(s));
    const f = s - i;
    const a = i ? this.linkOffset(i - 1) : 0;
    const b = this.linkOffset(i);
    return a + (b - a) * f * f * (3 - 2 * f);
  }
  get links() { return this.nodes; }
}
