<script>
  import workletUrl from "./voder-worklet.js?worker&url";
  import { SPELLING, toScore } from "./text.js";
  import { BAR } from "./voder.js";

  // from the Bell Labs demonstration
  const LESSONS = [
    "She saw me.",
    "Who saw you?",
    "Whom did she see?",
    "Good evening, radio audience.",
  ];
  const KEYS = [
    ["KeyA", "A"], ["KeyS", "S"], ["KeyD", "D"], ["KeyF", "F"], ["KeyV", "V"],
    ["KeyN", "N"], ["KeyJ", "J"], ["KeyK", "K"], ["KeyL", "L"], ["Semicolon", ";"],
  ];
  const COLORS = [
    "#e5383b", "#f3722c", "#f8961e", "#f9c22b", "#90be3d",
    "#2fbf71", "#1fb5ad", "#2d9cdb", "#6c7ae0", "#a866d9",
  ];
  const HANDS = [[0, 1, 2, 3, 4], [5, 6, 7, 8, 9]];

  let dictionary;
  let sentence = $state(LESSONS[0]);
  let input = $state("");
  let error = $state("");
  // raw: steps are compared by identity and posted to the worklet
  let score = $state.raw({ words: [], timeline: [] });
  let current = $state.raw(null); // step being heard or practised
  let progress = $state("");
  let mode = $state(null); // null | "hear" | "practice"
  let practice; // {steps, at, armed}
  let held = $state(0); // bit 0-9 keys, 10 wrist bar

  const ready = $derived(score.words.length > 0);
  const target = $derived(current?.mask ?? 0);

  // ---- audio ----
  let node;
  let starting;
  const audio = () =>
    (starting ??= (async () => {
      const context = new AudioContext({ sampleRate: 32000 }); // the board's rate
      await context.audioWorklet.addModule(workletUrl);
      node = new AudioWorkletNode(context, "voder", { outputChannelCount: [1] });
      node.connect(context.destination);
      node.port.onmessage = ({ data }) => playing(data.step);
      return context;
    })()).then((context) => context.resume());

  const send = async (message) => {
    await audio();
    node.port.postMessage(message);
  };

  // ---- console keys ----
  const sources = new Map(); // key code or pointer id -> bit

  const playable = (bit) => (button) => {
    button.addEventListener("pointerdown", (e) => {
      e.preventDefault(); // keep focus off, so Space stays the wrist bar
      button.setPointerCapture(e.pointerId);
      hold(e.pointerId, bit);
    });
    for (const type of ["pointerup", "pointercancel", "lostpointercapture"])
      button.addEventListener(type, (e) => release(e.pointerId));
  };

  function hold(source, i) {
    sources.set(source, i);
    changed();
  }
  function release(source) {
    if (sources.delete(source)) changed();
  }
  function changed() {
    const next = [...sources.values()].reduce((m, i) => m | (1 << i), 0);
    if (next === held) return;
    held = next;
    send({ keys: held });
    if (mode === "practice") check();
  }

  function keydown(e) {
    if (e.key === "Escape") return stop();
    if (e.ctrlKey || e.metaKey || e.altKey || e.target.matches("input")) return;
    // Space still presses a button or link reached with Tab
    if (e.code === "Space" && e.target.closest("button, a")) return;
    const i = e.code === "Space" ? 10 : KEYS.findIndex(([code]) => code === e.code);
    if (i < 0) return;
    e.preventDefault();
    if (!e.repeat) hold(e.code, i);
  }
  // after a mouse click, don't leave focus where Space would press it again
  function click(e) {
    if (e.detail) e.target.closest("button")?.blur();
  }
  function blur() {
    sources.clear();
    changed();
  }

  // ---- fingering guide ----
  function label(step) {
    const pressed = KEYS.filter((_, i) => (step.mask >> i) & 1).map(([, k]) => k);
    if (step.mask & BAR) pressed.push("wrist bar");
    return `${SPELLING[step.sound]}: ${pressed.join(" ")}`;
  }

  const follow = (step) => (card) => {
    if (step === current) card.scrollIntoView({ block: "nearest" });
  };

  function load(text) {
    if (!dictionary) return;
    stop();
    const next = toScore(text, dictionary);
    error = next.unknown.length
      ? `Not in the dictionary: ${next.unknown.join(", ")}. Respell with ordinary words.`
      : "";
    if (!next.words.length) return;
    score = next;
    sentence = text;
    progress = "";
  }

  // ---- hear and practice ----
  function stop() {
    if (!mode) return;
    if (mode === "hear") send({ stop: true });
    mode = null;
    current = null;
    progress = "";
  }

  function playing(index) {
    if (mode !== "hear") return;
    if (index === null) return stop();
    current = score.timeline[index];
  }

  function hear() {
    const wasHearing = mode === "hear";
    stop();
    if (wasHearing) return;
    mode = "hear";
    send({ play: score.timeline.map(({ mask, ms }) => ({ mask, ms })) });
  }

  function startPractice() {
    const wasPractising = mode === "practice";
    stop();
    if (wasPractising) return;
    mode = "practice";
    practice = { steps: score.timeline.filter((s) => s.mask), at: 0, armed: true };
    audio();
    prompt();
  }

  function prompt() {
    current = practice.steps[practice.at];
    progress = `${practice.at + 1} of ${practice.steps.length}`;
  }

  function check() {
    if ((held & ~BAR) === 0) practice.armed = true; // the bar may stay down
    const want = practice.steps[practice.at].mask;
    if (held !== want) return;
    // the same chord twice running must be let go in between
    if (!practice.armed && practice.steps[practice.at - 1].mask === want) return;
    practice.armed = false;
    if (++practice.at < practice.steps.length) return prompt();
    stop();
    progress = "Done";
  }

  // ---- lessons and typing ----
  function submit(e) {
    e.preventDefault();
    const text = input.trim();
    if (!text) return;
    load(text);
    e.currentTarget.querySelector("input").blur(); // so the letter keys play
  }

  import("cmu-pronouncing-dictionary").then(
    (module) => {
      dictionary = module.dictionary;
      load(input.trim() || LESSONS[0]);
    },
    () => (error = "The dictionary did not load. Reload the page."),
  );
