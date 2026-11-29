from solvia.stars_postflop_history import (
    extract_stars_postflop_responses,
    load_recent_stars_postflop_responses,
)


def _hand(*, response="call", pot="0.08", rake="0.00", extra=""):
    response_line = "Villain : suit. 0.02 €" if response == "call" else "Villain : passe."
    after_bet = (
        "*** TOURNANT *** [2h 7s Kc] [4d]\n"
        "Hero : parole\nVillain : parole\n"
        "*** RIVIÈRE *** [2h 7s Kc 4d] [9c]\n"
        "Hero : parole\nVillain : parole\n"
        "*** ABATTAGE ***\nVillain : montre [Kd Qc] (une paire de Rois)\n"
    ) if response == "call" else "Personne n'a suivi. (0.02 €) sont retournés à Hero.\n"
    return f"""Main PokerStars n°1 : Hold'em No Limit (0.01 €/0.02 €) - 05/11/2026 9:44:49 CET
Table 'Test' 6-max Siège #1 est au bouton.
Place 1: Hero (5 € en jetons)
Place 2: Villain (5 € en jetons)
Hero : met la petite blind. 0.01 €
Villain : met la grosse blind. 0.02 €
*** CARTES FERMÉES ***
Distribuées Hero [As Kd]
Hero : suit. 0.01 €
Villain : parole
*** FLOP *** [2h 7s Kc]
Hero : mise. 0.02 €
{response_line}
{after_bet}{extra}*** SYNTHÈSE ***
Pot total {pot} € | Commission {rake} €
Tableau [2h 7s Kc 4d 9c]
"""


def test_french_cash_history_extracts_verified_postflop_response_and_family():
    rows = extract_stars_postflop_responses(_hand())
    assert len(rows) == 1
    row = rows[0]
    assert row["big_blind_eur"] == "0.02"
    assert row["street"] == "flop"
    assert row["size_bucket"] == "33-67%"
    assert row["response"] == "call"
    assert isinstance(row["call_family"], int)
    assert row["sizing_verified"] is True
    assert row["date"] == "2026-11-05 09:44:49"
    assert "Hero" not in repr(row) and "Villain" not in repr(row)


def test_folded_bet_return_is_removed_before_pot_reconciliation():
    rows = extract_stars_postflop_responses(_hand(response="fold", pot="0.04"))
    assert len(rows) == 1
    assert rows[0]["response"] == "fold"
    assert rows[0]["call_family"] is None


def test_unreconciled_or_allin_histories_are_rejected():
    assert extract_stars_postflop_responses(_hand(pot="0.10")) == []
    assert extract_stars_postflop_responses(_hand(extra="Hero : mise. 5.00 € et est all-in.\n")) == []


def test_nested_pokerstars_history_folder_is_loaded_and_cached(tmp_path):
    folder = tmp_path / "player" / "session"
    folder.mkdir(parents=True)
    path = folder / "hands.txt"
    path.write_text(_hand(), encoding="utf-8-sig")
    first = load_recent_stars_postflop_responses(tmp_path)
    second = load_recent_stars_postflop_responses(tmp_path)
    assert first == second
    assert len(first) == 1
