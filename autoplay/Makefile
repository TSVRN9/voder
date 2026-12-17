# laptop playback of the board's demo song: `make run` writes out.wav
SCORES = songs/auld_lang_syne.txt songs/twilight_shadows.txt songs/daisy_bell.txt
CXXFLAGS = -std=c++17 -O2 -Wall -Wdouble-promotion -Iinclude -I../include

host/render: host/render.cpp include/player.h songs/songs.h ../lib/dsp.cpp ../lib/voder.cpp ../include/*.h
	g++ $(CXXFLAGS) $(filter %.cpp,$^) -o $@

run: host/render
	./host/render
test: host/render
	./host/render test
	uv run train/voder_ml.py test
# rebuild songs/songs.h from the score
song:
	uv run train/voder_ml.py song $(SCORES)
# same songs with the female model: `make female` writes out_female.wav
female: model_female.pt
	uv run train/voder_ml.py --female song $(SCORES)
	g++ $(CXXFLAGS) -DSONGS_H='"../songs/songs_female.h"' -DOUT='"out_female.wav"' host/render.cpp ../lib/dsp.cpp ../lib/voder.cpp -o host/render_female
	./host/render_female
model_female.pt:
	uv run train/voder_ml.py --female train
# abbreviated demo: `make short` writes out_short.wav
short:
	uv run train/voder_ml.py --short song songs/daisy_bell_fast.txt songs/machine_love.txt songs/twilight_shadows_short.txt
	g++ $(CXXFLAGS) -DSONGS_H='"../songs/songs_short.h"' -DOUT='"out_short.wav"' host/render.cpp ../lib/dsp.cpp ../lib/voder.cpp -o host/render_short
	./host/render_short
.PHONY: run test song female short
