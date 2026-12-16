#pragma once

#include "dsp.h"
#include <cmath>
namespace voder {
class Voder {
public:
  explicit Voder(float fs) : sawtooth_(fs, 110.0f), fs_(fs) {
    float freq[] = {50,   225,  450,  700,  1000, 1400,
                    2000, 2700, 3800, 5400, 7500};
    for (int i = 0; i < numBands; i++) {
      float lo = freq[i], hi = freq[i + 1];
      bands_[i] = makeFormant(lo, hi);
      gain_[i] = 0.0f;
      targetGain_[i] = 0.0f;
    }
  }
  static constexpr int numBands = 10;

  float outputGain = 1.0f;

  float nextSample();
  void fill(float *s, int n);
  void setGain(int i, float gain);
  void setPitch(float hz) { sawtooth_.setFrequency(hz); }
  void setVoicing(float v) { targetVoicing_ = v; } // 1 = buzz, 0 = hiss

private:
  dsp::Biquad makeFormant(float f1, float f2);
  dsp::Noise noise_ = dsp::Noise(0x11037);
  dsp::SawtoothOscillator sawtooth_;
  dsp::Biquad bands_[numBands];
  float fs_;
  float gain_[numBands];
  float targetGain_[numBands];
  float voicing_ = 1.0f, targetVoicing_ = 1.0f;
};
} // namespace voder