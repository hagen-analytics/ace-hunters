"""Checks on made-up data, so they run without any downloads."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import ace  # noqa: E402


def test_aces_cover_the_requested_share():
    rated = pd.DataFrame({"player_id": range(10), "pa": [100] * 10, "rating": [0.25 + i / 100 for i in range(10)]})
    assert list(ace.pick_aces(rated).player_id) == [0, 1]


def hitter_file(pa, x):
    return pd.DataFrame({"player_id": [1, 2], "player_name": ["A, One", "B, Two"], "year": [2024, 2024],
                         "pa": pa, "xwoba": x, "woba": x})


def test_non_ace_results_come_from_subtraction():
    aces = hitter_file([100, 100], [0.300, 0.250])
    everyone = hitter_file([500, 500], [0.380, 0.290])
    table = ace.season_table(ace.split_hitter_files([everyone, aces])).set_index("player_id")
    assert table.pa_non[1] == 400
    assert abs(table.sum_non[1] / 400 - 0.400) < 1e-9


def test_hitter_with_average_gap_does_not_move():
    aces = hitter_file([100, 100], [0.350, 0.250])
    everyone = hitter_file([500, 500], [0.390, 0.290])
    board, league = ace.leaderboard(ace.season_table(ace.split_hitter_files([aces, everyone])))
    assert abs(league["ace"] - 0.300) < 1e-9
    assert board.holds_up.abs().max() < 1e-9


def test_hitter_file_with_strikeout_columns_is_not_read_as_pitchers(tmp_path):
    hitter_file([1, 1], [0.3, 0.3]).assign(k_percent=20, bb_percent=8).to_csv(tmp_path / "a.csv", index=False)
    pitchers, hitters = ace.read_downloads(tmp_path)
    assert (len(pitchers), len(hitters)) == (0, 1)
