# 22 mm micro cheek block (Harken 233 style): CAD model

Clean solid model rebuilt from Harken's catalog IGES (`233.IGS`). That file is 149 loose surfaces
with missing faces, so it does not import as solids. This model was measured from those surfaces.
The overall size matches the IGES and the spec sheet: **64.00 × 15.84 × 23.78 mm**. Strap volumes
match the IGES to within 0.5 %. Units are mm.

**Axes:** Y is up and the mounting surface is Y = 0. The block runs along X, with the two mounting holes at
X = ±26 (52 mm spacing, Ø5.2, for 5 mm / #10 round-head screws). The sheave axis is vertical,
at X = −2.10, Z = 0 (the sheave sits 2.1 mm off the hole centre, as in Harken's file).
The line wraps around the sheave in the XZ plane, between the two straps.

| File | Part |
|---|---|
| `233_cheek_block_assembly.step` | Everything. **Open this in SolidWorks** (3D Interconnect off) |
| `_strap_top.step` | Upper stainless strap with the 6-hole cheek plate |
| `_strap_bottom.step` | Lower stainless strap / base plate |
| `_sheave.step` | Ø22.86 sheave with a line groove (bottom of groove Ø19.3, for line up to 6 mm) |
| `_hub.step`, `_bearing_cap.step` | Inner race and top bearing cap |
| `_ball.step` | Ø3.18 (1/8") bearing ball. The assembly has 8 of them |
| `_rivet.step` | Axle rivet with domed top head |

![preview](preview.png)

Top row: this model. Bottom row: Harken's original surfaces.

## Measured from the IGES
Strap thickness 1.22, the strap side profiles, foot and cheek-plate outlines, the 6 × Ø3.58 cheek holes on
a Ø15.44 circle, the sheave flange diameter, groove profile and height, the bearing pocket, ball size and
position, the cap, and the rivet head diameter and height.

## Simplified or assumed
- The hidden internals (hub bore, how the rivet is swaged) aren't fully defined in the IGES. They're modelled
  as plain cylinders that fit together without interference.
- Bends are faceted rather than true bend radii. There's no logo or text.
- Spec: 200 lb (91 kg) maximum working load, 1200 lb (544 kg) breaking load, 21 g.
