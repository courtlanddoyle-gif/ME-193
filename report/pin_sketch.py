"""Sketch of the (optional) locking-pin orientation for the report."""
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrowPatch, Circle

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10.5})
fig, (a1, a2) = plt.subplots(1, 2, figsize=(9.5, 5.2), gridspec_kw={"width_ratios": [1.15, 1]})

def arrow(ax, x0, y0, x1, y1, c="k", lw=2):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>", mutation_scale=16, lw=lw, color=c))

WOOD, STEEL, PIN = "#efe3cc", "#bdbdbd", "#7f8c8d"

# (a) side section through the pin (schematic, not to scale)
ax = a1
ax.add_patch(Rectangle((0, -0.5), 1.0, 11, fc="#e2d3b5", ec="k", hatch="//", lw=1))      # wall panel / frame
ax.text(0.5, 10.8, "wall panel\n(frame)", ha="center", va="bottom", fontsize=9)
ax.add_patch(Rectangle((1.3, 2.0), 1.2, 8, fc=WOOD, ec="k", lw=1.5))                    # door
ax.text(1.9, 7.0, "door, t = 0.47 in", ha="center", va="center", fontsize=9, rotation=90)
# L-bracket: foot screwed to frame, leg standing in front of the door face
ax.add_patch(Rectangle((1.0, 0.0), 2.2, 0.22, fc=STEEL, ec="k"))
ax.add_patch(Rectangle((3.0, 0.0), 0.22, 4.6, fc=STEEL, ec="k"))
ax.text(4.0, 0.1, "stainless bracket,\nfixed to frame", va="center", fontsize=9)
# pin
ax.add_patch(Rectangle((1.6, 3.2 - 0.22), 2.2, 0.44, fc=PIN, ec="k", lw=1.2))
ax.add_patch(Rectangle((3.8, 3.2 - 0.4), 0.25, 0.8, fc=PIN, ec="k", lw=1.2))
ax.text(4.3, 3.6, "¼ in stainless pin\n(horizontal, ⊥ door face)", va="bottom", fontsize=9)
# shear plane at the door face
ax.plot([2.5, 2.5], [2.3, 4.2], "--", color="#b03a2e", lw=1.8)
ax.annotate("shear plane", (2.5, 4.2), (4.3, 5.6), color="#b03a2e", fontsize=9,
            arrowprops=dict(arrowstyle="-", color="#b03a2e", lw=0.8))
ax.annotate("bearing on plywood\nσ$_b$ = F / (d·t)", (2.0, 3.0), (4.3, 2.0), fontsize=9, va="center",
            arrowprops=dict(arrowstyle="-", lw=0.8))
# load on the door
arrow(ax, 1.75, 0.45, 1.75, 1.95, c="#b03a2e")
ax.text(1.5, 0.9, "F", color="#b03a2e", fontsize=12, ha="right")
ax.set_xlim(-0.6, 8.6); ax.set_ylim(-1.8, 11.8); ax.set_aspect("equal"); ax.axis("off")
ax.set_title("(a) Side section through pin (not to scale)", fontsize=11)

# (b) front view of the door
ax = a2
ax.add_patch(Rectangle((0, 0), 12, 12, fc=WOOD, ec="k", lw=1.5))
ax.text(6, 7, "door (closed)", ha="center", fontsize=10)
for x in (-0.6, 12.0):
    ax.add_patch(Rectangle((x, -1), 0.6, 13.5, fc="#d0d0d0", ec="k", lw=0.8))
ax.text(-0.9, 6, "slide", rotation=90, ha="right", va="center", fontsize=9)
ax.add_patch(Circle((6, 1.5), 0.45, fc=PIN, ec="k", lw=1.2))
ax.add_patch(Rectangle((4.6, 0.2), 2.8, 2.6, fc="none", ec="k", lw=1.2, ls="-"))
ax.text(7.7, 2.3, "pin & bracket\n(centered, near\nbottom edge)", fontsize=9, va="center")
arrow(ax, 3, -3.2, 3, -0.05, c="#b03a2e")
ax.text(3.3, -2.3, "F (upward pull\nat bottom edge)", color="#b03a2e", fontsize=9, va="center")
ax.annotate("", (6, 0), (6, 1.05), arrowprops=dict(arrowstyle="<->", lw=0.8))
ax.text(4.4, 1.0, "edge\ndist.", ha="right", va="center", fontsize=8)
ax.set_xlim(-2.5, 14.5); ax.set_ylim(-3.8, 13.2); ax.set_aspect("equal"); ax.axis("off")
ax.set_title("(b) Front view", fontsize=11)

fig.tight_layout()
fig.savefig("/home/user/ME-193/report/pin_sketch.png", dpi=200)
