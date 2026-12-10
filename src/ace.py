"""Which hitters hold up against elite pitching?

    python src/ace.py links    # write data/links.html with the files to download
    python src/ace.py run      # build the leaderboard from the downloaded CSVs

Downloads are done by hand in a browser. This script never contacts any website.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SEASONS = [2024, 2025, 2026]
ACE_SHARE = 0.20          # best-rated pitchers covering this share of plate appearances
PRIOR_WEIGHT = 0.5        # weight on a pitcher's previous season
XWOBA_PAD, KBB_PAD = 400, 150  # league-average plate appearances added before rating
SPLIT_PAD = 150           # how strongly the ace split is pulled back to a hitter's baseline

SAVANT = "https://baseballsavant.mlb.com"


def pitcher_url(year):
    return (f"{SAVANT}/leaderboard/custom?year={year}&type=pitcher&min=0"
            "&selections=pa,k_percent,bb_percent,xwoba,woba&csv=true")


def hitter_url(year, pitcher_ids=()):
    base = (f"{SAVANT}/statcast_search/csv?all=true&hfGT=R%7C&hfSea={year}%7C&player_type=batter"
            "&group_by=name-year&min_pitches=0&min_results=0&min_pas=0"
            "&chk_stats_pa=on&chk_stats_woba=on&chk_stats_xwoba=on")
    return base + "".join(f"&pitchers_lookup%5B%5D={i}" for i in pitcher_ids)


def read_downloads(folder):
    """Sort the CSVs in `folder` into pitcher seasons and hitter files, whatever they are named."""
    pitchers, hitters = [], []
    for path in sorted(Path(folder).glob("*.csv")):
        frame = pd.read_csv(path, encoding="utf-8-sig")
        frame.columns = [c.strip().lower() for c in frame.columns]
        if "year" not in frame and "game_year" in frame:
            frame = frame.rename(columns={"game_year": "year"})
        # Hitter files also carry strikeout and walk rates, so test for them first.
        if {"player_name", "xwoba", "woba", "pa", "year", "player_id"} <= set(frame):
            hitters.append(frame)
        elif {"k_percent", "bb_percent", "xwoba", "pa", "year", "player_id"} <= set(frame):
            pitchers.append(frame)
        else:
            raise ValueError(f"{path.name}: unexpected columns {list(frame.columns)}")
    return pitchers, hitters


def rate_pitchers(raw, year):
    """Expected xwOBA allowed for each pitcher in `year`. Lower is better."""
    cols = ["player_id", "pa", "k_percent", "bb_percent", "xwoba"]
    now = raw.loc[raw.year == year, cols].dropna().copy()
    before = raw.loc[raw.year == year - 1, cols].dropna()
    for frame in (now, before := before.copy()):
        frame["kbb"] = (frame.k_percent - frame.bb_percent) / 100

    league_x = np.average(now.xwoba, weights=now.pa)
    league_k = np.average(now.kbb, weights=now.pa)
    fit = now[now.pa >= 150]
    slope, intercept = np.polyfit(fit.kbb, fit.xwoba, 1, w=np.sqrt(fit.pa))

    m = now.merge(before[["player_id", "pa", "xwoba", "kbb"]], on="player_id", how="left", suffixes=("", "_prior"))
    m = m.fillna({"pa_prior": 0, "xwoba_prior": 0, "kbb_prior": 0})
    n = m.pa + PRIOR_WEIGHT * m.pa_prior
    pooled_x = (m.pa * m.xwoba + PRIOR_WEIGHT * m.pa_prior * m.xwoba_prior) / n
    pooled_k = (m.pa * m.kbb + PRIOR_WEIGHT * m.pa_prior * m.kbb_prior) / n
    shrunk_x = (n * pooled_x + XWOBA_PAD * league_x) / (n + XWOBA_PAD)
    shrunk_k = (n * pooled_k + KBB_PAD * league_k) / (n + KBB_PAD)
    m["rating"] = 0.5 * shrunk_x + 0.5 * (intercept + slope * shrunk_k)
    return m[["player_id", "pa", "rating"]]


def pick_aces(rated, share=ACE_SHARE):
    """Best-rated pitchers until they cover `share` of all plate appearances."""
    ranked = rated.sort_values(["rating", "player_id"])
    covered_before = ranked.pa.cumsum() - ranked.pa
    return ranked[covered_before < share * ranked.pa.sum()]


def split_hitter_files(hitters):
    """For each season, the file with fewer plate appearances is the one filtered to aces."""
    every = pd.concat(hitters, ignore_index=True)
    every["file"] = np.repeat(range(len(hitters)), [len(f) for f in hitters])
    parts = []
    for year, season in every.groupby("year"):
        totals = season.groupby("file").pa.sum().sort_values()
        if len(totals) != 2:
            raise ValueError(f"{year}: need exactly 2 hitter files (aces and everyone), found {len(totals)}")
        for file, group in zip(totals.index, ["ace", "all"]):
            parts.append(season[season.file == file].assign(group=group))
    rows = pd.concat(parts, ignore_index=True)
    rows["x"] = rows.xwoba.fillna(rows.woba)
    return rows.dropna(subset=["x"])


def season_table(rows):
    """One row per hitter and season: plate appearances and xwOBA against aces and everyone else."""
    rows = rows.assign(total=rows.pa * rows.x)
    wide = rows.pivot_table(index=["player_id", "year"], columns="group", values=["pa", "total"], aggfunc="sum").fillna(0)
    table = pd.DataFrame({
        "pa_ace": wide[("pa", "ace")], "sum_ace": wide[("total", "ace")],
        "pa_non": wide[("pa", "all")] - wide[("pa", "ace")],
        "sum_non": wide[("total", "all")] - wide[("total", "ace")],
    }).reset_index()
    names = rows.drop_duplicates("player_id").set_index("player_id").player_name
    return table.assign(name=table.player_id.map(names))


def leaderboard(table):
    """Pool seasons, then compare each hitter with the league against the same group of pitchers."""
    t = table.groupby(["player_id", "name"])[["pa_ace", "sum_ace", "pa_non", "sum_non"]].sum().reset_index()
    league_ace = t.sum_ace.sum() / t.pa_ace.sum()
    league_non = t.sum_non.sum() / t.pa_non.sum()
    league_all = (t.sum_ace.sum() + t.sum_non.sum()) / (t.pa_ace.sum() + t.pa_non.sum())

    t = t[(t.pa_ace > 0) & (t.pa_non > 0)].copy()
    t["pa"] = t.pa_ace + t.pa_non
    t["res_ace"] = t.sum_ace / t.pa_ace - league_ace
    t["res_non"] = t.sum_non / t.pa_non - league_non
    t["adj_xwoba"] = league_all + (t.pa_ace * t.res_ace + t.pa_non * t.res_non) / t.pa
    t["holds_up"] = t.pa_ace / (t.pa_ace + SPLIT_PAD) * (t.res_ace - t.res_non)
    t["ace_xwoba"] = league_ace + t.res_non + t.holds_up
    t["non_xwoba"] = league_non + t.res_non
    league = {"ace": league_ace, "non": league_non, "all": league_all, "pa": int(table.pa_ace.sum() + table.pa_non.sum())}
    return t.sort_values("ace_xwoba", ascending=False), league


def repeatability(table, min_ace_pa=80):
    """Does a hitter's edge against aces carry into the next season? Compare it with overall hitting."""
    s = table[(table.pa_ace >= min_ace_pa) & (table.pa_non > 0)].copy()
    for group in ("ace", "non"):
        by_year = table.groupby("year")[[f"sum_{group}", f"pa_{group}"]].sum()
        league = by_year[f"sum_{group}"] / by_year[f"pa_{group}"]
        s[f"res_{group}"] = s[f"sum_{group}"] / s[f"pa_{group}"] - s.year.map(league)
    s["gap"] = s.res_ace - s.res_non
    s["overall"] = (s.pa_ace * s.res_ace + s.pa_non * s.res_non) / (s.pa_ace + s.pa_non)
    return s.merge(s.assign(year=s.year - 1), on=["player_id", "year"], suffixes=("", "_next"))


