"""Two still charts for the README."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

INK, SOFT, RED, GREY = "#2b1a17", "#6b5a55", "#b8371f", "#b3aaa4"


def _axes(w, h):
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "text.color": INK, "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": INK})
    fig, ax = plt.subplots(figsize=(w, h), dpi=150)
    for side in ax.spines.values():
        side.set_visible(False)
    ax.tick_params(length=0)
    return fig, ax


def plans(result: dict, path: Path) -> None:
    """Hard days in the later months, one bar per plan."""
    fig, ax = _axes(9, 3.1)
    keys = ["milestones", "flat", "distance", "chosen"]
    for i, k in enumerate(keys):
        v = result["groups"]["later"][k]["hard_days"] * 100
        ax.barh(-i, v, 0.56, color=RED if k == "chosen" else GREY)
        ax.text(v + 0.5, -i, f"{v:.0f}%", va="center", fontweight="bold")
    ax.set_yticks([-i for i in range(len(keys))], [result["plans"][k]["name"] for k in keys])
    ax.set_xlim(0, 32)
    ax.set_xticks([])
    ax.set_title("Hard days, August to October, same total cost", loc="left", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def trade(result: dict, path: Path) -> None:
    """Raising the daily minimum: fewer hard days, less for the strongest riders."""
    fig, ax = _axes(9, 4)
    rows = [r for r in result["search"] if r["per_km"] == 0]
    x, y = [-r["strong_riders"] * 100 for r in rows], [r["hard_days"] * 100 for r in rows]
    ax.plot(x, y, color=GREY, lw=2, zorder=1)
    best = result["plans"]["chosen"]["guarantee"]
    for a, b, r in zip(x, y, rows, strict=True):
        on = r["guarantee"] == best
        ax.scatter(a, b, s=110 if on else 46, color=RED if on else GREY, zorder=2, edgecolor="white", linewidth=1.5)
        if r["guarantee"] in (0, 350, 400, 500) or on:
            ax.annotate(
                "Flat pay" if not r["guarantee"] else f"Rs {r['guarantee']} minimum", (a, b), (9, 7), textcoords="offset points", color=INK, fontweight="bold" if on else "normal"
            )
    ax.set_xlabel("Pay the strongest quarter of riders give up, %")
    ax.set_ylabel("Hard days, %")
    ax.set_xlim(-0.2, 6.6)
    ax.set_ylim(0, 28)
    ax.grid(color="#eee7e2", lw=1)
    ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
