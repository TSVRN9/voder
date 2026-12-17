<script>
  import workletUrl from "./voder-worklet.js?worker&url";
  import { EXAMPLE, SPELLING, toScore } from "./text.js";
  import { sounds } from "./sounds.js";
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
  const VOWELS = new Set(["AA", "AE", "AH", "AO", "AW", "AY", "EH", "ER", "EY", "IH", "IY", "OW", "OY", "UH", "UW"]);
  const CHART = Object.keys(EXAMPLE).sort((a, b) => SPELLING[a].localeCompare(SPELLING[b]));
  const GROUPS = [
    ["Vowels", CHART.filter((s) => VOWELS.has(s))],
    ["Consonants", CHART.filter((s) => !VOWELS.has(s))],
  ];

  let dictionary;
  let input = $state(LESSONS[0]);
  let error = $state("");
  // raw: steps are compared by identity and posted to the worklet
  let score = $state.raw({ words: [], timeline: [] });
  let current = $state.raw(null); // step being heard or practised
  let progress = $state("");
  let mode = $state(null); // null | "hear" | "practice"
  let practice; // {steps, at, armed}
  let held = $state(0); // bit 0-9 keys, 10 wrist bar
  let onScreen = $state(false); // the on-screen console and practice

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
    if (!onScreen || e.ctrlKey || e.metaKey || e.altKey || e.target.matches("textarea")) return;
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
  function fingers(mask) {
    const pressed = KEYS.filter((_, i) => (mask >> i) & 1).map(([, k]) => k);
    if (mask & BAR) pressed.push("wrist bar");
    return pressed.join(" ");
  }

  const follow = (step) => (card) => {
    if (step === current) card.scrollIntoView({ block: "nearest" });
  };

  // quiet: while typing, follow along only when every word is known
  function load(text, quiet = false) {
    if (!dictionary) return;
    const next = toScore(text, dictionary);
    if (quiet && (next.unknown.length || !next.words.length)) return;
    stop();
    error = next.unknown.length
      ? `Not in the dictionary: ${next.unknown.join(", ")}. Respell with ordinary words.`
      : "";
    if (!next.words.length) return;
    score = next;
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

  function sound(masks) {
    stop();
    send({ play: masks.map((mask) => ({ mask, ms: 400 })) });
  }

  function toggleScreen() {
    if (mode === "practice") stop();
    onScreen = !onScreen;
    blur();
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
    document.activeElement.blur(); // so the letter keys play
  }
  // Enter shows the fingering; the sentence wraps instead of breaking lines
  function enter(e) {
    if (e.key !== "Enter") return;
    e.preventDefault();
    e.currentTarget.form.requestSubmit();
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
{#snippet hands(mask)}
  <span class="hands">
    {#each HANDS as hand}
      <span class="hand">
        {#each hand as i}
          <i class={{ on: (mask >> i) & 1 }} style:--c={COLORS[i]}></i>
        {/each}
      </span>
    {/each}
    <i class={["wrist", { on: mask & BAR }]}></i>
  </span>
{/snippet}

<header>
  <h1>Voder fingering chart</h1>
  <a href="#sounds">Index</a>
</header>
<main>
  <form onsubmit={submit}>
    <textarea
      bind:value={input}
      class={{ long: input.length > 30 }}
      aria-label="Sentence"
      placeholder="Type a sentence"
      autocomplete="off"
      spellcheck="false"
      rows="1"
      maxlength="200"
      oninput={() => load(input, true)}
      onkeydown={enter}
    ></textarea>
    <button>Show fingering</button>
  </form>
  <p id="error" role="alert">{error}</p>
  <ul id="lessons" aria-label="Lessons">
    {#each LESSONS as text}
      <li><button type="button" onclick={() => { input = text; load(text); }}>{text}</button></li>
    {/each}
  </ul>

  <div id="score" class="sheet" role="group" aria-label="Fingering for the sentence">
    {#each score.words as word}
      <section class="word">
        <h2>{word.text.toLowerCase()}</h2>
        <div class="cards">
          {#each word.steps.filter((s) => s.mask) as step}
            <button
              type="button"
              class={["card", { now: step === current }]}
              aria-label="{SPELLING[step.sound]}: {fingers(step.mask)}"
              onclick={() => sound([step.mask])}
              {@attach follow(step)}
            >
              <b>{step.glide ? "→" : SPELLING[step.sound]}</b>
              {@render hands(step.mask)}
            </button>
          {/each}
        </div>
      </section>
    {/each}
  </div>

  <div class="transport">
    <button id="hear" type="button" disabled={!ready} onclick={hear}>{mode === "hear" ? "Stop" : "Hear it"}</button>
    <button id="screen" type="button" aria-expanded={onScreen} aria-controls="console" onclick={toggleScreen}>Play on screen</button>
    {#if onScreen}
      <button id="practice" type="button" disabled={!ready} onclick={startPractice}>{mode === "practice" ? "Stop" : "Practice"}</button>
      <output id="progress">{progress}</output>
    {/if}
  </div>

  {#if onScreen}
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
  {/if}

  <section id="sounds" class="sheet" aria-labelledby="sounds-title">
    <h2 id="sounds-title">Index</h2>
    {#each GROUPS as [name, group]}
      <h3>{name}</h3>
      <div class="chart">
        {#each group as s}
          <button
            type="button"
            class="sound"
            aria-label="{SPELLING[s]} as in {EXAMPLE[s]}: {sounds[s].map(fingers).join(', then ')}"
            onclick={() => sound(sounds[s])}
          >
            <b>{SPELLING[s]}</b>
            <small>{EXAMPLE[s]}</small>
            <span class="chords">
              {#each sounds[s] as mask, i}
                {#if i}<span class="then">→</span>{/if}
                {@render hands(mask)}
              {/each}
            </span>
          </button>
        {/each}
      </div>
    {/each}
  </section>

</main>
<footer>
  <a href="https://github.com/TSVRN9/voder">Source</a>
  <a href="cmudict-LICENSE.txt">Pronouncing dictionary license</a>
</footer>
