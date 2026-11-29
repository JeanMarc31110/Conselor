import pytest

from solvia.combo_equity import classify_combo, hero_river_equity_by_family
from solvia.pmu_hand_history import parse_session_xml
from solvia.postflop_ev import (
    average_future_terminal_ev,
    benchmark_call_range_families,
    benchmark_response_frequencies,
    compare_river_sizings,
    estimate_spot_bet_sizings,
    extract_river_responses,
    postflop_response_model,
    river_bet_ev,
)


def test_river_bet_ev_matches_hand_calculation_without_raises():
    # Pot 10, bet 5, 50% equity when called: net called EV = 5.
    # With 3 folds and 1 call, uniform prior gives pF=4/7, pC=2/7, pR=1/7.
    row = river_bet_ev(10, 5, 0.5, fold=3, call=1, raise_=0)
    assert row["ev_if_called"] == pytest.approx(5)
    assert row["response_posterior_mean"]["fold"] == pytest.approx(4 / 7)
    assert row["ev_bet"] == pytest.approx((4 * 10 + 2 * 5 - 1 * 5) / 7)
    assert row["ev_check"] is None
    assert row["ev_gain_vs_check"] is None


def test_river_check_ev_requires_a_separate_checking_range_equity():
    row = river_bet_ev(10, 5, 0.5, 3, 1, 0, equity_if_checked=0.3)
    assert row["ev_check"] == pytest.approx(3)
    assert row["ev_gain_vs_check"] == pytest.approx(row["ev_bet"] - 3)


def test_river_sizing_comparison_is_repeatable_and_marks_uncertainty():
    options = [
        {"label": "petit", "bet": 5, "fold": 8, "call": 3, "raise": 1},
        {"label": "gros", "bet": 10, "fold": 10, "call": 1, "raise": 1},
    ]
    a = compare_river_sizings(10, options, 0.25, samples=1000, seed=9)
    b = compare_river_sizings(10, options, 0.25, samples=1000, seed=9)
    assert a == b
    assert all(len(row["ev_interval_95"]) == 2 for row in a)
    assert all(row["ev_interval_95"][0] <= row["ev_median"] <= row["ev_interval_95"][1] for row in a)
    assert a[0]["uncertainty"].startswith("fréquences adverses")
    assert a[0]["decision_confidence"] in {"intervals_separated", "overlap_no_clear_winner"}


def test_pre_river_sizing_interval_includes_monte_carlo_equity_error():
    options = [{"label": "demi-pot", "bet": 5, "fold": 8, "call": 3, "raise": 1,
                "call_family_counts": [0, 0, 0, 0, 20]}]
    kwargs = {"equity_by_family": [None, None, None, None, 0.5],
              "family_counts": [0, 0, 0, 0, 20], "samples": 4000, "seed": 17}
    low_precision = compare_river_sizings(10, options, 0.5, equity_trials=100, **kwargs)[0]
    high_precision = compare_river_sizings(10, options, 0.5, equity_trials=100000, **kwargs)[0]
    low_width = low_precision["ev_interval_95"][1] - low_precision["ev_interval_95"][0]
    high_width = high_precision["ev_interval_95"][1] - high_precision["ev_interval_95"][0]
    assert low_width > high_width
    assert "Monte-Carlo" in low_precision["uncertainty"]


def test_pre_river_equity_family_result_is_cached():
    from solvia.combo_equity import _hero_equity_by_family_cached, hero_equity_by_family
    _hero_equity_by_family_cached.cache_clear()
    first = hero_equity_by_family(["AH", "QD"], ["2S", "7S", "KC"], trials=100)
    before = _hero_equity_by_family_cached.cache_info().hits
    second = hero_equity_by_family(["AH", "QD"], ["2S", "7S", "KC"], trials=100)
    after = _hero_equity_by_family_cached.cache_info().hits
    assert first == second
    assert after == before + 1


