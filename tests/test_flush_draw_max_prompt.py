import pytest

from solvia.advisor import RoutedAdvisor, build_messages, delta_prompt, prompt_for_turn, short_prompt
from solvia.hand_memory import HandMemory
from solvia.hand_facts import verify_hand_facts


FACTS_LINE = "Faits vérifiés (code, prioritaires sur toute raison passée):"
FACTS_AUTHORITY = "Si les faits disent aucun tirage, n'annonce aucun tirage ; n'annonce que la catégorie indiquée."
OLD_ACE_ONLY_RULE = "tirage couleur max seulement si l'As de cette couleur est dans tes cartes connues"


@pytest.fixture
def spot_factory():
    def make(hand, hero_cards, board):
        opponent = {
            "position": "BB", "name": "vilain", "stack_bb": 30.0,
            "committed_bb": 1.0, "folded": False,
        }
        return {
            "hand": hand,
            "street": "flop",
            "game_format": "cash",
            "hero": {"position": "BTN", "cards": hero_cards, "stack_bb": 30.0, "committed_bb": 0.0},
            "opponents": [opponent],
            "active_opponents": [opponent],
            "board": board,
            "pot_bb": 3.0,
            "actions": [],
            "limits": {
                "to_call_bb": 1.0,
                "can_fold": True,
                "can_check": False,
                "can_call": True,
                "can_bet": False,
                "can_raise": True,
                "min_bet_to_bb": None,
                "min_raise_to_bb": 2.0,
                "max_total_bb": 30.0,
            },
        }
    return make


@pytest.fixture(params=[
    pytest.param(("QcJc-non-max", ["QC", "JC"], ["AC", "6S", "7C"]),
                 id="QcJc-Ac6s7c-non-max-KcTc-possible"),
    pytest.param(("KcJc-max", ["KC", "JC"], ["AC", "6S", "7C"]),
                 id="KcJc-Ac6s7c-max"),
    pytest.param(("JcTc-non-max", ["JC", "TC"], ["KC", "6S", "QC"]),
                 id="JcTc-Kc6sQc-non-max"),
    pytest.param(("Ah5h-nut", ["AH", "5H"], ["KC", "2H", "TH"]),
                 id="Ah5h-Kc2hTh-nut"),
])
def flush_draw_case(request):
    return request.param


def assert_general_nut_draw_rule(text):
    assert FACTS_LINE in text
    assert FACTS_AUTHORITY in text
    assert OLD_ACE_ONLY_RULE not in text


def test_general_nut_draw_rule_is_in_initial_and_delta_prompts(spot_factory):
    spot = spot_factory("prompt", ["QC", "JC"], ["AC", "6S", "7C"])
    initial = build_messages(spot, [])
    assert_general_nut_draw_rule("\n".join(message["content"] for message in initial))
    assert_general_nut_draw_rule(short_prompt(spot, []))

    memory = HandMemory()
    memory.hand_id = spot["hand"]
    memory.entries = [{"street": "preflop", "action": "raise", "size_bb": 2.5, "reason": "ancienne raison"}]
    memory.last_board = []
    delta = build_messages(spot, [], memory)
    assert_general_nut_draw_rule("\n".join(message["content"] for message in delta))
    assert_general_nut_draw_rule(delta_prompt(spot, [], memory))


def test_route_switch_prompts_keep_general_nut_draw_rule_and_board(spot_factory):
    hu = spot_factory("switch", ["QC", "JC"], ["AC", "6S", "7C"])
    second = {"position": "CO", "name": "vilain-2", "stack_bb": 30.0,
              "committed_bb": 1.0, "folded": False}
    multiway = {**hu, "opponents": [*hu["opponents"], second],
                "active_opponents": [*hu["active_opponents"], second]}
    captured = []

    class FakeAdvisor:
        def __init__(self, name):
            self.name = name

        def advise(self, spot, stats, memory=None):
            captured.append((self.name, prompt_for_turn(spot, stats, memory)))
            return {"decision": {"action": "call"}}

    memory = HandMemory()
    memory.entries = [{"street": "preflop", "action": "raise", "size_bb": 2.5, "reason": "ancienne raison"}]
    routed = RoutedAdvisor(FakeAdvisor("luna"), FakeAdvisor("sol"))
    routed.advise(hu, [], memory=memory)
    routed.advise(multiway, [], memory=memory)
    routed.advise(hu, [], memory=memory)

    assert [name for name, _ in captured] == ["luna", "sol", "luna"]
    for _, prompt in captured:
        assert_general_nut_draw_rule(prompt)
        assert "Board: A♣ 6♠ 7♣" in prompt


def test_regression_fixtures_supply_cards_and_board_without_forcing_advice(
        flush_draw_case, spot_factory):
    hand, hero_cards, board = flush_draw_case
    spot = spot_factory(hand, hero_cards, board)
    prompt = short_prompt(spot, [])
    suits = {"S": "♠", "H": "♥", "D": "♦", "C": "♣"}
    assert "cartes " + " ".join(card[:-1] + suits[card[-1]] for card in hero_cards) in prompt
    assert "Board: " + " ".join(card[:-1] + suits[card[-1]] for card in board) in prompt
    assert_general_nut_draw_rule(prompt)
    facts = verify_hand_facts(hero_cards, board, "flop")
    suit = "H" if hero_cards[0].endswith("H") else "C"
    draw = next(draw for draw in facts["flush_draws"] if draw["suit"] == suit)
    expected_max = hand in ("KcJc-max", "Ah5h-nut")
    assert draw["max"] is expected_max
    glyph = "♥" if suit == "H" else "♣"
    assert (f"tirage couleur: {glyph} max" if expected_max else f"tirage couleur: {glyph} non max") in facts["line"]
