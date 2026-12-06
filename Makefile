# Host build of the dsp code: `make run` writes out.wav
out.wav: native/host
	./native/host

native/host: native/main.cpp lib/dsp.cpp include/dsp.h
	g++ -std=c++17 -Wall -Wdouble-promotion -Iinclude $< lib/dsp.cpp -o $@

run: out.wav
.PHONY: run
