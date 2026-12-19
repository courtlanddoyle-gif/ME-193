# Motor box adapter plate (1/8" aluminium)

A flat aluminium plate that covers the whole floor of the motor box and screws onto 9 of its 12 moulded floor bosses (the 3 under the motor are left empty). The 60GB-775F gear motor's
L-bracket bolts onto the plate. **The plate slots run across the box (front to back), perpendicular to the bracket
slots, which run along the motor axis.** Each bolt passes where two slots cross, so the motor can slide about
±7 mm in both directions before you tighten it.

| File | What it is |
|---|---|
| `motor_box_adapter_plate.step` | The plate, positioned in the motor box |
| `motor_box_gear_motor_placed.step` | Gear motor and bracket, positioned on the plate |
| `motor_box_fasteners_placed.step` | All the hardware below, positioned (insert like the others) |
| `mb_M5x16_hex_bolt.step`, `mb_M5_washer.step`, `mb_M5_hex_nut.step`, `mb_no8x5-16_pan_wood_screw.step` | One part file per fastener type |
| `motor_box_wagos_placed.step` | 2 × WAGO 221-415 (5-port) on the latch-side wall, positioned (insert like the others) |
| `motor_box_adapter_plate_mm.dxf` | Flat outline and holes for laser or waterjet, in mm (plate corner at 0,0) |
| `plate_top_view.png` | Plate layout with hole and slot coordinates |

![preview](preview.png)
![plate](plate_top_view.png)

## Putting it into your motor box assembly
The placed STEPs use the **motor box's coordinates** (Y up, feet on Y = 0, latches +Z, hinges −Z, centred on X = Z = 0).
Open your `motor_box` assembly → **Insert Component** → pick the STEP → click the green ✔ **without clicking in the view**.
It lands in the right place, origin to origin. Do the plate first, then the placed motor, then the fasteners. Fix them or mate as you like.

## Plate
- **182 × 135 mm**, which covers the whole floor with about 1 mm clearance to the walls (checked against the tapered walls and corner radii).
  0.125" (3.175 mm) aluminium sheet (5052-H32 bends and machines well; 6061 is fine too), R5 corners.
- **12 × Ø4.3 holes, one on every floor mounting boss** (screws go in 9 of them, see below): X = −80, −40, 0, 40, 80 at Y = ±52.5, plus (±80, 0)
  (box-floor coordinates in mm, +Y toward the hinges, box centre = 0,0). The 8 smaller bosses near the ends
  (for the external mounting holes) have no hole on top, so the plate just rests on them. The plate rests on the boss tops, 5 mm above the floor.
- **4 × 5.5 × 20 mm slots** for M5, centred at (−24, 15), (−24, 51), (16, 15) and (16, 51), running front to back
- The plate's underside clears the floor by 5 mm (the boss height)

## Motor position (matches your photo with hinges up)
- Hinge side, left end, with the shaft pointing at the left wall. The shaft axis is 54.7 mm above the box base and 33 mm toward
  the hinges from the box centre line.
- The gearbox face is 44 mm left of centre, which leaves **22 mm between the shaft tip and the left wall** for the shaft coupler.
- Checked: no interference with the box walls, bosses, lid or latches. The gearbox top clears the lid by 6.3 mm.

## Hardware (modelled in `motor_box_fasteners_placed.step`)
| Qty | Part | Where |
|---|---|---|
| 4 | M5 × 16 hex bolt (8 mm AF head) | Fed **up from underneath**. The hex head sits in the 5 mm gap between the plate and the box floor; the bolt passes through the plate slot and the bracket slot |
| 4 | M5 flat washer (Ø10 × 1) | On top of the bracket |
| 4 | M5 hex nut (8 AF × 4.7) | On top of the washer; the bolt sticks out 4.1 mm above it |
| 9 | #8 × 5/16" pan-head wood screw | Plate → box, threading into the floor bosses' Ø3.5 pilot holes |

- **No screws go in the 3 holes under the motor**: (−40, 52.5), (0, 52.5) and (40, 52.5). They're left empty, as you asked.
  The holes are still in the plate so the part matches what you cut. Delete them in SolidWorks if you'd rather not have them.
- **Assembly order:** put the 4 bolts up through the plate, set the motor and bracket on them, and add washers and nuts.
  Then drop the plate in and drive the 9 wood screws. Because the nuts are on top, you can still loosen them and slide the
  motor with the plate screwed in. The hex heads can't spin much in the 5 mm gap; hold one with a thin wrench if it does.
- **Check the wood screw length on the real box.** I assumed the boss pilot holes are 5 mm deep (down to the floor).
  The 5/16" screw tip then ends 0.24 mm above the floor. If your bosses are shallower, use 1/4" screws.
- Threads are modelled as plain cylinders (the wood screw is slightly under the pilot hole size, so there's no false interference).
- Checked: no interference between any fastener and the plate, bracket, box body, lid or latches.

## WAGO 221-415 connectors (`motor_box_wagos_placed.step`, `wagos_preview.png`)
- There are 2 × 5-port WAGOs (29.9 × 18.6 × 8.4 mm). They're **stuck to the latch-side wall**, **back to back** with 2 mm between them,
  with the **wire openings facing outwards** (one toward each end of the box) and the levers facing into the box.
  They're flush with the wall (0.05 mm gap) and tilted to its draft.
- They're centred at X = 0 (the middle of the wall), 45 mm up from the box base. They're 18 mm or more from the motor, plate and screws.
  **I don't have the Arduino board's position in the motor box**, so slide them next to it in SolidWorks,
  or change `CENTRE_X` / `CENTRE_Z` in `motor_box_wagos.py`.
- The parts themselves are in `../wago/`.

![wagos](wagos_preview.png)

Generated by `motor_plate.py`, which builds from `../ptr-28483/ptr28483.py` and `../gear-motor/gear_motor.py`.