def test_turn_and_flop_runouts_are_exhaustive_and_board_errors_rejected():
    turn_deck = [card for card in range(52) if card not in {0, 1, 2, 3, 4, 5}]
    flop_deck = [card for card in range(52) if card not in {0, 1, 2, 3, 4}]
    turn = average_future_terminal_ev([0, 1, 2, 3], turn_deck, lambda board: board[-1])
    flop = average_future_terminal_ev([0, 1, 2], flop_deck, lambda board: 1)
    assert turn["runouts"] == 46
    assert flop["runouts"] == 1081
    assert flop["mean"] == 1
    with pytest.raises(ValueError):
        average_future_terminal_ev([0, 1], list(range(52)), lambda board: 0)


def test_river_equity_is_exact_per_family_and_missed_draw_is_not_a_draw():
    result = hero_river_equity_by_family(
        ["AS", "KS"], ["QS", "JS", "TS", "2D", "3C"],
    )
    assert result["enumerated_combos"] == 990
    assert sum(result["combo_counts"]) == 990
    assert all(value == 1.0 for value in result["equity_by_family"] if value is not None)
    assert classify_combo(( (14, 0), (13, 1) ), ((12, 2), (11, 3), (7, 0), (4, 1), (2, 2))) == 0


def test_ten_rank_is_parsed_in_both_equity_and_board_texture_paths():
    from solvia.combo_equity import _cards
    from solvia.range_estimate import board_texture
    assert _cards(["10S", "AS"]) == ((10, 0), (14, 0))
    assert board_texture(["10S", "JH", "QD"]) is not None


def test_pmu_parser_exposes_board_at_each_street():
    from pathlib import Path
    fixture = Path("tests/fixtures/pmu_history/session.xml")
    games = parse_session_xml(fixture.read_bytes())
    game = next(row for row in games if row["gamecode"] == "g-open-cbet")
    assert game["boards_by_street"]["flop"] == ["2S", "4H", "6D"]
    assert game["boards_by_street"]["turn"] == ["2S", "4H", "6D", "8C"]
    assert game["boards_by_street"]["river"] == game["board"]


def test_pmu_history_extraction_reconstructs_incremental_pot_without_names():
    game = {
        "gamecode": "g-verified-sums", "players": ("secret1", "secret2"),
        "complete": True, "board": ["AS", "KD", "7C", "4H", "2S"],
        "boards_by_street": {"flop": ["AS", "KD", "7C"], "turn": ["AS", "KD", "7C", "4H"],
                             "river": ["AS", "KD", "7C", "4H", "2S"]},
        "pockets": {},
        "player_data": {"secret1": {"bet": "8.5"}, "secret2": {"bet": "4"}},
        "startdate": "2026-11-01 10:00:00",
        "actions": [
            {"street": "blinds", "player": "secret1", "action": "small_blind", "sum": "0.5"},
            {"street": "blinds", "player": "secret2", "action": "big_blind", "sum": "1"},
            {"street": "flop", "player": "secret1", "action": "bet", "sum": "3"},
            {"street": "flop", "player": "secret2", "action": "call", "sum": "3"},
            {"street": "river", "player": "secret1", "action": "bet", "sum": "5"},
            {"street": "river", "player": "secret2", "action": "fold", "sum": "0"},
        ],
    }
    rows = extract_river_responses([game])
    assert [{key: row[key] for key in ("date", "size_bucket", "response")} for row in rows] == [
        {"date": "2026-11-01 10:00:00", "size_bucket": "33-67%", "response": "fold"}
    ]
    assert all("secret" not in repr(row) for row in rows)


def test_response_benchmark_uses_later_hands_as_holdout():
    rows = [
        {"date": f"2026-11-{day:02} 10:00:00", "size_bucket": "33-67%",
         "response": ("fold", "call", "raise")[day % 3], "_hand_key": str(day),
         "sizing_verified": True, "street": "river", "big_blind_eur": "0.10"}
        for day in range(1, 21)
    ]
    report = benchmark_response_frequencies(rows)
    assert report["status"] == "evaluated"
    assert report["train_observations"] == 16
    assert report["test_observations"] == 4
    assert report["train_date_end"] < report["test_date_start"]
    assert "contrefactuelle" in report["limitation"]


