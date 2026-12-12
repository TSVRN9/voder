#include "nrf52840.h"
#include "nrf52840_bitfields.h"
#include "pwm.h"
#include "voder.h"
#include <Arduino.h>
#include <cmath>
#include <cstdint>

constexpr int pwmPin = 13;
constexpr int firstButtonPin = 2; // pins 2-11, one button per band

static voder::Voder emu = voder::Voder(fs);

static uint16_t buffer[numSamples * 2]; // double buffer

// pg 565 https://www.mouser.com/datasheet/2/297/nRF52840_OPS_v0.5-1074816.pdf
void setupPwm() {
  NRF_PWM0->PSEL.OUT[0] = digitalPinToPinName(pwmPin);
  NRF_PWM0->ENABLE = PWM_ENABLE_ENABLE_Enabled;

  NRF_PWM0->MODE = NRF_PWM_MODE_UP;
  NRF_PWM0->PRESCALER = PWM_PRESCALER_PRESCALER_DIV_1;
  NRF_PWM0->COUNTERTOP = countertop;
  NRF_PWM0->DECODER = (PWM_DECODER_LOAD_Common << PWM_DECODER_LOAD_Pos) |
                      (PWM_DECODER_MODE_RefreshCount << PWM_DECODER_MODE_Pos);

  for (int i = 0; i < 2; i++) {
    NRF_PWM0->SEQ[i].CNT = numSamples;
    NRF_PWM0->SEQ[i].PTR = (uint32_t)&buffer[numSamples * i];
    NRF_PWM0->SEQ[i].ENDDELAY = 0;
    NRF_PWM0->SEQ[i].REFRESH = 0;
  }

  // play SEQ0, SEQ1, repeat forever
  NRF_PWM0->LOOP = 1;
  NRF_PWM0->SHORTS = PWM_SHORTS_LOOPSDONE_SEQSTART0_Msk;

  NRF_PWM0->TASKS_SEQSTART[0] = 1;
}

// fill half the buffer
void fill(uint16_t *b) {
  float tmp[numSamples];
  emu.fill(tmp, numSamples);
  for (int i = 0; i < numSamples; i++) {
    b[i] = toDuty(tmp[i]);
  }
}

void setup() {
  pinMode(pwmPin, OUTPUT);
  digitalWrite(pwmPin, LOW);
  for (int i = 0; i < voder::Voder::numBands; i++) {
    pinMode(firstButtonPin + i, INPUT_PULLUP);
  }

  emu.outputGain = voder::Voder::numBands; // TEMPORARY
  fill(&buffer[0]);
  fill(&buffer[numSamples]);
  setupPwm();
}

void loop() {
  for (int i = 0; i < voder::Voder::numBands; i++) {
    bool pressed = digitalRead(firstButtonPin + i) == LOW;
    emu.setGain(i, pressed ? 1.0f : 0.0f);
  }

  for (int i = 0; i < 2; i++) {
    if (NRF_PWM0->EVENTS_SEQEND[i]) {
      NRF_PWM0->EVENTS_SEQEND[i] = 0;
      fill(&buffer[i * numSamples]);
    }
  }
}
