/** Time-based smoothing and asymmetric eyelid timing. */
function motionBlend(rate, dt) {
  return 1 - Math.exp(-rate * Math.max(0, dt));
}

class BlinkController {
  constructor(random = Math.random) {
    this.random = random;
    this.wait = 2.4;
    this.elapsed = -1;
    this.doublePending = false;
  }
  update(dt, enabled, baseOpen, tired = false) {
    if (!enabled) {
      this.elapsed = -1;
      this.wait = Math.max(this.wait, 0.4);
      return baseOpen;
    }
    if (this.elapsed < 0) {
      this.wait -= dt;
      if (this.wait > 0) return baseOpen;
      this.elapsed = 0;
    }
    this.elapsed += dt;
    const close = tired ? 0.11 : 0.065, hold = 0.025, reopen = tired ? 0.22 : 0.13;
    if (this.elapsed < close) return baseOpen * (1 - smoothstep01(this.elapsed / close));
    if (this.elapsed < close + hold) return 0;
    if (this.elapsed < close + hold + reopen) {
      return baseOpen * smoothstep01((this.elapsed - close - hold) / reopen);
    }
    this.elapsed = -1;
    if (this.doublePending) {
      this.doublePending = false;
      this.wait = 1.8 + this.random() * 3;
    } else {
      this.doublePending = this.random() < 0.16;
      this.wait = this.doublePending ? 0.12 : 1.8 + this.random() * 3;
    }
    return baseOpen;
  }
}
