// He can hear you. Off unless it's switched on in Sound settings; nothing is recorded, stored or sent anywhere: the
// microphone's loudness (and, for Mother, whether it's a held note) is read here, frame by frame, and thrown away.
export const mic = {
  on: false, level: 0, hum: 0, err: '', _s: null, _a: null, _b: null, _f: 0.01,
  async start(ctx) {
    if (this.on) return true;
    try {
      this._s = await globalThis.navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: false, autoGainControl: false } });
      const src = ctx.createMediaStreamSource(this._s); this._a = ctx.createAnalyser(); this._a.fftSize = 2048; src.connect(this._a); this._b = new Float32Array(2048); this.on = true; this.err = ''; return true;
    } catch { this.err = 'NO MICROPHONE'; this.on = false; return false; }
  },
  stop() { if (this._s) for (const t of this._s.getTracks()) t.stop(); this._s = null; this.on = false; this.level = this.hum = 0; },
  update(dt) {
    if (!this.on) return;
    const b = this._b; this._a.getFloatTimeDomainData(b); let e = 0; for (let i = 0; i < b.length; i++) e += b[i] * b[i]; const r = Math.sqrt(e / b.length);
    this._f += (r - this._f) * Math.min(1, dt * (r < this._f ? 2 : 0.05)); // the room's own noise, learnt
    const v = Math.max(0, Math.min(1, (r - this._f * 2.2 - 0.006) / 0.12)); this.level += (v - this.level) * Math.min(1, dt * (v > this.level ? 25 : 6));
    let held = 0; // a hum is a steady pitch between a man's lowest and a child's: the waveform matches itself one period on
    if (v > 0.03) { const sr = this._a.context.sampleRate, lo = Math.floor(sr / 420), hi = Math.min(1000, Math.floor(sr / 75)); let best = 0; for (let l = lo; l < hi; l += 2) { let c = 0, n0 = 0, n1 = 0; for (let i = 0; i < 1000; i += 2) { const x = b[i], y = b[i + l]; c += x * y; n0 += x * x; n1 += y * y; } best = Math.max(best, c / Math.sqrt(n0 * n1 + 1e-9)); } held = best > 0.82 ? 1 : 0; }
    this.hum = Math.max(0, Math.min(1, this.hum + (held ? dt * 4 : -dt * 3)));
  },
};
