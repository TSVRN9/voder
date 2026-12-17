// removed from report.typ; needs: #import "@preview/cetz:0.4.2" and "@preview/wrap-it:0.1.1": wrap-content
= Output Stage

#wrap-content(
  box(width: 3.4in, {
    figure(
      cetz.canvas(length: 0.72cm, {
        import cetz.draw: *
        set-style(stroke: 0.7pt)
        let lbl(p, body, a) = content(p, text(8.5pt, body), anchor: a, padding: 0.12)
        let wire = line
        // series resistor and capacitor, centred on (x, 0)
        let rs(x, name) = {
          rect((x - 0.5, -0.17), (x + 0.5, 0.17))
          lbl((x, 0.17), name, "south")
        }
        // shunt part from the signal rail down to ground at x
        let shunt(x, name, cap: false) = {
          circle((x, 0), radius: 0.06, fill: black)
          if cap {
            wire((x, 0), (x, -0.92))
            wire((x - 0.3, -0.92), (x + 0.3, -0.92))
            wire((x - 0.3, -1.08), (x + 0.3, -1.08))
            wire((x, -1.08), (x, -2))
          } else {
            wire((x, 0), (x, -0.5))
            rect((x - 0.17, -0.5), (x + 0.17, -1.5))
            wire((x, -1.5), (x, -2))
          }
          lbl((x + 0.3, -1), name, "west")
        }

        circle((0, 0), radius: 0.08)
        lbl((0, 0.1), [D13 (PWM)], "south")
        wire((0.08, 0), (1, 0))
        rs(1.5, [1 kΩ])
        wire((2, 0), (4, 0))
        shunt(3, [10 nF], cap: true)
        rs(4.5, [10 kΩ])
        wire((5, 0), (7.4, 0))
        shunt(6, [1 nF], cap: true)
        // series DC-blocking capacitor
        wire((7.4, -0.3), (7.4, 0.3))
        wire((7.6, -0.3), (7.6, 0.3))
        lbl((7.5, 0.3), [10 µF], "south")
        wire((7.6, 0), (8.5, 0))
        rs(9, [47 kΩ])
        wire((9.5, 0), (11.42, 0))
        shunt(10.5, [1.5 kΩ])
        circle((11.5, 0), radius: 0.08)
        lbl((11.5, 0.1), [Sleeve (mic)], "south")

        set-style(stroke: 0.7pt + navy)
        wire((0, -2), (11.5, -2))
    lbl((11.5, -2), [Ring 2], "north")
        wire((5.7, -2), (5.7, -2.3))
        for (i, w) in (0.35, 0.22, 0.09).enumerate() {
          wire((5.7 - w, -2.3 - i * 0.12), (5.7 + w, -2.3 - i * 0.12))
        }
      }),
    )
  }),
  align: top + right,
  column-gutter: 0.25in,
)[
  #h(100%)
]

