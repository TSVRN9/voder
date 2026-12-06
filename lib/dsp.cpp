#include "dsp.h"
#include "math.h"

namespace dsp {
// https://webaudio.github.io/Audio-EQ-Cookbook/audio-eq-cookbook.html
void Biquad::setBandpass(float fc, float q, float fs) {
  float w0 = 2 * (float)M_PI * fc / fs;
  float alpha = sinf(w0) / (2.0f * q);

  float a0inv = 1 / (1 + alpha);

  b0_ = alpha * a0inv;
  b1_ = 0;
  b2_ = -alpha * a0inv;
  a1_ = -2 * cosf(w0) * a0inv;
  a2_ = (1 - alpha) * a0inv;
}
} // namespace dsp