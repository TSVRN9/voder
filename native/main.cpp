// Host harness: renders the dsp chain to out.wav (16-bit mono). Run: pio run -e native -t exec
#include "dsp.h"
#include <cstdint>
#include <cstdio>

static constexpr float kFs = 48000.0f;
static constexpr int kSeconds = 2;

static void writeWav(FILE *f, const int16_t *s, uint32_t n) {
  uint32_t bytes = n * 2, rate = (uint32_t)kFs, byteRate = rate * 2;
  uint16_t fmt = 1, ch = 1, align = 2, bits = 16;
  uint32_t riff = 36 + bytes, fmtLen = 16;
  fwrite("RIFF", 1, 4, f); fwrite(&riff, 4, 1, f); fwrite("WAVEfmt ", 1, 8, f);
  fwrite(&fmtLen, 4, 1, f); fwrite(&fmt, 2, 1, f); fwrite(&ch, 2, 1, f);
  fwrite(&rate, 4, 1, f); fwrite(&byteRate, 4, 1, f); fwrite(&align, 2, 1, f);
  fwrite(&bits, 2, 1, f); fwrite("data", 1, 4, f); fwrite(&bytes, 4, 1, f);
  fwrite(s, 2, n, f);
}

int main() {
  dsp::SawtoothOscillator osc(kFs, 110.0f);
  dsp::Biquad filter = dsp::Biquad::bandpass(800.0f, 4.0f, kFs);

  static int16_t buf[(int)kFs * kSeconds];
  for (auto &s : buf)
    s = (int16_t)(filter.process(osc.nextSample()) * 16000.0f);

  FILE *f = fopen("out.wav", "wb");
  if (!f) { perror("out.wav"); return 1; }
  writeWav(f, buf, sizeof buf / sizeof *buf);
  fclose(f);
  puts("wrote out.wav");
}
