#import "@preview/fletcher:0.5.8": diagram, edge, node
#import "@preview/cetz:0.4.2"
#import "@preview/wrap-it:0.1.1": wrap-content

#set page(paper: "us-letter", margin: 1in)
#set text(font: "Times New Roman", size: 12pt, lang: "en")
#set par(justify: true, first-line-indent: 0.5in)
#set heading(numbering: "1.")
#show heading: set block(above: 0.9em, below: 0.6em)

#let site = "https://voder.owenwang.dev/"


#place(top + right, dy: -0.45in, align(center)[
  #image("assets/qr.svg", width: 0.85in)
  #v(-0.8em)
  #text(9pt)[Fingering guide and more:\
    #link(site)]
])

#align(center)[
  #text(22pt, weight: "bold")[Voder]

  #v(-1.3em)
  #text(13pt)[Soumith Madadi #h(1.5em) Owen Wang]
]

#v(-0.6em)

// In the wrapped sections, replace #h(100%) with text: it runs beside the figure, then full width below it.

= The Voder // #footnote[H. Dudley, "The Carrier Nature of Speech," _Bell System Technical Journal_, vol. 19, no. 4, pp. 495--515, 1940.]

#grid(
  columns: (2.15in, 1fr),
  column-gutter: 0.2in,
  align: top,
  figure(
    // match the console photo's height; trims the foreground crowd
    box(clip: true, height: 2.12in, align(top, image("assets/voder-demo.jpg", width: 2.15in, height: 2.58in))),
  ),
  figure(
    // the negative inset crops off the scan's own "Fig. 8" caption
    box(clip: true, inset: (bottom: -0.27in), image("assets/voder-schematic.jpg", width: 100%)),
  ),
)

// The Voder's summary goes here
At the New York World's Fair in 1939, Bell Labs unveiled their research regarding encoding the human voice. These consisted of two demos: the vocoder and the voder. While the vocoder analyzes and compresses existing speech, the voder allows a skilled player to synthesize speech and even singing through use of the spectrum keys, pitch pedal, and wrist bar. The voder mimics each mechanism of human speech. A word starts in the chest with a breath as the carrier of information. Then, muscles in the mouth and vocal cords contract, encoding the message by carefully restricting and redirecting airflow. While the original voder consisted of vacuum tubes and analog circuits, we emulate many of the same characteristics using digital signal processing on the Arduino.

= Playing the Voder

Our implementation consists of 10 spectrum keys, a wrist bar, and a pedal for controlling pitch. Pressing down a key allows frequencies within a certain range to pass through, while pressing down and holding the wrist bar switches from "hiss" to "buzz." The pedal allows operators to speak with varied intonation and the ability to sing. Try speaking with the voder by following the diagram below:

#figure({
  // chords as the site plays them (site/src/sounds.js): bits 0-9 are the keys, 1024 is the wrist bar
  let words = (
    ("she", ("sh", 256), ("ee", 1153)),
    ("saw", ("s", 272), ("aw", 1156)),
    ("me", ("m", 1027), ("ee", 1153)),
  )
  let colors = (
    "#e5383b",
    "#f3722c",
    "#f8961e",
    "#f9c22b",
    "#90be3d",
    "#2fbf71",
    "#1fb5ad",
    "#2d9cdb",
    "#6c7ae0",
    "#a866d9",
  ).map(c => rgb(c))
  let chord(mask) = cetz.canvas(length: 1.14cm, {
    import cetz.draw: *
    for i in range(10) {
      let x = i * 0.19 + if i > 4 { 0.2 } else { 0 }
      // finger heights, thumbs lowest
      let y = (0.04, 0.1, 0.14, 0.08, -0.14, -0.14, 0.08, 0.14, 0.1, 0.04).at(i)
      let on = mask.bit-and(1.bit-lshift(i)) != 0
      rect((x, y), (x + 0.15, y + 0.57), radius: 0.07, stroke: 0.5pt + luma(120), fill: if on { colors.at(i) } else {
        white
      })
    }
    rect((0, -0.38), (2.06, -0.24), radius: 0.05, stroke: 0.5pt + luma(120), fill: if mask.bit-and(1024) != 0 {
      black
    } else { white })
  })
  grid(
    columns: 3,
    column-gutter: 0.22in,
    ..words.map(((word, ..steps)) => block(
      stroke: (top: 1pt + luma(150)),
      inset: (top: 3pt),
      {
        align(left, strong(word))
        v(-0.8em)
        grid(
          columns: 2, column-gutter: 0.14in, row-gutter: 4pt, align: center,
          ..steps.map(((name, _)) => text(10pt, name)),
          ..steps.map(((_, mask)) => chord(mask)),
        )
      },
    )),
  )
})

Colors indicate which keys to press, while black bars indicate usage of the wrist bar. Then, play each chord in succession from left to right to say the sentence. You may notice that this is hard! In fact, it took the female operators at Bell Labs over a year of dedicated practice. We've put together an interactive guide for saying your own sentences at the link in the top right corner. Additionally, we've created a "demo mode," which loads pre-programmed inputs and songs.

#pagebreak(weak: true)

= Signal Processing

