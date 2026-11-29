import pytest

from solvia.hand_facts import HAND_FACTS_VERSION, verify_hand_facts


@pytest.mark.parametrize(
    "hero,board,category,best_five,kickers,description",
    [
        (["Jh", "Th"], ["Ks", "2h", "Qc", "7s", "2s"], "paire",
         ["2S", "2H", "KS", "QC", "JH"], ["K", "Q", "J"], "paire de 2"),
        (["Qd", "9d"], ["9c", "3s", "7s", "Kc", "Jh"], "paire",
         ["9D", "9C", "KC", "QD", "JH"], ["K", "Q", "J"], "paire de 9"),
        (["As", "4c"], ["Kc", "6d", "Jc", "8c"], "hauteur",
         ["AS", "KC", "JC", "8C", "6D"], ["K", "J", "8", "6"], "hauteur A"),
        (["Qc", "9c"], ["5c", "Td", "Qs", "2d", "Qd"], "brelan",
         ["QC", "QS", "QD", "TD", "9C"], ["T", "9"], "brelan de Q"),
        (["Qh", "9d"], ["Kh", "Th", "7d", "Ts", "4h"], "paire",
         ["TH", "TS", "KH", "QH", "9D"], ["K", "Q", "9"], "paire de T"),
        (["As", "4s"], ["Qs", "Tc", "2s", "6h", "Jh"], "hauteur",
         ["AS", "QS", "JH", "TC", "6H"], ["Q", "J", "T", "6"], "hauteur A"),
        (["Kd", "8d"], ["4c", "7d", "8s", "6c"], "paire",
         ["8S", "8D", "KD", "7D", "6C"], ["K", "7", "6"], "paire de 8"),
        (["Qc", "Qd"], ["7c", "Qh", "7h"], "full",
         ["QC", "QD", "QH", "7C", "7H"], [], "full Q par 7"),
        (["Kc", "Kh"], ["7c", "7d", "8s", "2h", "3c"], "deux paires",
         ["KC", "KH", "7C", "7D", "8S"], ["8"], "deux paires K et 7"),
        (["As", "Kc"], ["7c", "7d", "8s", "8h", "2c"], "deux paires",
         ["8S", "8H", "7C", "7D", "AS"], ["A"], "deux paires 8 et 7"),
        (["7c", "7d"], ["7h", "7s", "8c", "2h", "3c"], "carré",
         ["8C", "7S", "7H", "7D", "7C"], ["8"], "carré de 7"),
        (["As", "Ah"], ["Ac", "7c", "7d", "2s", "3h"], "full",
         ["AS", "AH", "AC", "7C", "7D"], [], "full A par 7"),
        (["As", "Kd"], ["2c", "3h", "4s", "5d", "9c"], "quinte",
         ["AS", "5D", "4S", "3H", "2C"], [], "quinte au 5"),
        (["9s", "8s"], ["5s", "6s", "7s", "2d", "Kc"], "quinte flush",
         ["9S", "8S", "7S", "6S", "5S"], [], "quinte flush au 9"),
        (["As", "2s"], ["3s", "4s", "5s", "Kc", "Qd"], "quinte flush",
         ["AS", "5S", "4S", "3S", "2S"], [], "quinte flush au 5"),
        (["Ah", "Ad"], ["Ac", "Kh", "Kd", "Ks", "2c"], "full",
         ["AH", "AD", "AC", "KH", "KD"], [], "full A par K"),
        (["2c", "3d"], ["As", "Ks", "Qs", "Js", "Ts"], "quinte flush",
         ["AS", "KS", "QS", "JS", "TS"], [], "quinte flush au A"),
    ],
)
def test_best_five_categories_and_kickers(hero, board, category, best_five, kickers, description):
    facts = verify_hand_facts(hero, board)

    assert facts["available"] is True
    assert facts["category"] == category
    assert sorted(facts["best_five"]) == sorted(best_five)
    assert facts["kickers"] == kickers
    assert facts["description"] == description
    assert facts["line"].startswith("Faits vérifiés (code, prioritaires sur toute raison passée): ")