def next_season_prediction(pairs, samples=2000):
    """How well does each stat track next season against aces? Intervals resample whole hitters."""
    rng = np.random.default_rng(7)
    groups = [g for _, g in pairs.groupby("player_id")]
    draws = [pd.concat([groups[i] for i in rng.integers(0, len(groups), len(groups))]) for _ in range(samples)]
    lines = []
    for column, label in [("res_ace", "this season against aces"), ("overall", "this season against all pitching")]:
        low, high = np.quantile([d[column].corr(d.res_ace_next) for d in draws], [0.025, 0.975])
        lines.append(f"  {label}: {pairs[column].corr(pairs.res_ace_next):.2f} ({low:.2f} to {high:.2f})")
    return len(groups), lines


def write_links(data):
    pitchers, _ = read_downloads(data)
    links = [(f"Pitchers {y}", pitcher_url(y)) for y in [SEASONS[0] - 1, *SEASONS]]
    have = set(pd.concat(pitchers).year) if pitchers else set()
    if have >= {SEASONS[0] - 1, *SEASONS}:
        raw = pd.concat(pitchers, ignore_index=True)
        links = []
        for year in SEASONS:
            aces = pick_aces(rate_pitchers(raw, year)).player_id
            links += [(f"Hitters vs aces {year}", hitter_url(year, aces)), (f"All hitters {year}", hitter_url(year))]
    items = "".join(f'<li style="margin:14px 0"><a href="{url.replace("&", "&amp;")}">{label}</a></li>' for label, url in links)
    (data / "links.html").write_text(
        "<!doctype html><meta charset=utf-8><title>Downloads</title>"
        "<body style='font:18px sans-serif;margin:40px'><h1>Click each link once</h1>"
        f"<ol>{items}</ol></body>", encoding="utf-8")
    print(f"{len(links)} links written to {data / 'links.html'}")


