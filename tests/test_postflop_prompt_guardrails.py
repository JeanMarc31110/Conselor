import pytest

from solvia.advisor import (
    RoutedAdvisor,
    _EXPLOIT,
    _FreshHand,
    _HAND_CHECK,
    build_messages,
    delta_prompt,
    prompt_for_turn,
    short_prompt,
)
from solvia.hand_memory import HandMemory


GUARDRAILS = (
    "Les faits vérifiés par le code sur la combinaison et les tirages font autorité sur toute raison passée : ne les contredis pas.",
    "Si les faits disent aucun tirage, n'annonce aucun tirage ; n'annonce que la catégorie indiquée.",
    "Tu gardes stratégie et sizing. Le SPR, la largeur et les familles viennent de la fiche et de la ligne Estimation : ne les recalcule pas.",
    "Lis la ligne Estimation : Conselor a calculé les ranges, l'équité, la ligne et la taille, ne les réinvente pas. Joue exactement la ligne indiquée.",
    "La raison cite le mot Estimation et une largeur copiée telle quelle de cette ligne.",
    "La raison décrit l'action choisie (si check, ne dis pas mise).",
    "Lis chaque tapis sous son siège (HÉROS vs adversaire), sans les inverser.",
    "Si le pot affiché inclut déjà le bet adverse, cote du call = call/(pot+call), sans ajouter ce bet une seconde fois.",
    "Mise/relance de value si des mains moins bonnes paient réellement; un call défendable reste possible.",
)
EXPLOIT_KEYS = (
    "priorité aux infos adverses fiables (HUD k/n, observations précises)",
    "n'invente ni statistiques ni tendances de population",
    "Sans profil fiable, jeu équilibré et prudent",
    "Privilégie la value si moins bien paie réellement",
    "pas de 3-barrels automatiques",
    "call seulement si cotes et combos le justifient",
    "Multiway, bluffe moins et exige plus de value",
    "plus serré tôt et plus large au BTN",
    "défense BB profitable ni 3-bet de value/isolation",
    "Le solver hint préflop reste une référence",
    "Adapte au profil, pas à la limite; aucune table-selection automatique.",
)
OBSOLETE_NUT_DRAW_RULE = "seulement si l'As de cette couleur"
OBSOLETE_PAIR_RULE = "deux paires seulement si"


@pytest.fixture
def spot_factory():
    def make(*, hand, street, hero_cards, board, pot, call, hero_stack, villain_stack,
             villain_position="BB"):
        opponent = {
            "position": villain_position,
            "name": "vilain",
            "stack_bb": villain_stack,
            "committed_bb": call,
            "folded": False,
        }
        return {
            "hand": hand,
            "street": street,
            "game_format": "cash",
            "hero": {
                "position": "BTN",
                "cards": hero_cards,
                "stack_bb": hero_stack,
                "committed_bb": 0.0,
            },
            "opponents": [opponent],
            "active_opponents": [opponent],
            "board": board,
            "pot_bb": pot,
            "actions": [],
            "limits": {
                "to_call_bb": call,
                "can_fold": True,
                "can_check": False,
                "can_call": True,
                "can_bet": False,
                "can_raise": True,
                "min_bet_to_bb": None,
                "min_raise_to_bb": call * 2,
                "max_total_bb": hero_stack,
            },
        }
    return make


@pytest.fixture(params=[
    pytest.param({
        "hand": "pair-eight-turn", "street": "turn", "hero_cards": ["KD", "8D"],
        "board": ["4C", "7D", "8S", "6C"], "pot": 20.0, "call": 6.0,
        "hero_stack": 90.0, "villain_stack": 42.0,
    }, id="Kd8d-4c7d8s-6c"),
    pytest.param({
        "hand": "ace-five-turn", "street": "turn", "hero_cards": ["AH", "5H"],
        "board": ["KC", "2H", "TH", "AC"], "pot": 57.4, "call": 24.6,
        "hero_stack": 61.7, "villain_stack": 7.1,
    }, id="Ah5h-turn-raw-pot-call-stacks"),
    pytest.param({
        "hand": "ace-five-river", "street": "river", "hero_cards": ["AH", "5H"],
        "board": ["KC", "2H", "TH", "AC", "5S"], "pot": 143.6, "call": 61.5,
        "hero_stack": 61.7, "villain_stack": 7.1,
    }, id="Ah5h-river-raw-pot-call-stacks"),
    pytest.param({
        "hand": "jack-ten-clubs", "street": "flop", "hero_cards": ["JC", "TC"],
        "board": ["KC", "6S", "QC"], "pot": 12.0, "call": 4.0,
        "hero_stack": 80.0, "villain_stack": 70.0,
    }, id="JcTc-Kc6sQc"),
])
def raw_postflop_case(request):
    return request.param


