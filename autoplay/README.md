> **Note:** Most of the contents in here are written by AI. This is just a fun little addon to the rest of the project. It trains a 2 layer GRU to play the voder based on TTS clips, and then renders songs using TTS + GRU + vocal effects like pitch sliding, vibrato, etc
# Voder demo songs

"Auld Lang Syne", "When Twilight Shadows Deepen" and "Daisy Bell", sung by the
Voder.

```
make run && aplay out.wav   # hear them on the laptop
make test
```

## Female voice

`make female` writes `out_female.wav` and `songs/songs_female.h` (same array
names as `songs.h`, so include one or the other). The first run trains
`model_female.pt`.

## Wiring them into firmware

`include/player.h` has the interface and `songs/songs.h` the data (in flash).
Add `-Iautoplay/include -Iautoplay/songs` to `build_flags`; `dsp.cpp` is
already built by the root project.

```cpp
#include "songs.h" // pulls in player.h

autoplay::Player player(fs);
autoplay::Looper song(demoSongs, demoSongsLen);

song.restart();                       // start from the top
song.fill(player, block, numSamples); // floats in -1..1, ready for toDuty()
```

To drive it yourself instead: `player.setPitch(hz)`,
`player.setVoicing(0 hiss .. 1 buzz)`, `player.setGain(band, g)`, then
`player.nextSample()`.

## Changing a song

Edit a score in `songs/` (syllable, note, beats, `rest beats` or `breath beats`; list new
songs in the Makefile), then:

```
uv run train/voder_ml.py train   # once; writes model.pt (not in git)
make song                        # writes songs/songs.h
```
