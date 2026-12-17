#include "debounce.h"
#include "nrf52840.h"
#include "nrf52840_bitfields.h"
#include "player.h"
#include "pwm.h"
#include "songs_short.h"
#include "voder.h"
#include <Arduino.h>
#include <cmath>
#include <cstdint>

constexpr int pwmPin = 13;
// constexpr int buttonPins[voder::Voder::numBands] = {2, 3, 4, 5,  6,
//                                                     7, 8, 9, 10, 11};
constexpr int buttonPins[] = {6, 7, 8, 10, 11, 3, 2, 4, 5, 9};
constexpr int wristPin = 12;
constexpr int demoPin = A1;
constexpr int pitchPin = A0;

constexpr float minPitch = 75.0f;
constexpr float pitchRange = 4.0f;
constexpr int pedalDown = 1600;
constexpr int pedalUp = 1270;

constexpr long stopDemoMillis = 300;

static voder::Voder v = voder::Voder(fs);
static autoplay::Looper song(demoSongs, demoSongsLen, demoSongStarts,
                             demoSongCount);
static bool demo = false;
static Button demoButton;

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

  if (demo) {
    song.fill(v, tmp, numSamples);
  } else {
    v.fill(tmp, numSamples);
  }

  for (int i = 0; i < numSamples; i++) {
    b[i] = toDuty(tmp[i]);
  }
}

void demoHandler(uint8_t id, uint8_t buttonState) {
  if (buttonState != BTN_OPEN)
    return;

  if (demo) {
    if (demoButton.priorStateDuration() >= stopDemoMillis) {
      demo = false;
    } else {
      song.next();
    }
  } else {
    demo = true;
    song.restart();
  }
}

void setup() {
  analogReadResolution(12);

  pinMode(pwmPin, OUTPUT);
  digitalWrite(pwmPin, LOW);

  for (int i = 0; i < voder::Voder::numBands; i++) {
    pinMode(buttonPins[i], INPUT_PULLUP);
  }

  pinMode(wristPin, INPUT_PULLUP);
  pinMode(demoPin, INPUT_PULLUP);
  demoButton = Button(demoPin, demoHandler);

  v.outputGain = voder::Voder::numBands;
  fill(&buffer[0]);
  fill(&buffer[numSamples]);
  setupPwm();
}

void loop() {
  // poll buttons
  if (!demo) {
    for (int i = 0; i < voder::Voder::numBands; i++) {
      bool pressed = digitalRead(buttonPins[i]) == LOW;
      v.setGain(i, pressed ? 1.0f : 0.0f);
    }

    v.setVoicing(digitalRead(wristPin) == LOW ? 1.0f : 0.0f);

    float knob =
        (float)(analogRead(pitchPin) - pedalDown) / (pedalUp - pedalDown);
    knob = fmaxf(fminf(knob, 1), 0);

    v.setPitch(minPitch * powf(pitchRange, knob));
  }

  demoButton.update(digitalRead(demoPin));

  // refill buffer
  for (int i = 0; i < 2; i++) {
    if (NRF_PWM0->EVENTS_SEQEND[i]) {
      NRF_PWM0->EVENTS_SEQEND[i] = 0;
      fill(&buffer[i * numSamples]);
    }
  }
}
