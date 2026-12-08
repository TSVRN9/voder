#pragma once

#include <cstdint>
namespace dsp {
class Noise {
private:
  uint32_t state_; // must be non-zero

public:
  explicit Noise(uint32_t state) : state_(state) {}

  float nextSample() {
    // xorshift32, period is long
    state_ ^= state_ << 13;
    state_ ^= state_ >> 17;
    state_ ^= state_ << 5;

    return (int32_t)state_ * (1.0f / (float)INT32_MAX);
  }
};

class SawtoothOscillator {
private:
  float phase_ = 0.0f, fs_, inc_;

  // smooths jump from 1 to -1 over 2 samples, Polynomial Band-Limited Step
  static float polyBlep(float t, float dt) {
    if (t < dt) { // right after phase reset to 0
      t /= dt;
      return t + t - t * t - 1.0f;
    } else if (t > 1.0f - dt) { // right before phase reset to 0
      t = (t - 1.0f) / dt;
      return t * t + t + t + 1.0f;
    }
    return 0.0f;
  }

public:
  explicit SawtoothOscillator(float fs, float hz) : fs_(fs) {
    setFrequency(hz);
  }
  void setFrequency(float hz) { inc_ = hz / fs_; }
  float nextSample() {
    float out = 2.0f * phase_ - 1.0f - polyBlep(phase_, inc_);
    phase_ = phase_ + inc_;
    if (phase_ >= 1.0f)
      phase_ -= 1.0f;
    return out;
  }
};

// https://webaudio.github.io/Audio-EQ-Cookbook/Audio-EQ-Cookbook.txt
class Biquad {
private:
  float z1_ = 0, z2_ = 0, a1_, a2_, b0_, b1_, b2_;

public:
  float process(float x) {
    float y = b0_ * x + z1_;
    z1_ = b1_ * x - a1_ * y + z2_;
    z2_ = b2_ * x - a2_ * y;
    return y;
  }

  void setBandpass(float fc, float q, float fs);
  static Biquad bandpass(float fc, float q, float fs) {
    Biquad b;
    b.setBandpass(fc, q, fs);
    return b;
  }
};
} // namespace dsp