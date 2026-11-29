import pytest

from solvia.combo_equity import (
    classify_combo,
    combo_family_weights,
    combo_range_from_families,
    hero_equity_percent_ranges,
    transition_combo_range,
    transition_family_weights,
    update_combo_range,
)


@pytest.mark.parametrize(
    "previous_board,board,blockers,prior_family",
    [
        # A flop flush draw becomes a made flush when the fourth suit card lands.
        (["JS", "7S", "5S"], ["JS", "7S", "5S", "4S"], ["8H", "JC"], 2),
        # A four-card straight draw becomes a made straight on the turn.
        (["QC", "9D", "2S"], ["QC", "9D", "2S", "JH"], ["AC", "KD"], 2),
        # One pair can improve to two pair when a hole-card rank falls.
        (["JH", "7C", "5D"], ["JH", "7C", "5D", "2D"], ["AS", "KD"], 3),
        # On the river, a board pair can turn trips into a full house.
        (["JH", "7C", "5D", "2S"], ["JH", "7C", "5D", "2S", "JD"], ["AC", "KD"], 3),
    ],
)
def test_family_mass_moves_to_made_value_after_board_improves(
    previous_board, board, blockers, prior_family,
):
    prior = [0.0] * 5
    prior[prior_family] = 1.0

    transitioned = transition_family_weights(prior, previous_board, board, blockers)

    assert transitioned is not None
    assert sum(transitioned) == pytest.approx(1.0)
    assert transitioned[4] > 0.0


def test_completed_flush_moves_most_flop_draw_weight_into_strong_value():
    transitioned = transition_family_weights(
        [0, 0, 1, 0, 0], ["JS", "7S", "5S"], ["JS", "7S", "5S", "4S"],
        ["8H", "JC"],
    )

    assert transitioned[4] > 0.80


def test_family_transition_rejects_collisions_and_non_prefix_boards():
    assert transition_family_weights(
        [0, 0, 1, 0, 0], ["JS", "7S", "5S"], ["JS", "7S", "5S", "4D"],
        ["4D", "JC"],
    ) is None
    assert transition_family_weights(
        [0, 0, 1, 0, 0], ["JS", "7S", "5S"], ["JS", "7S", "5S", "4D"],
        ["8H", "JC"],
    ) is not None
    assert transition_family_weights(
        [0, 0, 1, 0, 0], ["JS", "7S", "5S"], ["JS", "7S", "6S", "4D"],
        ["8H", "JC"],
    ) is None


def test_combo_bayes_update_multiplies_each_combo_by_its_current_family_likelihood():
    board = ["2C", "7D", "9H"]
    prior = combo_range_from_families(board, [1, 1, 1, 1, 1], ["AS", "KD"])
    assert prior is not None
    air = next(combo for combo in prior if classify_combo(combo, ((2, 3), (7, 2), (9, 1))) == 0)
    value = next(combo for combo in prior if classify_combo(combo, ((2, 3), (7, 2), (9, 1))) == 4)

    posterior = update_combo_range(prior, [1, 1, 1, 1, 5], board)

    assert posterior is not None
    assert sum(posterior.values()) == pytest.approx(1.0)
    assert (posterior[value] / posterior[air]) / (prior[value] / prior[air]) == pytest.approx(5.0)


def test_combo_posterior_removes_blockers_and_reclassifies_completed_flush_draws():
    flop = ["JS", "7S", "5S"]
    turn = ["JS", "7S", "5S", "4S"]
    hero = ["8H", "JC"]
    posterior = combo_range_from_families(flop, [0, 0, 1, 0, 0], hero)

    transitioned = transition_combo_range(posterior, turn, hero)
    families = combo_family_weights(transitioned, turn)

    assert transitioned is not None and families is not None
    assert sum(transitioned.values()) == pytest.approx(1.0)
    blocked = {"JS", "7S", "5S", "4S", "8H", "JC"}
    assert all(not blocked.intersection(combo) for combo in transitioned)
    assert families[4] > 0.80


@pytest.mark.parametrize(
    "flop,board,blockers,family",
    [
        (["QC", "9D", "2S"], ["QC", "9D", "2S", "JH"], ["AC", "KD"], 2),
        (["JH", "7C", "5D"], ["JH", "7C", "5D", "2D"], ["AS", "KD"], 3),
        (["JH", "7C", "5D", "2S"], ["JH", "7C", "5D", "2S", "JD"], ["AC", "KD"], 3),
    ],
)
def test_combo_transition_reclassifies_straight_and_board_pair_improvements(
    flop, board, blockers, family,
):
    prior_families = [0.0] * 5
    prior_families[family] = 1.0
    prior = combo_range_from_families(flop, prior_families, blockers)

    transitioned = transition_combo_range(prior, board, blockers)
    families = combo_family_weights(transitioned, board)

    assert transitioned is not None and families is not None
    assert sum(transitioned.values()) == pytest.approx(1.0)
    assert all(not (set(combo) & (set(_cards_for_test(board)) | set(_cards_for_test(blockers))))
               for combo in transitioned)
    assert any(
        classify_combo(combo, _cards_for_test(flop))
        != classify_combo(combo, _cards_for_test(board))
        for combo in transitioned
    )


def test_combo_range_updates_and_equity_fail_closed_on_invalid_cards_or_ranges():
    board = ["2C", "7D", "9H"]
    valid = combo_range_from_families(board, [1, 1, 1, 1, 1], ["AS", "KD"])

    assert combo_range_from_families(["2C", "2C", "9H"], [1, 1, 1, 1, 1]) is None
    assert update_combo_range(valid, [1, 1], board) is None
    assert transition_combo_range(valid, board, ["2C"]) is None
    assert hero_equity_percent_ranges(["AS", "KD"], board, [None]) is None
    assert hero_equity_percent_ranges(["AS", "KD"], board, []) is None


def _cards_for_test(cards):
    """Small independent notation parser for transition assertions."""
    ranks = {str(rank): rank for rank in range(2, 10)}
    ranks.update({"T": 10, "J": 11, "Q": 12, "K": 13, "A": 14})
    suits = {"S": 0, "H": 1, "D": 2, "C": 3}
    return tuple((ranks[card[:-1].upper()], suits[card[-1].upper()]) for card in cards)
