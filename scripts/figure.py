"""Draw docs/scores.png from the saved answers: uv run --with matplotlib python -m scripts.figure"""

import matplotlib.pyplot as plt

import bench
from scripts.results_table import DOC, RUNS, full_passes

INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
COLORS = {"Muse Glimmer 1.5": "#2a78d6", "Qwen4-35B-A3B": "#eb6834"}
# Label offsets in points and alignment, set by eye so nothing overlaps
NUDGE = {
    "glimmer-mlx-low": (-12, -5, "right"),
    "qwen4-35b-a3b": (-10, -32, "right"),
    "qwen4-low": (-12, -5, "right"),
}


def draw(ax, run):
    label, name, speed = run
    model, _, effort = label.partition(", ")
    each = [bench.summarize(name, speed, rows) for rows in full_passes(name)]
    x = sum(s["sec_per_answer"] for s in each) / len(each) / 60
    scores = [s["score"] for s in each]
    y = sum(scores) / len(scores)
    ax.plot([x, x], [min(scores), max(scores)], color=COLORS[model], lw=2, alpha=0.45, zorder=2)
    ax.scatter([x], [y], s=110, color=COLORS[model], edgecolor="white", lw=2, zorder=3)
    dx, dy, side = NUDGE.get(name, (12, -5, "left"))
    style = {"textcoords": "offset points", "color": INK, "ha": side}
    ax.annotate(f"{effort}: {y:.0f}", (x, y), (dx, dy), bbox={"fc": "white", "ec": "none", "pad": 1}, zorder=1, **style)


def main():
    plt.rcParams.update({"font.family": "Helvetica Neue", "font.size": 14})
    fig, ax = plt.subplots(figsize=(8, 5), dpi=200)
    for run in RUNS:
        draw(ax, run)
    for model, color in COLORS.items():
        ax.scatter([], [], s=90, color=color, label=model)
    ax.legend(loc="lower right", frameon=False, labelcolor=INK)
    ax.set(xlim=(0, 7.4), ylim=(50, 104), xticks=range(8), yticks=range(50, 101, 10))
    ax.set_xlabel("Average minutes per answer (faster is left)", color=MUTED)
    ax.set_ylabel("Score out of 100", color=MUTED)
    ax.grid(axis="y", color=GRID, lw=1)
    ax.set_axisbelow(True)
    ax.tick_params(colors=MUTED, length=0)
    ax.spines[:].set_visible(False)
    fig.tight_layout()
    fig.savefig(DOC.parent / "scores.png")


if __name__ == "__main__":
    main()