def run(data):
    pitchers, hitters = read_downloads(data)
    raw = pd.concat(pitchers, ignore_index=True)
    table = season_table(split_hitter_files(hitters))
    board, league = leaderboard(table)
    pairs = repeatability(table)
    out = ROOT / "results"
    out.mkdir(exist_ok=True)
    board.to_csv(out / "leaderboard.csv", index=False)  # player level: kept out of git

    regulars = board[board.pa >= 1000]
    totals = table.groupby("player_id")[["sum_ace", "sum_non", "pa_ace", "pa_non"]].sum().loc[regulars.player_id]
    unadjusted = (totals.sum_ace + totals.sum_non) / (totals.pa_ace + totals.pa_non)
    biggest_move = (regulars.set_index("player_id").adj_xwoba - unadjusted).abs().max()
    players, prediction = next_season_prediction(pairs)
    summary = [
        f"league xwOBA vs aces {league['ace']:.3f}, vs everyone else {league['non']:.3f}, graded PA {league['pa']:,}",
        f"hitters with 1000+ PA: {len(regulars)}",
        f"largest opponent adjustment among them: {biggest_move:.4f}",
        f"season pairs: {len(pairs)} from {players} hitters",
        "correlation with next season's xwOBA against aces (95% interval):", *prediction,
        f"year-to-year correlation, edge against aces: {pairs.gap.corr(pairs.gap_next):.2f}",
        f"year-to-year correlation, overall hitting: {pairs.overall.corr(pairs.overall_next):.2f}",
        "", "Top 10 by xwOBA against aces (1000+ PA)",
        regulars.head(10)[["name", "ace_xwoba", "adj_xwoba", "pa_ace"]].round(3).to_string(index=False),
        "", "Holds up best", regulars.nlargest(5, "holds_up")[["name", "holds_up", "pa_ace"]].round(3).to_string(index=False),
        "", "Fades most", regulars.nsmallest(5, "holds_up")[["name", "holds_up", "pa_ace"]].round(3).to_string(index=False),
    ]
    for year in SEASONS:
        aces = pick_aces(rate_pitchers(raw, year))
        summary.append(f"\n{year}: {len(aces)} aces, rating cutoff {aces.rating.max():.3f}")
    (out / "summary.txt").write_text("\n".join(summary) + "\n", encoding="utf-8")
    print("\n".join(summary))

    from figures import draw
    draw(regulars, league, pairs, out / "figures")


if __name__ == "__main__":
    data = ROOT / "data"
    data.mkdir(exist_ok=True)
    {"links": write_links, "run": run}[sys.argv[1]](data)
