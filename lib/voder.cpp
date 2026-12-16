#include "voder.h"
#include "dsp.h"

namespace voder {
dsp::Biquad Voder::makeFormant(float f1, float f2) {
  float fc = sqrtf(f1 * f2); // geometric mean
  float q = fc / (f2 - f1);

  return dsp::Biquad::bandpass(fc, q, fs_);
}

float Voder::nextSample() {
  float o = sawtooth_.nextSample(), n = noise_.nextSample();
  float rawIn = voicing_ * o + (1 - voicing_) * n;
  float rawOut = 0;

  for (int i = 0; i < numBands; i++) {
    rawOut += bands_[i].process(rawIn) * gain_[i];
    gain_[i] -= (gain_[i] - targetGain_[i]) * 0.003f; // some constant
  }
  voicing_ -= (voicing_ - targetVoicing_) * 0.01f; // ~3 ms, avoids clicks

  return (rawOut / numBands) * outputGain;
}

void Voder::setGain(int i, float gain) { targetGain_[i] = gain; }

void Voder::fill(float *s, int n) {
  for (int i = 0; i < n; i++) {
    s[i] = nextSample();
  }
}

} // namespace voder
