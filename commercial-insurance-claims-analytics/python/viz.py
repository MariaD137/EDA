"""Shared chart style: one restrained palette, direct labels, light grid. Used by all three projects."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

PAL = ["#1F4E79", "#E07B39", "#2E8B8B", "#8C6BB1", "#B5B5B5", "#C0392B", "#4C9F70"]
BLUE, ORANGE, TEAL, PURPLE, GREY, RED, GREEN = PAL
PRODUCT_COLORS = {"Commercial Auto": RED, "General Liability": ORANGE, "Commercial Property": BLUE,
                  "Business Owners Policy (BOP)": PURPLE, "Workers' Compensation": TEAL}
FOOT = "Source: fictional synthetic data (seed 20260131), valuation 2024-12-31. Not real insurance data."


def style():
    plt.rcParams.update({"figure.dpi": 110, "savefig.dpi": 160, "font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                         "axes.grid": True, "grid.color": "#E6E6E6", "grid.linewidth": 0.8, "axes.axisbelow": True,
                         "axes.titleweight": "bold", "axes.titlesize": 12, "axes.titlelocation": "left", "legend.frameon": False})


def finish(fig, path, title=None, subtitle=None):
    if title:
        fig.suptitle(title, x=0.01, ha="left", fontsize=13, fontweight="bold", y=0.995)
    if subtitle:
        fig.text(0.01, 0.925, subtitle, ha="left", fontsize=9.5, color="#555555")
    fig.text(0.01, 0.005, FOOT, fontsize=7.5, color="#777777")
    fig.tight_layout(rect=(0, 0.02, 1, 0.9 if subtitle else 0.95))
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


style()