@pytest.mark.parametrize(
    "hero,board,suit,is_max,hero_suited,hero_highest,draw_type,missing",
    [
        (["Qc", "Jc"], ["Ac", "6s", "7c"], "C", False, 2, "Q", None, []),
        (["Kc", "Jc"], ["Ac", "6s", "7c"], "C", True, 2, "K", None, []),
        (["Jc", "Tc"], ["Kc", "6s", "Qc"], "C", False, 2, "J", "open_ended", ["9", "A"]),
        (["Ah", "5h"], ["Kc", "2h", "Th"], "H", True, 2, "A", None, []),
    ],
)
def test_flush_draw_nut_status_and_straight_draws(
        hero, board, suit, is_max, hero_suited, hero_highest, draw_type, missing):
    facts = verify_hand_facts(hero, board)

    draw = next(draw for draw in facts["flush_draws"] if draw["suit"] == suit)
    assert draw["total"] == 4
    assert draw["hero_cards"] == hero_suited
    assert draw["hero_highest"] == hero_highest
    assert draw["max"] is is_max
    assert facts["straight_draw"]["type"] == draw_type
    assert facts["straight_draw"]["missing_ranks"] == missing


def test_turn_gutshot_and_river_has_no_draws():
    turn = verify_hand_facts(["Kd", "8d"], ["4c", "7d", "8s", "6c"])
    river = verify_hand_facts(["As", "4s"], ["Qs", "Tc", "2s", "6h", "Jh"])
    four_suit_cards_on_board = verify_hand_facts(["As", "Kd"], ["2c", "5c", "8c", "Jc"])

    assert turn["straight_draw"] == {
        "type": "gutshot", "missing_ranks": ["5"], "board_only_ranks": [],
    }
    assert river["flush_draws"] == []
    assert river["straight_draw"] == {
        "type": None, "missing_ranks": [], "board_only_ranks": [],
    }
    assert river["category"] == "hauteur"
    assert four_suit_cards_on_board["color_counts"]["C"] == {"total": 4, "hero": 0}
    assert four_suit_cards_on_board["flush_draws"][0]["max"] is False


def test_board_plays_and_flush_draw_does_not_claim_unbeatable_hand():
    board_plays = verify_hand_facts(["2c", "3d"], ["As", "Ks", "Qs", "Js", "Ts"])
    paired_board_draw = verify_hand_facts(["Kc", "Jc"], ["Ac", "6c", "7d", "7h"])

    assert board_plays["board_plays"] is True
    assert "board seul=oui" in board_plays["line"]
    assert paired_board_draw["board_paired"] is True
    assert "board pairé: full/carré possibles" in paired_board_draw["line"]
    assert "imbattable" not in paired_board_draw["line"]


def test_board_two_pairs_and_three_pair_candidates_select_the_best_two():
    board_two_pair = verify_hand_facts(["2h", "3d"], ["Ac", "Ad", "Kh", "Ks", "5c"])
    three_pair_candidates = verify_hand_facts(
        ["8c", "7h"], ["8d", "7d", "5h", "5s", "2c"])

    assert board_two_pair["category"] == "deux paires"
    assert board_two_pair["description"] == "deux paires A et K"
    assert board_two_pair["kickers"] == ["5"]
    assert board_two_pair["board_plays"] is True
    assert three_pair_candidates["category"] == "deux paires"
    assert three_pair_candidates["description"] == "deux paires 8 et 7"
    assert three_pair_candidates["kickers"] == ["5"]


@pytest.mark.parametrize(
    "hero,board,street,reason",
    [
        (["As", "As"], ["2c", "3d", "4h"], "flop", "dupliquée"),
        (["As", "??"], ["2c", "3d", "4h"], "flop", "inconnue"),
        (["As", "Kd"], ["2c"], "flop", "nombre de cartes du board invalide"),
        (None, ["2c", "3d", "4h"], "flop", "cartes héros absentes"),
    ],
)
def test_invalid_or_incomplete_inputs_are_explicitly_unavailable(hero, board, street, reason):
    facts = verify_hand_facts(hero, board, street)
    assert facts["available"] is False
    assert reason in facts["reason"]
    assert "indisponibles" in facts["line"]


