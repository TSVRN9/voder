#pragma once
// The Voder with pitch and voiced/hiss exposed, plus playback of stored tracks.
// Same signal chain as ../../include/voder.h, which has no setters for those.
#include "dsp.h"
#include <cmath>
#include <cstdint>

namespace autoplay {
constexpr int numBands = 10;
constexpr int frameLen = 320;    // 10 ms at 32 kHz
constexpr float maxGain = 8.0f;  // must match MAX_GAIN in train/voder_ml.py

struct Frame {
  uint8_t gain[numBands]; // square-law: (g / 255)^2 * maxGain
  uint8_t voicing;        // 0 = hiss, 255 = buzz
  uint16_t decihertz;     // pitch * 10
};

class Player {
public:
  explicit Player(float fs) : sawtooth_(fs, 110.0f) {
    const float edge[] = {50,   225,  450,  700,  1000, 1400,
                          2000, 2700, 3800, 5400, 7500};
    for (int i = 0; i < numBands; i++) {
      float fc = sqrtf(edge[i] * edge[i + 1]);
      bands_[i].setBandpass(fc, fc / (edge[i + 1] - edge[i]), fs);
    }
  }

  void setGain(int i, float g) { target_[i] = g; }
  void setPitch(float hz) { sawtooth_.setFrequency(hz); }
  void setVoicing(float v) { targetVoicing_ = v; }

  float nextSample() {
    float o = sawtooth_.nextSample(), n = noise_.nextSample();
    float in = voicing_ * o + (1.0f - voicing_) * n;
    float out = 0.0f;
    for (int i = 0; i < numBands; i++) {
      out += bands_[i].process(in) * gain_[i];
      gain_[i] -= (gain_[i] - target_[i]) * 0.003f;
    }
    voicing_ -= (voicing_ - targetVoicing_) * 0.01f; // ~3 ms, avoids clicks
    return out;
  }

  void setFrame(const Frame &f) {
    for (int i = 0; i < numBands; i++) {
      float g = f.gain[i] / 255.0f;
      setGain(i, g * g * maxGain);
    }
    setVoicing(f.voicing / 255.0f);
    setPitch(f.decihertz * 0.1f);
  }

private:
  dsp::Noise noise_ = dsp::Noise(0x11037);
  dsp::SawtoothOscillator sawtooth_;
  dsp::Biquad bands_[numBands];
  float gain_[numBands] = {}, target_[numBands] = {};
  float voicing_ = 1.0f, targetVoicing_ = 1.0f;
};

// plays a track, rests for 2 s, repeats
class Looper {
public:
  Looper(const Frame *frames, int count) : frames_(frames), count_(count) {}

  void fill(Player &p, float *s, int n) {
    for (int i = 0; i < n; i++) {
      if (sample_ % frameLen == 0) {
        int f = sample_ / frameLen;
        if (f < count_)
          p.setFrame(frames_[f]);
        else
          for (int b = 0; b < numBands; b++)
            p.setGain(b, 0.0f);
      }
      s[i] = p.nextSample();
      if (++sample_ >= (count_ + restFrames) * frameLen)
        sample_ = 0;
    }
  }
  void restart() { sample_ = 0; }
  static constexpr int restFrames = 200;

private:
  const Frame *frames_;
  int count_;
  int sample_ = 0;
};
} // namespace autoplay
