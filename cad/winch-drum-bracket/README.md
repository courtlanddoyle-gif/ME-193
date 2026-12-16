# Winch drum bracket: folded sheet metal (3D)

0.09" sheet, laser cut, then two 90° bends to make a U bracket that carries the winch drum axle.
The flat pattern was read straight from the geometry stored inside `Winch Drum Bracket.SLDPRT`, then folded
using that file's sheet-metal settings: **inside bend radius 0.09", K-factor 0.5** (bend allowance 0.212").
The folded part has exactly the same volume as the flat blank (0.9015 in³).

| File | What it is |
|---|---|
| `Winch_Drum_Bracket_folded.step` | The bent 3D part. **Open this in SolidWorks** |
| `Winch_Drum_Bracket_flat.step` | The flat blank as cut |
| `Winch_Drum_Bracket_flat_inches.dxf` | Flat outline and holes in inches, for the laser |
| `Winch_Drum_Bracket_folded.stl` | Mesh |

STEP files are in mm, which is how CadQuery writes them. SolidWorks can show them in inches (Tools → Options → Units → IPS).

![preview](preview.png)

## Geometry (inches)
- Flat blank 6.5 × 2.0. Bend lines at ±1.25 from centre. The ears taper from the bend line to R0.5 tips
- 4 × Ø0.201 base holes at (±0.777, ±0.621), on a Ø1.99 circle. 2 × Ø0.375 axle holes, 2.75 from centre in the flat
- **Folded:** ears 2.648 apart outside and 2.468 inside, ears 2.074 tall.
  **Axle hole centre is 1.574 above the underside of the base**

**Axes:** Y is up, the base underside is on Y = 0, the ears point +Y, and the axle runs along X.

To turn it into a SolidWorks sheet-metal part (with an editable flat pattern), open the folded STEP and use
**Insert → Sheet Metal → Insert Bends**, picking the base face, with bend radius 0.09 and K-factor 0.5.
