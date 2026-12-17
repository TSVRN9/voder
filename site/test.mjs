import assert from "node:assert/strict";
import { test } from "node:test";
import { dictionary } from "cmu-pronouncing-dictionary";
import { sounds } from "./src/sounds.js";
import { EXAMPLE, SPELLING, toScore } from "./src/text.js";
import { BAR, Voder } from "./src/voder.js";

test("she saw me", () => {
  const { words, unknown } = toScore("She saw me.", dictionary);
  assert.deepEqual(unknown, []);
  assert.deepEqual(
    words.map((w) => w.steps.map((s) => s.sound)),
    [["SH", "IY"], ["S", "AO"], ["M", "IY"]],
  );
  assert(words.every((w) => w.steps.every((s) => (s.mask & ~BAR) > 0 && s.mask < 2 * BAR)));
});

test("the wrist bar is down for voiced sounds, up for hissed ones", () => {
  for (const s of ["S", "SH", "F", "TH", "P", "T", "K", "CH", "HH"])
    assert(sounds[s].every((m) => !(m & BAR)), s);
  for (const s of ["IY", "Z", "V", "DH", "M", "B", "D", "G"])
    assert(sounds[s].every((m) => m & BAR), s);
});

test("no chord needs more than two keys", () => {
  for (const [name, chords] of Object.entries(sounds))
    for (const m of chords)
      assert([...(m & ~BAR).toString(2)].filter((b) => b === "1").length <= 2, name);
});

test("every dictionary sound has a chord and a spelling", () => {
  const phones = new Set(
    Object.values(dictionary).flatMap((v) => v.split("#")[0].trim().split(" ")).map((p) => p.replace(/\d$/, "")),
  );
  phones.add("AX");
  for (const p of phones) assert(sounds[p]?.length && SPELLING[p], p);
});

test("every dictionary word can be turned into a score", () => {
  for (const word of Object.keys(dictionary))
    if (/^[a-z]+$/.test(word)) toScore(word, dictionary);
});

test("every example word has its sound", () => {
  for (const [sound, word] of Object.entries(EXAMPLE))
    assert(toScore(word, dictionary).words[0].steps.some((s) => s.sound === sound), `${sound} ${word}`);
});

test("unknown words are reported", () => {
  const { words, unknown } = toScore("qzxv saw café 42", dictionary);
  assert.deepEqual(words.map((w) => w.text), ["saw"]);
  assert.deepEqual(unknown, ["qzxv", "café", "42"]);
  assert.deepEqual(toScore("... !", dictionary).timeline, []);
});

test("matches the C++ Voder", () => {
  // voder::Voder at 32 kHz holding pins 4, 5 and 9, every 100th sample
  const want = [0.023241,0.019637,-0.479035,0.089974,0.036565,-0.485749,0.037716,0.046701,0.205171,-0.005984,0.047993,0.406815,0.014182,0.044985,0.192002,0.051256,0.043486,0.062824,0.063671,0.044745];
  const voder = new Voder(32000);
  voder.press((1 << 2) | (1 << 3) | (1 << 7) | BAR);
  const got = [];
  for (let n = 0; n < 2000; n++) {
    const x = voder.nextSample();
    if (n % 100 === 99) got.push(x);
  }
  got.forEach((x, i) => assert(Math.abs(x - want[i]) < 1e-3, `sample ${i}: ${x} != ${want[i]}`));
});

test("hiss matches the C++ player", () => {
  // autoplay::Player with the bar up, same keys, every 100th sample
  const want = [-0.023267,0.137490,-0.236476,-0.132280,-0.012467,-0.018491,0.123389,0.086119,-0.024080,0.072998,0.136791,0.146608,0.015795,-0.098247,0.041894,0.265125,0.026468,0.235802,-0.265126,-0.098741];
  const voder = new Voder(32000);
  voder.press((1 << 2) | (1 << 3) | (1 << 7));
  const got = [];
  for (let n = 0; n < 2000; n++) {
    const x = voder.nextSample();
    if (n % 100 === 99) got.push(x);
  }
  got.forEach((x, i) => assert(Math.abs(x - want[i]) < 1e-3, `sample ${i}: ${x} != ${want[i]}`));
});
