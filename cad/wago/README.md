# WAGO 221 lever connectors

| File | Part |
|---|---|
| `WAGO_221-413.step` / `_colored.step` | 3-port (McMaster 8904T12), 18.8 × 18.6 × 8.4 mm |
| `WAGO_221-415.step` / `_colored.step` | 5-port, 29.9 × 18.6 × 8.4 mm |

- Frame: the base is on Y = 0, the ports run in a row along X, and the wire openings face +Z. The `_colored` versions have a clear housing and orange levers as separate bodies.
- The internal spring clamps aren't modelled.
- Where they're used:
  - `../battery-box-contents` places 2 × 3-port on the battery box wall.
  - `../motor-box-plate/motor_box_wagos.py` places 2 × 5-port on the motor box plate.
