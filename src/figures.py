"""Charts for the README."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

GREEN, BLUE, RED, GREY = "#0F6B45", "#1C5DA6", "#B0382C", "#9AA39E"


def finish(fig, path):
    for ax in fig.axes:
        ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def short(name):
    last, _, first = name.partition(", ")
    return f"{first[:1]}. {last}" if first else last


def draw(board, league, pairs, folder):
    folder.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=(9, 6))
    colors = [BLUE if h >= 0.005 else RED if h <= -0.005 else GREY for h in board.holds_up]
    ax.scatter(board.non_xwoba, board.ace_xwoba, c=colors, s=22, alpha=0.7)
    ends = [board.non_xwoba.min(), board.non_xwoba.max()]
    ax.plot(ends, [e + league["ace"] - league["non"] for e in ends], "--", color=GREY, linewidth=1)
    labeled = set(board.head(5).index) | set(board.nlargest(3, "holds_up").index) | set(board.nsmallest(3, "holds_up").index)
    for _, row in board.loc[list(labeled)].iterrows():
        # Put a label on the left when another labeled hitter sits just to the right.
        others = board.loc[list(labeled)]
        crowded = (others.non_xwoba.between(row.non_xwoba + 1e-9, row.non_xwoba + 0.015) & ((others.ace_xwoba - row.ace_xwoba).abs() < 0.006)).any()
        ax.annotate(short(row["name"]), (row.non_xwoba, row.ace_xwoba), textcoords="offset points",
                    xytext=(-5 if crowded else 5, 3), ha="right" if crowded else "left", fontsize=8)
    ax.set_xlabel("xwOBA vs everyone else")
    ax.set_ylabel("xwOBA vs aces")
    ax.set_title("Who has held up against aces, 2024 to 2026\nDashed line: the typical drop. Blue has dropped less, red more.", loc="left", fontsize=11)
    finish(fig, folder / "ace_split.png")

    fig, axes = plt.subplots(1, 2, figsize=(10, 4.6))
    for ax, column, title in zip(axes, ["overall", "gap"], ["Overall hitting", "Edge against aces"]):
        ax.scatter(pairs[column], pairs[f"{column}_next"], color=GREEN, s=14, alpha=0.5)
        ax.set_title(f"{title}: r = {pairs[column].corr(pairs[column + '_next']):.2f}", loc="left", fontsize=11)
        ax.set_xlabel("One season")
        ax.set_ylabel("Next season")
    finish(fig, folder / "repeatability.png")
