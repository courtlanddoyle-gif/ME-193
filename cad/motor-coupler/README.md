# Motor shaft coupler (60GB-775F motor → intermediary shaft)

Made from a piece of 3/4" round bar:
1. **Ø8 mm hole all the way through** (motor shaft)
2. **3/8" hole half way through** from the other end (intermediary shaft; drill-point bottom modelled)
3. **2 × M3 tapped holes** on top, one over each shaft, with **M3 × 8 socket head cap screws** as set screws

| File | What it is |
|---|---|
| `motor_coupler.step` | The coupler (part) |
| `M3x8_socket_head_cap_screw.step` | Set screw (part) |
| `motor_coupler_assembly.step` | Coupler + 2 screws |
| `motor_box_coupler_placed.step` | Coupler + screws already positioned on the motor shaft in the **motor box** coordinates. Insert into your `motor_box` assembly → green ✔ without clicking in the view |
| `drawing.png` | Dimensioned drawing |

![preview](preview.png)
![drawing](drawing.png)

## Dimensions (all editable at the top of `motor_coupler.py`)
- Ø19.05 (3/4") × **25.4 (1.000") long**. I estimated the length from your photo, so measure yours.
- Ø8.0 through, Ø9.525 (3/8") × 12.7 deep (full diameter), 0.5 × 45° chamfers on both outer edges.
- Screws at 6.35 and 19.05 from the motor end (the middle of each shaft's section), in line, both on top.

## Fit with the motor
- The motor shaft goes in until its tip reaches the step between the two holes. That leaves 7.3 mm of bare shaft between the gearbox boss and the coupler.
- The motor-side screw lands on the shaft's **D-flat** (the flat faces up in the motor box). It sticks out about 1.5 mm (3 threads).
- The intermediary-side screw sticks out about 3.2 mm (6 threads) on a 3/8" shaft. That's close to the "3–5 threads" you remember.
- The coupler ends at x = −82.7 in the box, about 9.5 mm from the inside of the left wall.
- Checked: no interference with the motor, bracket, plate, box or lid.
- The threaded part of each screw is modelled at the Ø2.5 tap-drill size, so it doesn't show as a false interference with the tapped hole.

## Assumptions to check
- **Intermediary shaft = 3/8".** I couldn't open the McMaster page (it needs a login). I went with 3/8" because the winch drum bracket's holes are Ø0.375".
  If it's different, change `SHAFT2_D` (or tell me) and I'll regenerate.
- Coupler length 1.000", screws M3 × 8. McMaster has a CAD download button on the shaft's page (when logged in), if you want the shaft itself.