def test_preflop_has_no_facts_and_valid_card_formats_are_normalized():
    preflop = verify_hand_facts(None, [])
    unicode_cards = verify_hand_facts(["A♠", "10♦"], ["2h", "3C", "4S"])

    assert HAND_FACTS_VERSION == "hand-facts-v2"
    assert preflop["line"] is None
    assert unicode_cards["available"] is True
    assert unicode_cards["best_five"][0] == "AS"


def test_inconsistent_street_is_explicitly_unavailable():
    facts = verify_hand_facts(["As", "Kd"], ["2c", "3d", "4h"], "turn")
    assert facts["available"] is False
    assert "street incohérente" in facts["reason"]


@pytest.mark.parametrize(
    "hero,board,category,description,draw_phrase",
    [
        (["Ad", "Td"], ["Ks", "4h", "As", "7s", "Qc"],
         "paire", "paire de A", "tirage couleur: aucun; tirage quinte: aucun tirage (river)"),
        (["8h", "7h"], ["3c", "Qd", "9d"],
         "hauteur", "hauteur Q", "tirage couleur: aucun; tirage quinte: aucun"),
        (["8h", "7h"], ["3c", "Qd", "9d", "7s"],
         "paire", "paire de 7", "tirage couleur: aucun; tirage quinte: aucun"),
        (["As", "7c"], ["Jh", "4s", "Kh", "6d"],
         "hauteur", "hauteur A", "tirage quinte: aucun"),
        (["Jd", "Jh"], ["8c", "Kd", "Qs"],
         "paire", "paire de J", "tirage quinte: aucun"),
        (["Jd", "Jh"], ["8c", "Kd", "Qs", "2s"],
         "paire", "paire de J", "tirage quinte: aucun"),
        (["Jc", "6c"], ["Th", "8c", "2h"],
         "hauteur", "hauteur J", "tirage couleur: aucun; backdoor couleur ♣ (3 cartes, 2 streets nécessaires"),
        (["As", "Js"], ["7c", "7d", "2s"],
         "paire", "paire de 7", "tirage couleur: aucun; backdoor couleur ♠ (3 cartes, 2 streets nécessaires"),
        (["As", "Js"], ["7c", "7d", "2s", "Ts"],
         "paire", "paire de 7", "tirage couleur: ♠ max (4 cartes dont 2 héros, hauteur A)"),
        (["Qs", "4s"], ["8s", "Kc", "7h"],
         "hauteur", "hauteur K", "tirage couleur: aucun; backdoor couleur ♠ (3 cartes, 2 streets nécessaires"),
        (["Qs", "4s"], ["8s", "Kc", "7h", "9c"],
         "hauteur", "hauteur K", "tirage couleur: aucun; tirage quinte: aucun"),
        (["Ac", "Tc"], ["Jc", "9d", "6s"],
         "hauteur", "hauteur A", "tirage couleur: aucun; backdoor couleur ♣ (3 cartes, 2 streets nécessaires"),
        (["Ac", "Tc"], ["Jc", "9d", "6s", "4h"],
         "hauteur", "hauteur A", "tirage couleur: aucun; tirage quinte: aucun"),
    ],
)
def test_real_cases_have_explicit_category_and_positive_or_negative_draws(
        hero, board, category, description, draw_phrase):
    facts = verify_hand_facts(hero, board)

    assert facts["available"] is True
    assert facts["category"] == category
    assert facts["description"] == description
    assert facts["line"].startswith(f"Faits vérifiés (code, prioritaires sur toute raison passée): main exacte = {description} (catégorie la plus haute)")
    assert draw_phrase in facts["line"]
    assert "comptage couleur connu" not in facts["line"]
    if len(board) < 5 and not facts["flush_draws"]:
        assert "tirage couleur: aucun" in facts["line"]
    if len(board) == 5:
        assert "aucun tirage (river)" in facts["line"]