</script>

<svelte:window onkeydown={keydown} onkeyup={(e) => release(e.code)} onclick={click} onblur={blur} />

<!-- two hands of five keys and the wrist bar, filled where you press -->
{#snippet card(step)}
  <div class={["card", { now: step === current }]} role="img" aria-label={label(step)} {@attach follow(step)}>
    <span>{step.glide ? "→" : SPELLING[step.sound]}</span>
    <div class="hands">
      {#each HANDS as hand}
        <div class="hand">
          {#each hand as i}
            <i class={{ on: (step.mask >> i) & 1 }} style:--c={COLORS[i]}></i>
          {/each}
        </div>
      {/each}
      <i class={["wrist", { on: step.mask & BAR }]}></i>
    </div>
  </div>
{/snippet}

<main>
  <h1 id="sentence" class={{ long: sentence.length > 30 }}>{sentence}</h1>

  <form id="form" onsubmit={submit}>
    <input id="input" bind:value={input} aria-label="Sentence" placeholder="Type a sentence" autocomplete="off" maxlength="200" />
    <button>Show fingering</button>
  </form>
  <p id="error" role="alert">{error}</p>
  <ul id="lessons" aria-label="Lessons">
    {#each LESSONS as text}
      <li><button type="button" onclick={() => load(text)}>{text}</button></li>
    {/each}
  </ul>

  <div id="score" role="group" aria-label="Fingering guide">
    {#each score.words as word}
      <section class="word">
        <h2>{word.text.toLowerCase()}</h2>
        <div class="cards">
          {#each word.steps.filter((s) => s.mask) as step}
            {@render card(step)}
          {/each}
        </div>
      </section>
    {/each}
  </div>
  <div class="transport">
    <button id="hear" type="button" disabled={!ready} onclick={hear}>{mode === "hear" ? "Stop" : "Hear it"}</button>
    <button id="practice" type="button" disabled={!ready} onclick={startPractice}>{mode === "practice" ? "Stop" : "Practice"}</button>
    <output id="progress">{progress}</output>
  </div>

  <div id="console" role="group" aria-label="Voder buttons">
    {#each HANDS as hand}
      <div class="hand">
        {#each hand as i}
          <button
            type="button"
            class={["key", { down: (held >> i) & 1, target: (target >> i) & 1 }]}
            style:--c={COLORS[i]}
            {@attach playable(i)}
          >
            <b>{KEYS[i][1]}</b>
          </button>
        {/each}
      </div>
    {/each}
    <button type="button" class={["bar", { down: held & BAR, target: target & BAR }]} {@attach playable(10)}>
      <b>Wrist bar</b>
      <small>Space</small>
    </button>
  </div>
</main>
<footer>
  <a href="https://github.com/TSVRN9/voder">Source</a>
  <a href="cmudict-LICENSE.txt">Pronouncing dictionary license</a>
</footer>
