# `make` exports every part to out/, `make check` runs the collision checks,
# `make views` renders the assembly. Needs OpenSCAD 2021+.
SCAD = openscad --hardwarnings -q
LASER = base cheek deck lip rail pedal_base
PRINT = key_pinky key_ring key_middle key_index key_thumb switch_bed \
        center_block wrist_bar treadle pedal_cheek_left pedal_cheek_right
SRC = $(wildcard *.scad)

all: $(LASER:%=out/%.svg) $(PRINT:%=out/%.stl)

out/%.svg: $(SRC)
	@mkdir -p out
	$(SCAD) -D 'part="$*"' -o $@ export.scad
out/%.stl: $(SRC)
	@mkdir -p out
	$(SCAD) -D 'part="$*"' -o $@ export.scad

# each pair must come out empty
check: $(SRC)
	@mkdir -p out
	@for i in 0 1 2 3 4 5 6 7; do \
	  openscad --hardwarnings -D pair=$$i -o out/check.stl check.scad 2>&1 | \
	    grep -q "object is empty" || { echo "check.scad pair $$i: parts collide"; exit 1; }; \
	done; rm -f out/check.stl; echo "no collisions"

VIEW = openscad --hardwarnings --render --imgsize=1600,1000 --colorscheme=Tomorrow --autocenter --viewall
views: $(SRC)
	@mkdir -p out
	$(VIEW) --camera=0,0,0,55,0,25,0 -o out/view_front.png assembly.scad
	$(VIEW) --camera=0,0,0,60,0,200,0 -D deck=false -o out/view_back.png assembly.scad
	$(VIEW) --camera=0,0,0,90,0,270,0 -D section=true -o out/view_section.png assembly.scad
	$(VIEW) --camera=0,0,0,90,0,270,0 -D section=true -D pressed=true -o out/view_section_pressed.png assembly.scad

.PHONY: all check views

# every laser panel and its copies, packed onto laser-bed sheets with hairline cuts: out/sheet*.svg
sheets: $(LASER:%=out/%.svg) sheets.py
	python3 sheets.py
.PHONY: sheets

# every printed part, packed onto plates: out/plates.3mf
plates: $(PRINT:%=out/%.stl) plates.py
	python3 plates.py

# how each mechanism works: out/guide.pdf
guide: $(SRC) guide.py shots.py
	uv run --with reportlab python guide.py
# picture-book assembly, step by step: out/instructions.pdf
instructions: $(SRC) instructions.py shots.py
	uv run --with reportlab --with pillow --with numpy python instructions.py
.PHONY: guide instructions plates
