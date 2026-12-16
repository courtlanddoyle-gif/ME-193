"""
Make independent copies of the PTR-28483 enclosure for each use (battery box,
motor box), with a translucent clear lid (the drawing's "-C" polycarbonate
cover option). Every part gets a unique, prefixed name so the copies never
share part files in SolidWorks and can be modified separately (e.g. holes).

Output is rotated to SolidWorks' Y-up convention: Y up, latches toward +Z
(front), hinges toward -Z (back), box centred on X = Z = 0, feet on Y = 0.

Run:  python3 make_box_variants.py
"""
from pathlib import Path
import cadquery as cq
import ptr28483 as box

OUT = Path(__file__).parent
VARIANTS = {"battery_box": "Battery box", "motor_box": "Motor box"}

GRAY = cq.Color(0.62, 0.64, 0.66)
CLEAR_LID = cq.Color(0.85, 0.90, 0.95, 0.35)      # translucent polycarbonate
LATCH = cq.Color(0.45, 0.46, 0.48)
Z_UP_TO_Y_UP = cq.Location(cq.Vector(0, 0, 0), cq.Vector(1, 0, 0), -90)   # (x,y,z) -> (x, z, -y)


def y_up(wp):
    return cq.Workplane("XY").add(wp.val().moved(Z_UP_TO_Y_UP))


def export_variant(prefix, title):
    d = OUT / prefix
    d.mkdir(exist_ok=True)
    parts = {
        f"{prefix}_body": (y_up(box.make_body()), GRAY),
        f"{prefix}_lid": (y_up(box.make_lid()), CLEAR_LID),
        f"{prefix}_latch_left": (y_up(box.make_latch(-1)), LATCH),
        f"{prefix}_latch_right": (y_up(box.make_latch(1)), LATCH),
    }
    assy = cq.Assembly(name=f"{prefix}_assembly")
    for name, (shape, color) in parts.items():
        assert shape.val().isValid(), name
        cq.exporters.export(shape, str(d / f"{name}.step"))
        assy.add(shape, name=name, color=color)
    assy.export(str(d / f"{prefix}_assembly.step"))
    bb = assy.toCompound().BoundingBox()
    print(f"{title}: {bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen:.1f} mm, "
          f"Y {bb.ymin:.1f}..{bb.ymax:.1f}, Z {bb.zmin:.1f}..{bb.zmax:.1f}")
    return d


if __name__ == "__main__":
    for prefix, title in VARIANTS.items():
        export_variant(prefix, title)
