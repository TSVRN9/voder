import { Voder } from "./voder.js";

// Messages in: {keys} held buttons; {play: [{mask, ms}]} a phrase; {stop}.
// Messages out: {step} now playing, null when the phrase ends.
registerProcessor(
  "voder",
  class extends AudioWorkletProcessor {
    constructor() {
      super();
      this.voder = new Voder(sampleRate);
      this.keys = 0;
      this.score = null;
      this.port.onmessage = ({ data }) => {
        if ("keys" in data) this.keys = data.keys;
        if (data.play) [this.score, this.step, this.left] = [data.play, -1, 0];
        if (data.stop) this.score = null;
        if (!this.score) this.voder.press(this.keys);
      };
    }

    advance() {
      const next = this.score[++this.step];
      if (next) {
        this.left = Math.round((next.ms / 1000) * sampleRate);
        this.voder.press(next.mask);
      } else {
        this.score = null;
        this.voder.press(this.keys);
      }
      this.port.postMessage({ step: next ? this.step : null });
    }

    process(_, [[out]]) {
      for (let i = 0; i < out.length; i++) {
        if (this.score && this.left-- <= 0) this.advance();
        out[i] = 0.5 * this.voder.nextSample();
      }
      return true;
    }
  },
);
