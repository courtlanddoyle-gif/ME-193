# ME-193 drawings

ANSI A (11 x 8.5 in) sheets, third-angle projection, inches, REV P2. The PDFs print true to scale.

- `ME-193_drawing_package_001-021.pdf`: everything, assemblies first (26 pages).
- `ME-193_assembly_drawings_001-005.pdf`: the assembly drawings only.
- `ME-193_part_drawings_006-021.pdf`: the part drawings only.
- `ME-193_drawings_individual.zip` and `pdf/`: each sheet as its own PDF (`pdf/` also has PNG previews).

## Assembly drawings (2 sheets each)

Sheet 1 has the assembled front, top, right and iso views with overall dimensions.
Sheet 2 has the exploded iso view with balloons and the bill of materials.

| DWG | Assembly |
|---|---|
| 001 | Chicken coop door, full assembly |
| 002 | Motor box assembly |
| 003 | Battery box assembly |
| 004 | Winch drum assembly |
| 005 | Door assembly |

## Part drawings

| DWG | Part | Material |
|---|---|---|
| 006 | 2x4 stud, 24 in (qty 4) | 2x4 SPF |
| 007 | 2x4 stud, 21 in (qty 3) | 2x4 SPF |
| 008 | Plywood wall panel | 1/2 in plywood |
| 009 | Door | 1/2 in plywood |
| 010 | Door top strip | 1/2 in plywood |
| 011 | Platform extension | 1/2 in plywood |
| 012 | Pin bracket, top | 304 SS, 0.090 |
| 013 | Pin bracket, bottom | 304 SS, 0.090 |
| 014 | Winch drum plate (qty 3) | 304 SS, 0.090 |
| 015 | Winch drum section (qty 2) | Delrin |
| 016 | Winch drum bracket | 304 SS, 0.090 |
| 017 | Bracket booster block | Wood |
| 018 | Motor shaft coupler | 304 SS rod |
| 019 | Motor box adapter plate | 304 SS, 0.125 |
| 020 | Motor box, modified | PTR-28483 enclosure |
| 021 | Battery box, modified | PTR-28483 enclosure |

## Regenerating

```bash
python assemblies.py          # 001-005 (about 8 min; SHEET=1 or SHEET=2 renders one sheet only)
python parts.py               # 006-018, 020, 021
python parts.py 012 016       # only the drawings listed
python dwg_adapter_plate.py   # 019
```

- Geometry comes from the SolidWorks STEP exports in `source_step/`.
- The assemblies use the full assembly STEP, `source_step/full_assembly.step.gz`. `asmload.py` reads it, and the first run caches the parsed parts in `.asm_cache/`.
- The pin brackets and the motor box body were taken from the assemblies, where their holes were cut.
- Sheet layout, the title block and the dimension helpers are in `drawlib.py`.
- The name in each DRAWN box comes from `DESIGNERS` in `drawlib.py`, keyed by drawing number.
