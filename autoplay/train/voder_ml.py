# /// script
# requires-python = ">=3.12"
# dependencies = ["torch", "numpy", "scipy"]
# [[tool.uv.index]]
# name = "torch-cpu"
# url = "https://download.pytorch.org/whl/cpu"
# explicit = true
# [tool.uv.sources]
# torch = { index = "torch-cpu" }
# ///
"""Turns speech audio into Voder controls.

  train            learn the 10 band gains from espeak-ng audio -> model.pt
  song SCORE...    scores, in playing order -> songs/songs.h
  test             check the torch filterbank against the C++ player

Add --female to train and sing with espeak-ng's female voices, an octave up
(model_female.pt, songs/songs_female.h).
Add --short to write songs/songs_short.h instead, leaving the full demo alone.
"""

import io
import itertools
import random
import subprocess
import sys
import warnings
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import torch
from scipy.io import wavfile
from scipy.signal import lfilter, resample_poly

ROOT = Path(__file__).resolve().parent.parent
FEMALE = "--female" in sys.argv
if FEMALE:
    sys.argv.remove("--female")
SUFFIX = "_female" if FEMALE else ""
SHORT = "--short" in sys.argv
if SHORT:
    sys.argv.remove("--short")
MODEL = ROOT / f"model{SUFFIX}.pt"
OCTAVES = 1 if FEMALE else 0  # note: holy sexual dimorphism
FS, HOP, NFFT = 32000, 320, 1024
MAX_GAIN = 8.0  # must match maxGain in include/player.h
EDGES = [50, 225, 450, 700, 1000, 1400, 2000, 2700, 3800, 5400, 7500]
VOICE = "en-gb-scotland"
# intake of breath: soft mid-high hiss
BREATH = 0.04 * np.array([0, 0, 0.2, 0.5, 0.8, 1.0, 0.9, 0.7, 0.4, 0.1])
# espeak streams WAV with a placeholder length in the header
warnings.filterwarnings("ignore", category=wavfile.WavFileWarning)


def band_coeffs():
    for lo, hi in itertools.pairwise(EDGES):
        fc = (lo * hi) ** 0.5
        w0 = 2 * np.pi * fc / FS
        alpha = np.sin(w0) / (2 * fc / (hi - lo))
        yield (
            np.array([alpha, 0, -alpha]),
            np.array([1 + alpha, -2 * np.cos(w0), 1 - alpha]),
        )