def assert_guardrails(text):
    for phrase in GUARDRAILS:
        assert phrase in text
    assert "Faits vérifiés (code, prioritaires sur toute raison passée):" in text
    assert OBSOLETE_NUT_DRAW_RULE not in text
    assert OBSOLETE_PAIR_RULE not in text


def test_guardrails_are_in_initial_and_delta_prompts(spot_factory):
    case = {
        "hand": "prompt-turn", "street": "turn", "hero_cards": ["AH", "5H"],
        "board": ["KC", "2H", "TH", "AC"], "pot": 57.4, "call": 24.6,
        "hero_stack": 61.7, "villain_stack": 7.1,
    }
    spot = spot_factory(**case)
    initial_messages = build_messages(spot, [])
    initial_text = "\n".join(message["content"] for message in initial_messages)
    assert_guardrails(initial_text)
    assert_guardrails(short_prompt(spot, []))

    memory = HandMemory()
    memory.hand_id = spot["hand"]
    memory.entries = [{"street": "flop", "action": "call", "size_bb": None,
                       "reason": "raison antérieure possiblement fausse"}]
    memory.last_board = ["KC", "2H", "TH"]
    delta_messages = build_messages(spot, [], memory)
    delta_text = "\n".join(message["content"] for message in delta_messages)
    assert_guardrails(delta_text)
    delta = delta_prompt(spot, [], memory)
    assert_guardrails(delta)
    assert "Raisons des conseils précédents non fiables" in delta
    assert "raison antérieure possiblement fausse" in delta


def test_each_hand_check_sentence_is_in_complete_delta_and_freshhand_prompts(spot_factory):
    assert _HAND_CHECK == " ".join(GUARDRAILS)
    spot = spot_factory(
        hand="all-prompt-forms", street="turn", hero_cards=["AH", "5H"],
        board=["KC", "2H", "TH", "AC"], pot=57.4, call=24.6,
        hero_stack=61.7, villain_stack=7.1,
    )
    memory = HandMemory()
    memory.hand_id = spot["hand"]
    memory.entries = [{"street": "flop", "action": "call", "size_bb": None,
                       "reason": "conseil précédent"}]
    memory.last_board = ["KC", "2H", "TH"]

    complete = "\n".join(message["content"] for message in build_messages(spot, []))
    delta = "\n".join(message["content"] for message in build_messages(spot, [], memory))
    fresh_hand = "\n".join(
        message["content"] for message in build_messages(spot, [], _FreshHand())
    )

    for prompt in (complete, delta, fresh_hand):
        for phrase in GUARDRAILS:
            assert phrase in prompt


def test_hand_check_is_limited_to_spots_with_a_board(spot_factory):
    preflop = spot_factory(
        hand="preflop-prompt", street="preflop", hero_cards=["AH", "5H"],
        board=[], pot=1.5, call=1.0, hero_stack=100.0, villain_stack=100.0,
    )
    memory = HandMemory()
    memory.hand_id = preflop["hand"]

    assert _HAND_CHECK not in short_prompt(preflop, [])
    assert _HAND_CHECK not in delta_prompt(preflop, [], memory)

    postflop = {
        **preflop,
        "street": "flop",
        "board": ["KC", "2H", "TH"],
    }
    memory.hand_id = postflop["hand"]
    assert _HAND_CHECK in short_prompt(postflop, [])
    assert _HAND_CHECK in delta_prompt(postflop, [], memory)


