// JS port of voder::Voder (lib/voder.cpp, include/dsp.h), so the page sounds like
// the board: 110 Hz buzz or hiss chosen by the wrist bar,
// ten on/off bands, output clamped as toDuty does.
const EDGES = [50, 225, 450, 700, 1000, 1400, 2000, 2700, 3800, 5400, 7500];
const HZ = 110;
export const BAR = 1 << 10; // wrist bar held: buzz. Up: hiss.

function bandpass(lo, hi, fs) {
  const fc = Math.sqrt(lo * hi);
  const w0 = (2 * Math.PI * fc) / fs;
  const alpha = Math.sin(w0) / (2 * (fc / (hi - lo)));
  const inv = 1 / (1 + alpha);
  const b0 = alpha * inv, b2 = -alpha * inv;
  const a1 = -2 * Math.cos(w0) * inv, a2 = (1 - alpha) * inv;
  let z1 = 0, z2 = 0;
  return (x) => {
    const y = b0 * x + z1;
    z1 = -a1 * y + z2;
    z2 = b2 * x - a2 * y;
    return y;
  };
}

function polyBlep(t, dt) {
  if (t < dt) {
    t /= dt;
    return t + t - t * t - 1;
  }
  if (t > 1 - dt) {
    t = (t - 1) / dt;
    return t * t + t + t + 1;
  }
  return 0;
}

export class Voder {
  constructor(fs) {
    this.bands = EDGES.slice(1).map((hi, i) => bandpass(EDGES[i], hi, fs));
    this.gain = new Float64Array(10);
    this.target = new Float64Array(10);
    this.inc = HZ / fs;
    this.phase = 0;
    this.noise = 0x11037; // xorshift32, as dsp::Noise
    this.voicing = this.targetVoicing = 1;
  }

  // bit i of mask = key on pin i + 2, bit 10 = wrist bar
  press(mask) {
    // a silent gap keeps the source, so the fading sound doesn't turn to hiss
    if (mask) this.targetVoicing = mask & BAR ? 1 : 0;
    for (let i = 0; i < 10; i++) this.target[i] = (mask >> i) & 1;
  }

  nextSample() {
    const buzz = 2 * this.phase - 1 - polyBlep(this.phase, this.inc);
    this.noise ^= this.noise << 13;
    this.noise ^= this.noise >>> 17;
    this.noise ^= this.noise << 5;
    const hiss = this.noise / 2147483647;
    const x = this.voicing * buzz + (1 - this.voicing) * hiss;
    this.voicing -= (this.voicing - this.targetVoicing) * 0.01; // no clicks
    this.phase += this.inc;
    if (this.phase >= 1) this.phase -= 1;
    let out = 0;
    for (let i = 0; i < 10; i++) {
      out += this.bands[i](x) * this.gain[i];
      this.gain[i] -= (this.gain[i] - this.target[i]) * 0.003;
    }
    return Math.max(-1, Math.min(1, out));
  }
}
