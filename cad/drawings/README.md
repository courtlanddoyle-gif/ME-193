# ME-193 part drawings

ANSI A (11 x 8.5 in) sheets, third-angle projection, inches, REV P2. The PDFs print true to scale.

- `ME-193_part_drawings_006-021.pdf`: every part drawing in one file.
- `pdf/`: each sheet as its own PDF, with a PNG preview.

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
python parts.py               # 006-018, 020, 021
python parts.py 012 016       # only the drawings listed
python dwg_adapter_plate.py   # 019
```

- Geometry comes from the SolidWorks STEP exports in `source_step/`.
- The pin brackets and the motor box body were taken from the assemblies, where their holes were cut.
- Sheet layout, the title block and the dimension helpers are in `drawlib.py`.
- The name in each DRAWN box comes from `DESIGNERS` in `drawlib.py`, keyed by drawing number.
