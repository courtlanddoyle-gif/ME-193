# Perma-Proto half breadboard + Arduino Nano ESP32: CAD assembly

Adafruit Perma-Proto Half-sized Breadboard PCB (571 / 1609) with an Arduino Nano ESP32
(ABX00083, with headers) plugged in at one end, straddling the centre channel. Units are mm.

| File | What it is |
|---|---|
| `breadboard_esp32_assembly.step` | Everything. **Open this in SolidWorks** (3D Interconnect off) |
| `perma_proto_half.step` | The breadboard PCB on its own |
| `nano_esp32_with_headers_placed.step` | The Nano board, already positioned |
| `breadboard_esp32_assembly.stl` | Mesh |

![preview](preview.png)

## Placement
- **Axes:** Y is up, the breadboard underside is on Y = 0, and the board is centred on the origin.
  The 3.2" length runs along X (columns 1→30 from −X to +X) and the 2.0" width along Z (rows A–E at −Z, F–J at +Z).
- The Nano is in **columns 1–15, rows D and H**. That's the standard straddle for a board with 0.6" rows on a
  breadboard with a 0.3" channel. It leaves rows A–C and I–J free beside it.
- The USB-C port faces the −X edge and sticks out 1.1 mm past the breadboard edge.
- The header spacer sits on the breadboard top, so the Nano PCB is 2.5 mm above the breadboard. The pins pass through the 1.2 mm holes.
- Checked: all 30 pins land on breadboard holes, and nothing intersects anything.

## Sources
- **Breadboard, from Adafruit's tech specs:** 3.2" × 2.0" (81 × 51 mm), 0.063" FR4, 1.2 mm plated holes on a 0.1" grid,
  30 columns of A–E / F–J strips, 4 power rails, 2 × Ø0.125" mounting holes 2.9" apart.
  **Assumed:** a 2.5 mm corner radius, mounting holes on the centre line, power rails 0.2" outside rows A / J
  with 0.1" between them, Ø2 mm pads, and rail holes in every column. Check these against your board if they matter.
- **Nano ESP32:** Arduino's official STEP model (docs.arduino.cc, `ABX00083-step.zip`, CC BY-SA 4.0) supplies the PCB
  and components. Arduino's model shows sockets on top, so its 4 header bodies were removed and replaced with
  standard 0.1" male headers (2.5 mm black spacer under the board, 0.64 mm square pins) to match the with-headers board.
  `breadboard_esp32.py` downloads the Arduino file into `_vendor/` when you run it.
