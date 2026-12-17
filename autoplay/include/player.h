#pragma once
// Playback of stored tracks on the Voder. Set outputGain to numBands.
#include "voder.h"
#include <cstdint>

namespace autoplay {
constexpr int numBands = voder::Voder::numBands;
constexpr int frameLen = 320;    // 10 ms at 32 kHz
constexpr float maxGain = 8.0f;  // must match MAX_GAIN in train/voder_ml.py

struct Frame {
  uint8_t gain[numBands]; // square-law: (g / 255)^2 * maxGain
  uint8_t voicing;        // 0 = hiss, 255 = buzz
  uint16_t decihertz;     // pitch * 10
};

inline void setFrame(voder::Voder &v, const Frame &f) {
  for (int i = 0; i < numBands; i++) {
    float g = f.gain[i] / 255.0f;
    v.setGain(i, g * g * maxGain);
  }
  v.setVoicing(f.voicing / 255.0f);
  v.setPitch(f.decihertz * 0.1f);
}

// plays a track, rests for 2 s, repeats
class Looper {
public:
  // starts: first frame of each song, ascending (demoSongStarts)
  Looper(const Frame *frames, int count, const int *starts = nullptr,
         int numStarts = 0)
      : frames_(frames), count_(count), starts_(starts),
        numStarts_(numStarts) {}

  void fill(voder::Voder &v, float *s, int n) {
    for (int i = 0; i < n; i++) {
      if (sample_ % frameLen == 0) {
        int f = sample_ / frameLen;
        if (f < count_)
          setFrame(v, frames_[f]);
        else
          for (int b = 0; b < numBands; b++)
            v.setGain(b, 0.0f);
      }
      s[i] = v.nextSample();
      if (++sample_ >= (count_ + restFrames) * frameLen)
        sample_ = 0;
    }
  }
  void restart() { sample_ = 0; }
  int frame() const { return sample_ / frameLen; }
  // jump to the next song's first frame, wrapping to the first song
  void next() {
    int to = 0;
    for (int i = 0; i < numStarts_; i++)
      if (starts_[i] > frame()) {
        to = starts_[i];
        break;
      }
    sample_ = to * frameLen;
  }
  static constexpr int restFrames = 200;

private:
  const Frame *frames_;
  int count_;
  const int *starts_;
  int numStarts_;
  int sample_ = 0;
};
} // namespace autoplay
