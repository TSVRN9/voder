// Laptop side: `render` writes out.wav, `render test` self-checks,
// `render fixed` dumps raw floats for voder_ml.py test.
#ifndef SONGS_H // the female build overrides both
#define SONGS_H "../songs/songs.h"
#define OUT "out.wav"
#endif
#include SONGS_H
#include "player.h"
#include "pwm.h"
#include <cassert>
#include <cstdio>
#include <cstring>
#include <vector>

using namespace autoplay;

int main(int argc, char **argv) {
  const char *mode = argc > 1 ? argv[1] : "";

  voder::Voder p(fs);
  p.outputGain = numBands;

  if (!strcmp(mode, "fixed")) {
    for (int i = 0; i < numBands; i++)
      p.setGain(i, 0.1f * (i + 1));
    for (int n = 0; n < fs; n++) {
      float x = p.nextSample();
      fwrite(&x, sizeof x, 1, stdout);
    }
    return 0;
  }

  Looper song(demoSongs, demoSongsLen);
  std::vector<float> out(demoSongsLen * frameLen);
  song.fill(p, out.data(), (int)out.size());
  float peak = 0;
  for (float x : out)
    peak = fmaxf(peak, fabsf(x));

  if (!strcmp(mode, "test")) {
    float seconds = demoSongsLen * frameLen / (float)fs;
    printf("ok: %.1f s, peak %.3f, %zu bytes of flash\n", (double)seconds,
           (double)peak, sizeof demoSongs);
    assert(seconds > 120 && seconds < 240);
    assert(peak > 0.5f && peak < 1.0f); // audible and not clipped

    Frame three[9] = {};
    int starts[] = {0, 3, 6};
    Looper skip(three, 9, starts, 3);
    std::vector<float> x(frameLen * 5);
    skip.fill(p, x.data(), frameLen + 1); // into frame 1 of the first song
    skip.next();
    assert(skip.frame() == 3);
    skip.next();
    assert(skip.frame() == 6);
    skip.fill(p, x.data(), frameLen * 5); // into the rest after the last song
    skip.next();
    assert(skip.frame() == 0); // wraps to the top
    return 0;
  }

  FILE *f = fopen(OUT, "wb");
  if (!f) {
    perror(OUT);
    return 1;
  }
  uint32_t bytes = out.size() * 2, riff = 36 + bytes, fmtLen = 16;
  uint32_t rate = fs, byteRate = fs * 2;
  uint16_t fmt = 1, ch = 1, align = 2, bits = 16;
  fwrite("RIFF", 1, 4, f);
  fwrite(&riff, 4, 1, f);
  fwrite("WAVEfmt ", 1, 8, f);
  fwrite(&fmtLen, 4, 1, f);
  fwrite(&fmt, 2, 1, f);
  fwrite(&ch, 2, 1, f);
  fwrite(&rate, 4, 1, f);
  fwrite(&byteRate, 4, 1, f);
  fwrite(&align, 2, 1, f);
  fwrite(&bits, 2, 1, f);
  fwrite("data", 1, 4, f);
  fwrite(&bytes, 4, 1, f);
  for (float x : out) {
    int16_t s = (int16_t)(fmaxf(-1.0f, fminf(1.0f, x)) * 32767);
    fwrite(&s, 2, 1, f);
  }
  fclose(f);
  puts("wrote " OUT);
}
