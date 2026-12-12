# Host simulation of the firmware and output circuit: `make run` writes out.wav
out.wav: native/host
	./native/host

native/host: native/main.cpp lib/dsp.cpp lib/voder.cpp include/*.h
	g++ -std=c++17 -O2 -Wall -Wdouble-promotion -Iinclude $(filter %.cpp,$^) -o $@

run: out.wav
.PHONY: run