#wrap-content(
  box(figure({
    set text(9pt)
    let box-in(c) = (fill: c.lighten(80%), stroke: 0.8pt + c)
    let (buzz, hiss, keys) = (orange.darken(10%), blue, green.darken(20%))
    diagram(
      node-stroke: 0.6pt,
      node-shape: rect,
      node-inset: 3.5pt,
      spacing: (5mm, 8mm),
      node((0, 0), align(center)[Buzz: sawtooth\ 75--300 Hz\ (pitch pedal)], name: <buzz>, ..box-in(buzz)),
      node((1, 0), align(center)[Hiss: xorshift32\ noise], name: <hiss>, ..box-in(hiss)),
      node((0.5, 1.2), align(center)[Voicing mix (wrist bar $v$)\ $x = v b + (1 - v) h$], name: <mix>),
      node((0.5, 2.1), [10 band-pass biquads, 50 Hz--7.5 kHz], name: <bank>),
      node((0.5, 3), [Gain per band (10 keys), sum], name: <sum>, ..box-in(keys)),
      node((0.5, 3.9), [PWM, \~ 9-bit audio at 32 kHz], name: <pwm>),
      edge(<buzz>, <mix>, "-|>", text(buzz)[sample $b$], label-side: center, stroke: 0.8pt + buzz),
      edge(<hiss>, <mix>, "-|>", text(hiss)[sample $h$], label-side: center, stroke: 0.8pt + hiss),
      edge(<mix>, <bank>, "-|>", $x$),
      edge(<bank>, <sum>, "-|>"),
      edge(<sum>, <pwm>, "-|>"),
    )
  })),
  align: top + right,
  column-gutter: 0.25in,
)[
  We used a double buffer and our own lightweight implementations for a sawtooth oscillator and PRNG noise. Since our buttons are digital, our values are always discrete (with some smoothing between transitions). However, the original, analog voder makes use of continuous values depending on key travel. Our implementation reflects this, supporting floating point values for per-band gain and the voicing mix, even though our physical interface doesn't support this. Our demo mode makes use of these intermediate values for better clarity. We chose to generate audio using PWM, two low-pass filters, and a DC blocker connected to the microphone input of a 3.5 mm jack. The PWM peripheral reads our buffers directly from memory.
  #h(100%)
]

= Construction

#wrap-content(
  box(width: 3.1in, figure(image("assets/voder.jpg", width: 100%))),
  align: top + right,
  column-gutter: 0.25in,
)[
  We made use of a diverse set of materials and techniques. The spectrum keys, wrist bar, and pitch pedal are 3D printed, while the enclosure is laser-cut cardboard held together by interlocking tabs and masking tape. Each key is attached to a metal rod, acting as a lever that pushes down on an array of micro buttons. Components are attached to the enclosure and base using nuts, washers, and bolts. Finally, to find a TRRS audio jack, we bought the cheapest earbuds we could find and stripped the wires.
  #h(100%)
]


= The Demo Song

#figure({
  let song = json("assets/demo.json")
  let n = song.frames.len()
  let colors = (
    "#e5383b",
    "#f3722c",
    "#f8961e",
    "#f9c22b",
    "#90be3d",
    "#2fbf71",
    "#1fb5ad",
    "#2d9cdb",
    "#6c7ae0",
    "#a866d9",
  ).map(c => rgb(c))
  set text(8pt)
  cetz.canvas(length: 1in, {
    import cetz.draw: *
    let (w, row, step) = (5.6, 0.062, 2)
    let t(i) = i / n * w
    // every other band edge: row k spans edge k to edge k + 1
    for (k, hz) in ((0, "50 Hz"), (2, "450 Hz"), (4, "1 kHz"), (6, "2 kHz"), (8, "3.8 kHz"), (10, "7.5 kHz")) {
      content((-0.07, k * row), hz, anchor: "east")
      line((-0.04, k * row), (0, k * row), stroke: 0.5pt)
    }
    for i in range(0, n, step: step) {
      let (gains, voicing, pitch) = song.frames.at(i)
      let x = (t(i), t(calc.min(i + step, n)))
      for (k, g) in gains.enumerate() {
        if g > 8 {
          rect(
            (x.at(0), k * row),
            (x.at(1), (k + 1) * row),
            stroke: none,
            fill: colors.at(k).transparentize(100% - calc.min(calc.pow(g / 110, 0.7), 1) * 100%),
          )
        }
      }
      // silent frames get no buzz or hiss
      if gains.any(g => g > 8) {
        rect((x.at(0), -0.14), (x.at(1), -0.06), stroke: none, fill: if voicing > 127 { orange } else { blue })
      }
    }
    rect((0, 0), (w, 10 * row), stroke: 0.5pt)
    content((-0.06, -0.1), [#text(orange)[buzz] / #text(blue)[hiss]], anchor: "east")

    // pitch, drawn on its own scale under the strips
    let hz = song.frames.map(f => f.at(2) / 10)
    let (lo, hi) = (calc.min(..hz), calc.max(..hz))
    let py(f) = -0.42 + (f - lo) / (hi - lo) * 0.2
    line(..range(0, n, step: step).map(i => (t(i), py(hz.at(i)))), stroke: 1pt + black)
    content((-0.06, py(hi)), [#calc.round(hi) Hz], anchor: "east")
    content((-0.06, py(lo)), [#calc.round(lo) Hz], anchor: "east")

    for ((name, at), syllable) in song.notes.zip(("Dai", "sy", "Dai", "sy")) {
      line((t(at), -0.46), (t(at), 10 * row + 0.04), stroke: (paint: luma(100), thickness: 0.5pt, dash: "dashed"))
      content((t(at) + 0.03, 10 * row + 0.04), text(9pt)[*#syllable* #name], anchor: "south-west")
    }
    // one second, for scale
    line((w - t(100), -0.49), (w, -0.49), stroke: 1pt)
    content((w - t(50), -0.51), [1 s], anchor: "north")
  })
})

We optimized a 2-layer GRU with Adam to replicate syllables generated by espeak-ng, an open source TTS engine, using our voder emulator. To render a song, we first use espeak-ng, stretching syllables and adding vocal effects like pitch glides and vibrato. Then, we run our model over the resulting audio to determine the best inputs on the voder to replicate each 10 ms segment. We also use this model to create the fingering guides on our website.
