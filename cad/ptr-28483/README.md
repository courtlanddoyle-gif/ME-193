# PTR-28483-style enclosure: CAD model

A parametric CadQuery model of the hinged ABS enclosure from the senior design project,
built from the reference drawing (rev. 9/5/2025). Units are mm.

| File | What it is |
|---|---|
| `ptr28483_assembly.step` | Body, lid and two latches as one assembly. **Open this in SolidWorks** (File → Open → STEP). |
| `ptr28483_body.step`, `ptr28483_lid.step`, `ptr28483_latches.step` | Each part on its own |
| `ptr28483_body.stl`, `ptr28483_lid.stl` | Meshes for 3D printing or quick viewing |
| `ptr28483.py` | Source script. Change a dimension at the top and rerun `python3 ptr28483.py` |

![preview](preview.png)

## Taken from the drawing
- Lid 210 × 160, closed height 100, body height 80, feet 1.5
- 2.0 wall. Inside 187.3 × 139.6 at the top, tapering to 184.3 × 137.3 at the floor. Inside depth 87.5 (body + lid)
- 183 overall front-to-back, including hinges and latches. Latches 36 wide × 46.6 tall
- 12 × Ø3.5 floor bosses on a 40 mm pitch (±80 / ±40 / 0 in X, ±52.5 in Y, plus two at ±80, 0)
- 8 × Ø2.3 underside holes (170 × 120 corners plus 90 pitch on the ends)

## Assumed (not dimensioned on the drawing)
- Corner radius 6, body top flange 6 tall, lid top fillet 3
- Floor bosses Ø7 × 5 tall. Underside holes are blind, about 6 deep
- Hinge and latch centres at ±78 mm (scaled from the drawing)
- Hinges, latches and padlock tabs are simplified shapes, good for fit and clearance only
- No gasket channel, mounting-plate features or side ribs

Measure your physical box and edit the constants if any assumed value matters for your fit.
