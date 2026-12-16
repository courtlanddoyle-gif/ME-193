# 60GB-775F 12 V DC gear motor (60 RPM) with L bracket: CAD model

A parametric CadQuery model of the 775-size motor and 60 mm square spur gearbox, built from
the supplier drawing. Units are mm. **Y is up**, the shaft axis is Z, the gearbox front face is
at Z = 0, the shaft points +Z, and the shaft centre is at X = Y = 0. The D-flat faces +Y.

`60GB-775F-60/` contains:
- `60GB-775F-60_assembly.step`: gearbox, motor, bracket and 4 × M4×8 screws. **Open this in SolidWorks**, with 3D Interconnect off.
- separate STEP files for `gearbox`, `motor`, `bracket` and `M4x8_screw`
- `60GB-775F-60_assembly.stl`

![preview](preview.png) ![bracket](bracket_preview.png)

Specs (60 RPM version): 12 V, 60 RPM no-load / 48 RPM rated, 17.5 kg·cm rated torque, 2.5 A rated current.

## From the drawing
- Gearbox: 60 × 60 square front flange, then a Ø60 round housing. Total length L = 36 for the 60 RPM model (other ratios: run `python3 gear_motor.py 100`, etc.)
- Output shaft Ø8, sticking out 26 from the gearbox face. D-flat 7 across, 19 long
- Boss Ø24 × 6
- 4 × M4 tapped holes on a 50 × 50 square, modelled at Ø3.3 tap drill, 8 deep
- Motor Ø42, 69 from the back of the gearbox to the motor end

## Assumed
- Square flange thickness 5 mm (from the product photo)
- **Bracket: shape from the product photo, sizes estimated.** It's a 3 mm steel L bracket. The face is 60 wide and
  drops 10 mm below the gearbox before the bend. It has a Ø25 centre hole, Ø4.5 screw holes on 50 × 50, and
  8 × Ø5 holes in pairs on a Ø38 circle. The 79 mm base (about 3/4 of the 105 mm gearbox + motor length) runs back
  under the gearbox and motor. It has four 5.5 × 20 front-to-back slots, a front and a rear one on each side
  at X = ±18, centred at Z = −20 and −60. **Measure the real bracket** and edit the `BR_*` constants.
- Gearbox corner radius 3, the cosmetic screw heads on the face, the motor collar Ø44 × 3, the rear bearing boss,
  vents and terminals
- M4 tapped holes have no modelled thread. Add Cosmetic Threads in SolidWorks if you need them on a drawing.