def responses():
    z = np.exp(-2j * np.pi * np.arange(NFFT // 2 + 1) / NFFT)
    zs = np.stack([z**0, z, z**2])
    return torch.tensor(
        np.stack([(b @ zs) / (a @ zs) for b, a in band_coeffs()], 1),
        dtype=torch.complex64,
    )


def filterbank(n=48):
    """Triangular mel bands, so the loss compares spectral envelopes, not harmonics."""
    mel = lambda f: 2595 * np.log10(1 + f / 700)
    pts = 700 * (10 ** (np.linspace(mel(60), mel(8000), n + 2) / 2595) - 1)
    f = np.arange(NFFT // 2 + 1) * FS / NFFT
    w = [
        np.maximum(0, np.minimum((f - a) / (b - a), (c - f) / (c - b)))
        for a, b, c in zip(pts, pts[1:], pts[2:])
    ]
    w = np.stack(w)
    return torch.tensor(w / w.sum(1, keepdims=True), dtype=torch.float32)


H, FB = responses(), filterbank()


def stft(x):
    x = torch.as_tensor(x, dtype=torch.float32)
    return torch.stft(
        x, NFFT, HOP, window=torch.hann_window(NFFT), center=True, return_complex=True
    ).T  # frames x bins


def logmel(power):
    return torch.log(power @ FB.T + 1e-2)


def speak(text, speed=150, pitch=50, voice=VOICE + ("+f3" if FEMALE else "")):
    wav = subprocess.run(
        [
            "espeak-ng",
            "-v",
            voice,
            "-s",
            str(speed),
            "-p",
            str(pitch),
            "--stdout",
            f"[[{text}]]",
        ],
        capture_output=True,
        check=True,
    ).stdout
    rate, x = wavfile.read(io.BytesIO(wav))
    x = resample_poly(x.astype(np.float64), FS, rate)
    loud = np.flatnonzero(np.abs(x) > 0.01 * np.abs(x).max())
    x = x[loud[0] : loud[-1] + 1]  # trim silence
    return (0.5 * x / np.abs(x).max()).astype(np.float32)


def pitch_and_voicing(x):
    """Per frame, by autocorrelation: (f0 in Hz, periodicity mapped to 0..1)."""
    n = len(x) // HOP + 1
    frames = np.lib.stride_tricks.sliding_window_view(np.pad(x, NFFT // 2), NFFT)[
        ::HOP
    ][:n]
    frames = frames - frames.mean(1, keepdims=True)
    ac = np.fft.irfft(np.abs(np.fft.rfft(frames, 2 * NFFT)) ** 2)[:, :NFFT]
    lo, hi = FS // 500, FS // 60
    lag = lo + ac[:, lo:hi].argmax(1)
    peak = ac[np.arange(n), lag] / (ac[:, 0] + 1e-9) * NFFT / (NFFT - lag)
    return FS / lag, np.clip((peak - 0.3) / 0.3, 0, 1).astype(np.float32)


def sawtooth(f0):
    """Per sample, with the same PolyBLEP edge smoothing as dsp::SawtoothOscillator."""
    dt = f0 / FS
    t = np.concatenate([[0], np.cumsum(dt)[:-1]]) % 1
    x = 2 * t - 1
    a, b = t < dt, t > 1 - dt
    u, w = t[a] / dt[a], (t[b] - 1) / dt[b]
    x[a] -= u + u - u * u - 1
    x[b] -= w * w + w + w + 1
    return x


def sources(f0):
    """Buzz and hiss spectra with the same pitch track the board will use."""
    n = (len(f0) - 1) * HOP
    noise = np.random.default_rng(0).uniform(-1, 1, n)
    return stft(sawtooth(np.repeat(f0, HOP)[:n])), stft(noise)


def prepare(x):
    f0, v = pitch_and_voicing(x)
    buzz, hiss = sources(f0)
    vt = torch.from_numpy(v)[:, None]
    target = logmel(stft(x).abs() ** 2)
    feats = torch.cat([target / 5, vt], 1)
    return feats, vt * buzz + (1 - vt) * hiss, target, f0, v


def loss_fn(gains, src, target):
    y = (gains.to(torch.complex64) @ H.T) * src
    return (logmel(y.abs() ** 2) - target).abs().mean()


class Operator(torch.nn.Module):
    def __init__(self):
        super().__init__()
        self.gru = torch.nn.GRU(49, 96, 2, batch_first=True, bidirectional=True)
        self.out = torch.nn.Linear(192, 10)

    def forward(self, feats):
        return torch.nn.functional.softplus(self.out(self.gru(feats)[0]) - 2)


def fit(src, target, steps=300):
    """No network: optimize one clip's gains directly. The best the bands can do."""
    p = torch.full((len(target), 10), -2.0, requires_grad=True)
    opt = torch.optim.Adam([p], 0.1)
    for _ in range(steps):
        opt.zero_grad()
        loss = loss_fn(torch.nn.functional.softplus(p), src, target)
        loss.backward()
        opt.step()
    return loss.item()


PHONES_C = [
    "p",
    "b",
    "t",
    "d",
    "k",
    "g",
    "f",
    "v",
    "T",
    "D",
    "s",
    "z",
    "S",
    "Z",
    "h",
    "m",
    "n",
    "N",
    "l",
    "r",
    "w",
    "j",
    "tS",
    "dZ",
]
PHONES_V = [
    "i:",
    "I",
    "eI",
    "E",
    "a",
    "a:",
    "aa",
    "0",
    "O:",
    "oU",
    "U",
    "u:",
    "V",
    "3:",
    "@",
    "aI",
    "aU",
    "OI",
    "i@",
    "e@",
    "O@",
]


def random_clip(seed):
    r = random.Random(seed)
    text = " ".join(
        r.choice(PHONES_C + [""])
        + "'"
        + r.choice(PHONES_V)
        + r.choice(PHONES_C + [""] * 12)
        for _ in range(r.randint(1, 5))
    )
    speed, pitch, voice = (
        r.randint(80, 200),
        r.randint(10, 80),
        r.choice([VOICE, "en-us", "en-gb"]),
    )
    if FEMALE:
        voice += r.choice(["+f1", "+f2", "+f3", "+f4"])
    return prepare(speak(text, speed, pitch, voice))[:3]


def train(clips=3000, epochs=40, length=100):
    torch.manual_seed(0)
    with ThreadPoolExecutor(8) as pool:
        data = list(pool.map(random_clip, range(clips)))
    held, data = data[:20], data[20:]
    # one long stream per tensor, cut into fixed-length training windows
    cat = [torch.cat([d[i] for d in data]) for i in range(3)]
    n = len(cat[0]) // length
    feats, src, target = [c[: n * length].reshape(n, length, -1) for c in cat]
    print(f"{n * length / 100 / 60:.0f} min of audio", flush=True)

    model = Operator()
    opt = torch.optim.Adam(model.parameters(), 3e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
    for epoch in range(epochs):
        total = 0
        for idx in torch.randperm(n).split(16):
            opt.zero_grad()
            loss = loss_fn(model(feats[idx]), src[idx], target[idx])
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            total += loss.item() * len(idx)
        sched.step()
        with torch.no_grad():
            val = np.mean([loss_fn(model(f[None])[0], s, t).item() for f, s, t in held])
        print(f"epoch {epoch}: train {total / n:.3f} unseen {val:.3f}", flush=True)
        torch.save(model.state_dict(), MODEL)
    best = np.mean([fit(s, t) for _, s, t in held])
    print(f"unseen clips: model {val:.3f}, direct fit {best:.3f}")


# --- singing -----------------------------------------------------------------


def note_hz(name, transpose=0):
    semis = {"C": -9, "D": -7, "E": -5, "F": -4, "G": -2, "A": 0, "B": 2}[name[0]]
    semis += {"#": 1, "b": -1}.get(name[1], 0) + transpose
    return 440 * 2 ** ((semis + 12 * (int(name[-1]) - 4)) / 12)


def read_score(path):
    """[(syllable, [(hz, frames), ...]), ...]"""
    notes, spb, transpose = [], 100 * 60 / 90, 0  # spb = frames per beat
    for line in Path(path).read_text().splitlines():
        parts = line.split()
        if not parts or line.startswith("#"):
            continue
        if parts[0] == "tempo":
            spb = 100 * 60 / float(parts[1])
        elif parts[0] == "transpose":
            transpose = int(parts[1])
        elif parts[0] in ("rest", "breath"):  # no new note: keep the last pitch
            notes.append(
                (parts[0], [(notes[-1][1][-1][0], round(float(parts[1]) * spb))])
            )
        else:
            syl, note, beats = parts
            sound = (note_hz(note, transpose), round(float(beats) * spb))
            if syl == "-":
                notes[-1][1].append(sound)
            else:
                notes.append((syl, [sound]))
    return notes


def syllable(text, model):
    """Controls for one spoken syllable, and where its vowel starts and holds."""
    if text in ("rest", "breath"):
        return np.zeros((1, 10)), np.ones(1), 0, 0
    x = speak(text)
    feats, _, _, _, v = prepare(x)
    with torch.no_grad():
        gains = model(feats[None])[0].numpy()
    frames = np.lib.stride_tricks.sliding_window_view(np.pad(x, HOP), 2 * HOP)[::HOP][
        : len(v)
    ]
    rms = np.sqrt((frames**2).mean(1))
    loud = (rms > 0.5 * (rms * (v > 0.5)).max()) & (v > 0.5)
    start = stop = int(np.argmax(rms * loud))
    while start > 0 and loud[start - 1]:
        start -= 1
    while stop < len(v) - 1 and loud[stop + 1]:
        stop += 1
    hold = start + int(0.4 * (stop - start))
    return gains, v, start, hold


def render_controls(notes, model):
    sylls = [syllable(s, model) for s, _ in notes]
    onsets = [s[2] for s in sylls] + [0]
    # silence before the first beat for the first consonant
    lead = onsets[0]
    total = lead + sum(n for _, pitches in notes for _, n in pitches)
    gains, voicing = np.zeros((total, 10)), np.ones(total)

    beat = lead
    for i, ((gs, v, start, hold), (name, pitches)) in enumerate(zip(sylls, notes)):
        length = sum(n for _, n in pitches)
        begin = beat - start  # consonants go before the beat
        room = max(length - onsets[i + 1] + start, len(v) // 2)
        idx = np.arange(len(v))
        if room >= len(v):  # stretch: repeat the vowel frame
            idx = np.insert(idx, hold, np.full(room - len(v), hold))
        else:
            idx = idx[np.linspace(0, len(v) - 1, room).round().astype(int)]
        gains[begin : begin + room] = gs[idx]
        voicing[begin : begin + room] = v[idx]
        if name == "breath":
            gains[begin : begin + room] = np.hanning(room)[:, None] * BREATH
            voicing[begin : begin + room] = 0
        beat += length
    return gains, voicing, pitch_track(notes, lead, total)


def pitch_track(notes, lead, total):
    flat = [p for _, pitches in notes for p in pitches]
    cents = np.zeros(total)
    at, prev = 0, 1200 * np.log2(flat[0][0])
    for k, (hz, n) in enumerate(flat):
        a = 0 if k == 0 else at + lead - 3  # glide centred on the beat
        b = total if k == len(flat) - 1 else at + lead + n - 3
        c = 1200 * np.log2(hz)
        t = np.arange(b - a)
        glide = np.clip(t / 6, 0, 1)
        cents[a:b] = prev + (c - prev) * (0.5 - 0.5 * np.cos(np.pi * glide))
        if n >= 60:  # vibrato on long notes, fading in
            cents[a:b] += (
                30 * np.clip((t - 25) / 25, 0, 1) * np.sin(2 * np.pi * 5.5 * t / 100)
            )
        at, prev = at + n, c
    return 2 ** (cents / 1200)


def peak_of(gains, voicing, f0):
    """Sample-accurate peak of what player.h will produce."""

    def smooth(t, k, y0):
        return lfilter(
            [0, k], [1, k - 1], t, axis=0, zi=np.full((1,) + t.shape[1:], y0)
        )[0]

    n = len(f0) * HOP
    g = smooth(np.repeat(gains, HOP, 0), 0.003, 0.0)
    v = smooth(np.repeat(voicing, HOP), 0.01, 1.0)
    src = v * sawtooth(np.repeat(f0, HOP)) + (1 - v) * np.random.default_rng(0).uniform(
        -1, 1, n
    )
    return np.abs(
        sum(lfilter(b, a, src) * g[:, i] for i, (b, a) in enumerate(band_coeffs()))
    ).max()


def song(*scores):
    model = Operator()
    model.load_state_dict(torch.load(MODEL))
    parts, starts = [], []
    for score in scores:
        gains, voicing, f0 = render_controls(read_score(score), model)
        f0 = f0 * 2**OCTAVES
        gains *= 0.85 / peak_of(gains, voicing, f0)
        if parts:  # 2 s of silence between songs
            parts.append((np.zeros((200, 10)), np.ones(200), np.full(200, f0[0])))
        starts.append(sum(len(p[0]) for p in parts))
        parts.append((gains, voicing, f0))
    gains, voicing, f0 = [np.concatenate(c) for c in zip(*parts)]
    assert gains.max() <= MAX_GAIN, "raise MAX_GAIN here and maxGain in player.h"
    g = np.round(np.sqrt(gains / MAX_GAIN) * 255).astype(int)
    rows = [
        f"{{{{{','.join(map(str, gr))}}},{round(v * 255)},{round(f * 10)}}},"
        for gr, v, f in zip(g, voicing, f0)
    ]
    out = f"songs/songs{'_short' if SHORT else ''}{SUFFIX}.h"
    (ROOT / out).write_text(
        "#pragma once\n// generated by train/voder_ml.py, do not edit\n"
        '#include "player.h"\n\nconstexpr autoplay::Frame demoSongs[] = {\n'
        + "\n".join(rows)
        + "\n};\nconstexpr int demoSongsLen = sizeof demoSongs / sizeof demoSongs[0];\n"
        + f"constexpr int demoSongStarts[] = {{{','.join(map(str, starts))}}};\n"
        + "constexpr int demoSongCount = sizeof demoSongStarts / sizeof demoSongStarts[0];\n"
    )
    print(f"{len(rows) / 100:.1f} s written to {out}")


def test():
    raw = subprocess.run(
        [ROOT / "host/render", "fixed"], capture_output=True, check=True
    ).stdout
    real = stft(np.frombuffer(raw, np.float32).copy())
    buzz, _ = sources(np.full(len(real), 110.0))
    model = (torch.arange(1, 11) * 0.1).to(torch.complex64) @ H.T * buzz
    a, b = [logmel(s[10:-10].abs() ** 2) for s in (real, model)]
    err = (a - b).abs().mean().item()
    print(f"torch vs C++ log-spectrum error: {err:.3f}")
    assert err < 0.1
    assert abs(note_hz("A4") - 440) < 1e-6 and abs(note_hz("C3") - 130.81) < 0.01
    assert note_hz("Fb5") == note_hz("E5") and note_hz("Eb5", -15) == note_hz("C4")
    for name, beats in (
        ("auld_lang_syne", 64),
        ("twilight_shadows", 130),
        ("daisy_bell", 94),
    ):
        got = 0.0
        for line in (ROOT / f"songs/{name}.txt").read_text().splitlines():
            w = line.split()
            if w and not line.startswith("#") and w[0] not in ("tempo", "transpose"):
                got += float(w[-1])
        assert abs(got - beats) < 0.01, (name, got)
    print("ok")


if __name__ == "__main__":
    cmd, *args = sys.argv[1:] or ["help"]
    {"train": train, "song": song, "test": test}.get(cmd, lambda: print(__doc__))(*args)