def test_call_range_benchmark_splits_hands_and_reports_showdown_selection():
    rows = [
        {"date": f"2026-11-{day:02} 10:00:00", "sizing_verified": True,
         "response": "call", "call_family": day % 5, "_hand_key": str(day),
         "big_blind_eur": "0.1", "street": "river", "size_bucket": "33-67%"}
        for day in range(1, 21)
    ]
    report = benchmark_call_range_families(rows)
    assert report["status"] == "evaluated"
    assert report["train_showdown_calls"] == 16
    assert report["test_showdown_calls"] == 4
    assert "selected by reaching showdown" in report["limitation"]


def test_live_ev_gate_requires_matching_context_and_enough_calibration_rows(monkeypatch):
    spot = {
        "room": "pmu", "game_format": "cash", "street": "river", "pot_bb": 10,
        "to_call_bb": 0, "history_incomplete": None,
        "table_limit": {"label": "0,05 €/0,10 €", "big_blind_eur": 0.10},
        "hero": {"cards": ["AS", "KS"], "committed_bb": 0, "position": "BTN/SB", "stack_bb": 100},
        "board": ["QS", "JS", "TS", "2D", "3C"],
        "actions": [],
        "opponents": [{"position": "BB", "name": "villain", "folded": False,
                       "stack_bb": 100, "committed_bb": 0}],
        "active_opponents": [{"position": "BB"}],
        "limits": {"can_bet": True, "can_check": True, "min_bet_to_bb": 1,
                   "max_total_bb": 100},
    }
    from solvia.combo_equity import hero_river_equity_by_family
    available = [i for i, value in enumerate(
        hero_river_equity_by_family(spot["hero"]["cards"], spot["board"])["equity_by_family"]
    ) if value is not None]
    rows = []
    for bucket in ("<33%", "33-67%", "67-100%", ">100%"):
        for index in range(35):
            rows.append({
                "sizing_verified": True, "big_blind_eur": "0.10", "street": "river",
                "texture": "monotone", "size_bucket": bucket,
                "response": "call" if index < 28 else "fold" if index < 34 else "raise",
                "call_family": available[index % len(available)] if index < 28 else None,
            })
    estimate = estimate_spot_bet_sizings(spot, observations=rows, samples=200)
    assert estimate["status"] == "estimated"
    assert len(estimate["results"]) == 4
    assert all(row["observations"] == 35 for row in estimate["results"])
    assert any("EV de check non mesurée" in reason for reason in estimate["assumptions"])
    monkeypatch.setattr("solvia.postflop_ev.load_recent_postflop_responses", lambda: rows)
    from solvia.range_estimate import range_estimate_line
    line = range_estimate_line(spot, [])
    assert "EV conditionnelle pmu, sans EV de check" in line
    assert "n=35/" in line
    spot["room"] = "pokerstars"
    monkeypatch.setattr("solvia.stars_postflop_history.load_recent_stars_postflop_responses",
                        lambda: rows)
    stars_estimate = estimate_spot_bet_sizings(spot, samples=200)
    assert stars_estimate["status"] == "estimated"
    assert "pool pokerstars" in stars_estimate["assumptions"][0]
    stars_line = range_estimate_line(spot, [])
    assert "EV conditionnelle pokerstars, sans EV de check" in stars_line
    from solvia.advisor import short_prompt
    stars_prompt = short_prompt(spot, [])
    assert "EV conditionnelle pokerstars, sans EV de check" in stars_prompt
    spot["room"] = "pmu"
    assert estimate_spot_bet_sizings(spot, observations=rows, equity_trials=0)["status"] == "unavailable"


def test_response_model_rejects_unverified_sizes_and_uses_texture_fallback():
    rows = [
        {"sizing_verified": False, "big_blind_eur": "0.1", "street": "river",
         "size_bucket": "<33%", "response": "call", "call_family": 4},
    ]
    result = postflop_response_model(
        rows, big_blind_eur=0.1, street="river", size_bucket="<33%",
        min_responses=1, min_call_hands=1,
    )
    assert result["status"] == "insufficient_responses"


@pytest.mark.parametrize("args", [(0, 1, 0.5, 0, 0, 0), (10, 1, 1.1, 0, 0, 0)])
def test_invalid_river_spot_is_rejected(args):
    with pytest.raises(ValueError):
        river_bet_ev(*args)
