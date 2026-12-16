# NEMA 4X PG cable gland: CAD models (NG-9511 to NG-9517 style)

A parametric CadQuery model built from the reference drawing (rev. 2-24-23), exported for
all seven sizes. Units are mm. **Y is up** and is the gland axis, so it opens upright in SolidWorks.

Each size folder (`NG-9511/` … `NG-9517/`) holds:
- `<part>_assembly.step`: the five parts, shown installed through a 2 mm wall
  (outside face of the wall at Y = 0). **Open this in SolidWorks**, with 3D Interconnect off.
- `<part>_body.step`, `_cable_nut.step`, `_cable_seal.step`, `_washer_gasket.step`, `_lock_nut.step`
- `<part>_assembly.stl` for printing or viewing

![preview](preview.png)

| Part no. | Thread | Cable dia | Mounting hole |
|---|---|---|---|
| NG-9511 | PG-7 | 3.0–4.3 | 12.5–12.8 |
| NG-9512 | PG-9 | 4.0–6.4 | 15.2–15.5 |
| NG-9513 | PG-11 | 5.0–7.5 | 18.6–18.9 |
| NG-9514 | PG-13.5 | 6.0–11.0 | 20.4–20.7 |
| NG-9515 | PG-16 | 10.0–13.0 | 22.5–22.8 |
| NG-9516 | PG-21 | 13.0–17.0 | 28.3–28.7 |
| NG-9517 | PG-29 | 18.0–24.0 | 37.0–37.4 |

## Taken from the drawing (A–K)
Seal bore A, body bore B, thread major diameter C, thread length D, body length E,
washer thickness F, body hex across flats G, nut across corners H, nut thickness J, nut across flats K.

## Assumed
- Threads are plain cylinders at the major diameter. In SolidWorks, add a Cosmetic Thread
  (PG pitch: PG-7 1.27, PG-9 to PG-16 1.41, PG-21 and PG-29 1.588 mm) if you need one on the drawing.
- Body hex thickness = 0.22·G. Upper (cable-nut) thread diameter = 0.86·G
- Cable nut outside diameter = G + 0.6, extending 2.5 mm above the body, with a 2.5 mm top wall
- Seal outside diameter = upper thread − 2.4, length ≈ 55 % of the upper section
- 6 collet slots in the body and 16 grip grooves on the cable nut are cosmetic
- Washer outside diameter = 1.08·G

The proportion constants are at the top of `cable_gland.py`. Run `python3 cable_gland.py NG-9514`
to rebuild one size.

For the enclosure, cut the mounting hole to the "Mounting hole" column above (it's slightly over the thread).