@pytest.mark.parametrize("street,board", [
    ("preflop", []),
    ("flop", ["KC", "2H", "TH"]),
])
def test_conditional_exploit_base_is_in_short_delta_and_freshhand(
        spot_factory, street, board):
    spot = spot_factory(
        hand=f"exploit-{street}", street=street, hero_cards=["AH", "5H"],
        board=board, pot=2.0, call=1.0, hero_stack=100.0, villain_stack=100.0,
    )
    memory = HandMemory()
    memory.hand_id = spot["hand"]
    memory.entries = [{"street": "preflop", "action": "raise", "size_bb": 2.5,
                       "reason": "conseil antérieur"}]
    prompts = (
        short_prompt(spot, []),
        delta_prompt(spot, [], memory),
        prompt_for_turn(spot, [], _FreshHand()),
    )
    assert all(_EXPLOIT in prompt for prompt in prompts)
    for prompt in prompts:
        for phrase in EXPLOIT_KEYS:
            assert phrase in prompt
    assert "Un call doit avoir une raison" not in "\n".join(prompts)
    assert "Main devant la range qui check ou mise petit" not in "\n".join(prompts)


def test_unavailable_hand_facts_are_explained_in_postflop_prompt(spot_factory):
    spot = spot_factory(
        hand="invalid-cards", street="flop", hero_cards=["AS", "AS"],
        board=["KC", "2H", "TH"], pot=3.0, call=1.0,
        hero_stack=100.0, villain_stack=100.0,
    )
    prompt = short_prompt(spot, [])
    assert "Faits vérifiés (code, prioritaires sur toute raison passée): indisponibles " in prompt
    assert "carte dupliquée" in prompt


def test_route_switch_gets_full_prompt_with_guardrails_and_current_board(spot_factory):
    spot = spot_factory(
        hand="switch", street="turn", hero_cards=["AH", "5H"],
        board=["KC", "2H", "TH", "AC"], pot=57.4, call=24.6,
        hero_stack=61.7, villain_stack=7.1,
    )
    second = {"position": "CO", "name": "vilain-2", "stack_bb": 18.0,
              "committed_bb": 1.0, "folded": False}
    spot["opponents"] = [*spot["opponents"], second]
    spot["active_opponents"] = [*spot["active_opponents"], second]
    hu_spot = {**spot, "active_opponents": [spot["active_opponents"][0]]}
    captured = []

    class FakeAdvisor:
        def __init__(self, name):
            self.name = name

        def advise(self, current_spot, stats, memory=None):
            captured.append((self.name, prompt_for_turn(current_spot, stats, memory)))
            return {"decision": {"action": "call"}}

    routed = RoutedAdvisor(FakeAdvisor("luna"), FakeAdvisor("sol"))
    memory = HandMemory()
    memory.entries = [{"street": "flop", "action": "check", "size_bb": None,
                       "reason": "raison de la route précédente"}]
    routed.advise(hu_spot, [], memory=memory)
    routed.advise(spot, [], memory=memory)
    routed.advise(hu_spot, [], memory=memory)

    assert [name for name, _ in captured] == ["luna", "sol", "luna"]
    for _, prompt in captured[1:]:
        assert "NOUVELLE MAIN" in prompt
    for _, prompt in captured:
        assert "Board: K♣ 2♥ T♥ A♣" in prompt
        assert_guardrails(prompt)


def test_regression_cases_keep_raw_cards_pot_call_and_seat_stacks(
        raw_postflop_case, spot_factory):
    spot = spot_factory(**raw_postflop_case)
    prompt = short_prompt(spot, [])
    suits = {"S": "♠", "H": "♥", "D": "♦", "C": "♣"}

    assert "cartes " + " ".join(
        card[:-1] + suits[card[-1]] for card in raw_postflop_case["hero_cards"]
    ) in prompt
    assert "Board: " + " ".join(
        card[:-1] + suits[card[-1]] for card in raw_postflop_case["board"]
    ) in prompt
    hero_line = next(line for line in prompt.splitlines() if "HÉROS (toi)" in line)
    villain_line = next(line for line in prompt.splitlines() if "vilain encore dans le coup" in line)
    assert "BTN" in hero_line
    assert raw_postflop_case.get("villain_position", "BB") in villain_line
    assert f"tapis {raw_postflop_case['hero_stack']:.2f} BB" in hero_line
    assert f"tapis {raw_postflop_case['villain_stack']:.2f} BB" in villain_line
    assert f"Pot {raw_postflop_case['pot']:.2f} BB" in prompt
    assert f"à payer {raw_postflop_case['call']:.2f} BB" in prompt
    assert_guardrails(prompt)
