"""Free-body diagram for the predator-resistance analysis (report figure)."""
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, FancyArrowPatch, Arc

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11})
fig, (a1, a2) = plt.subplots(1, 2, figsize=(9, 5.2), gridspec_kw={"width_ratios": [1.35, 1]})

def arrow(ax, x0, y0, x1, y1, c="k", lw=2):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>", mutation_scale=18, lw=lw, color=c))

# (a) door
ax = a1
ax.add_patch(Rectangle((0, 0), 12, 12, fc="#efe3cc", ec="k", lw=1.5))
ax.text(6, 9.6, "Door\n(½ in plywood)", ha="center", va="center", fontsize=10)
# weight at centroid
ax.plot(6, 6, "ko", ms=5)
arrow(ax, 6, 6, 6, 2.6)
ax.text(6.3, 4.0, "W = 1.4 lbf", va="center")
# predator force at bottom edge
arrow(ax, 3, -3.4, 3, -0.05, c="#b03a2e")
ax.text(3.3, -2.6, "F = 10 lbf\n(raccoon lift)", color="#b03a2e", va="center")
# cable at pin bracket, lower run taut
ax.add_patch(Rectangle((12, 1.2), 0.9, 1.6, fc="#bbbbbb", ec="k"))
ax.text(13.1, 3.4, "pin bracket\n+ clevis pin", fontsize=9, va="bottom")
arrow(ax, 12.45, 1.2, 12.45, -2.6, c="#1f5fa8")
ax.text(12.75, -1.6, "T (lower cable\nrun to drum)", color="#1f5fa8", fontsize=10, va="center")
ax.plot([12.45, 12.45], [2.8, 6.5], "--", color="#1f5fa8", lw=1)
ax.text(12.7, 5.4, "upper run\nslack", color="#1f5fa8", fontsize=9)
# slide reactions
for y in (3, 9):
    arrow(ax, -2.2, y, -0.05, y, c="#555555", lw=1.2)
ax.text(-2.4, 6, "N (slides)", rotation=90, va="center", ha="right", color="#555555", fontsize=9)
ax.set_xlim(-4, 17); ax.set_ylim(-4.2, 13.5); ax.set_aspect("equal"); ax.axis("off")
ax.set_title("(a) Closed door", fontsize=11)
ax.text(-3.8, -4.1, "ΣF$_y$ = 0:   F − W − T = 0", fontsize=10.5)

# (b) drum
ax = a2
r = 2.0
ax.add_patch(Circle((0, 0), r, fc="#f4f4f4", ec="k", lw=1.5))
ax.add_patch(Circle((0, 0), 0.3, fc="#999999", ec="k"))
ax.plot([0, r], [0, 0], "k-", lw=1)
ax.text(r / 2, 0.25, "r = 1 in", ha="center", fontsize=10)
arrow(ax, r, 0, r, 3.4, c="#1f5fa8")
ax.text(r + 0.25, 2.6, "T", color="#1f5fa8", fontsize=12)
ax.add_patch(Arc((0, 0), 2.6, 2.6, theta1=110, theta2=250, lw=2, color="#2e7d32"))
arrow(ax, -0.62, 1.15, -0.2, 1.3, c="#2e7d32")
ax.text(-2.2, 0.0, "τ$_{hold}$\n(gearbox,\nunpowered)", color="#2e7d32", fontsize=10, va="center", ha="right")
ax.set_xlim(-4.8, 4.2); ax.set_ylim(-3.2, 4.2); ax.set_aspect("equal"); ax.axis("off")
ax.set_title("(b) Winch drum", fontsize=11)
ax.text(-4.6, -3.1, "ΣM = 0:   T·r = τ$_{hold}$", fontsize=10.5)

fig.tight_layout()
fig.savefig("/home/user/ME-193/report/fbd_predator.png", dpi=200)
