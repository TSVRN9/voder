import { sounds } from "./sounds.js";

// how each dictionary sound is written for the player
export const SPELLING = {
  AA: "ah", AE: "a", AH: "uh", AX: "uh", AO: "aw", AW: "ow", AY: "eye", B: "b",
  CH: "ch", D: "d", DH: "th", EH: "eh", ER: "er", EY: "ay", F: "f", G: "g", HH: "h",
  IH: "i", IY: "ee", JH: "j", K: "k", L: "l", M: "m", N: "n", NG: "ng", OW: "oh",
  OY: "oy", P: "p", R: "r", S: "s", SH: "sh", T: "t", TH: "th", UH: "oo", UW: "ooh",
  V: "v", W: "w", Y: "y", Z: "z", ZH: "zh",
};

// a common word with each sound, for the index (AX sounds as AH)
export const EXAMPLE = {
  AA: "father", AE: "cat", AH: "cup", AO: "law", AW: "cow", AY: "my", B: "bat",
  CH: "chin", D: "dog", DH: "this", EH: "bed", ER: "her", EY: "say", F: "fun", G: "go",
  HH: "hat", IH: "sit", IY: "see", JH: "joy", K: "kite", L: "leg", M: "me", N: "no",
  NG: "sing", OW: "boat", OY: "toy", P: "pen", R: "red", S: "sun", SH: "she", T: "top",
  TH: "thin", UH: "book", UW: "food", V: "van", W: "we", Y: "yes", Z: "zoo", ZH: "vision",
};

const STOPS = new Set(["B", "CH", "D", "G", "JH", "K", "P", "T"]);
const HISSES = new Set(["DH", "F", "HH", "S", "SH", "TH", "V", "Z", "ZH"]);
const VOWEL_MS = [110, 220, 170]; // by dictionary stress digit

function stepsFor(phone) {
  const stress = phone.at(-1);
  let sound = phone.replace(/\d$/, "");
  if (sound === "AH" && stress === "0") sound = "AX";
  const chords = sounds[sound];
  const vowel = stress >= "0" && stress <= "2";
  const ms = vowel ? VOWEL_MS[stress] : STOPS.has(sound) ? 60 : HISSES.has(sound) ? 120 : 90;
  const shares = chords.length === 2 ? [0.65, 0.35] : [1];
  const steps = chords.map((mask, i) => ({
    sound,
    mask,
    ms: Math.round(ms * shares[i]),
    glide: i > 0, // second half of a two-part vowel
  }));
  // a stop is a moment of silence, then a burst
  return STOPS.has(sound) ? [{ mask: 0, ms: 50 }, ...steps] : steps;
}

/** Sentence -> {words: [{text, steps}], timeline: [{mask, ms}], unknown: [word]} */
export function toScore(sentence, dictionary) {
  const words = [];
  const unknown = [];
  const timeline = [];
  const tokens =
    sentence.replaceAll("’", "'").match(/[\p{L}\p{M}\p{N}']+|[.?!,;:]/gu) ?? [];
  for (const token of tokens) {
    if (/^[.?!,;:]$/.test(token)) {
      if (timeline.length) timeline.at(-1).ms = 300;
      continue;
    }
    const lower = token.toLowerCase();
    const bare = lower.replace(/^'+|'+$/g, "");
    if (!bare) continue;
    const key = [lower, bare].find((k) => Object.hasOwn(dictionary, k));
    if (!key) {
      unknown.push(token);
      continue;
    }
    const steps = dictionary[key].split("#")[0].trim().split(" ").flatMap(stepsFor);  // entries may end "# note"
    words.push({ text: token, steps });
    timeline.push(...steps, { mask: 0, ms: 120 });
  }
  return { words, timeline, unknown };
}
