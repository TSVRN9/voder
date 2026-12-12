#pragma once
// shared by the firmware and the native simulation
#include <cmath>
#include <cstdint>

constexpr int numSamples = 64;
constexpr int countertop = 500;
constexpr int pwmClock = 16'000'000;      // 16 MHz
constexpr int fs = pwmClock / countertop; // 16 MHz / 500 = 32 kHz sample rate

inline uint16_t toDuty(float x) {
  return (uint16_t)fminf(
      fmaxf(x * (countertop / 2.0f) + (countertop / 2.0f), 0), countertop);
}
