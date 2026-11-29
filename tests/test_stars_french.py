import sqlite3

from solvia.stars_hand_history import import_directory, import_text, parse_hands

_FRENCH = """Main PokerStars n°1 : Hold'em No Limit (0.02 €/0.05 €) - 05/11/2026 9:44:49 CET
Table 'Asterope' 6-max Siège #1 est au bouton.
Place 1: Hero (5 € en jetons)
Place 2: Vilain (5 € en jetons)
Hero : met la petite blind. 0.02 €
Vilain : met la grosse blind. 0.05 €
*** CARTES FERMÉES ***
Distribuées Hero [Ah Kd]
Hero : relance. 0.15 € à 0.17 €
Vilain : suit. 0.12 €
*** FLOP *** [As Kd 2c]
"""

_FRENCH_NBSP = _FRENCH.replace(" : ", "\u00a0: ")

_TOURNAMENT = """Main PokerStars n°2 : Tournoi #4047295957, 0.46 €+0.04 € EUR Hold'em No Limit - Niveau I (10/20) - 14/11/2026 13:42:16 CET
Table '4047295957 1' 3-max Siège #1 est au bouton.
Place 1: Un (500 en jetons)
Place 2: Deux (500 en jetons)
Un : met la petite blind. 10
Deux : met la grosse blind. 20
*** CARTES FERMÉES ***
Un : passe.
Deux : parole
*** FLOP *** [2h Kc 3h]
"""


def test_french_cash_hand_counts_raise_and_call():
    hands = parse_hands(_FRENCH_NBSP)
    assert len(hands) == 1
    hand = hands[0]
    assert hand["kind"] == "cash"
    assert hand["pool_key"] == "cash:0.02/0.05:6max"
    assert hand["players"]["Hero"]["vpip"] == (1, 1)
    assert hand["players"]["Hero"]["pfr"] == (1, 1)
    assert hand["players"]["Vilain"]["vpip"] == (1, 1)
    assert hand["players"]["Vilain"]["pfr"] == (0, 1)


def test_french_tournament_is_not_cash():
    hands = parse_hands(_TOURNAMENT)
    assert len(hands) == 1
    assert hands[0]["kind"] == "mtt"
    assert hands[0]["pool_key"] == "tournoi:unknown"
    assert hands[0]["players"]["Un"]["vpip"] == (0, 1)
    assert hands[0]["players"]["Deux"]["vpip"] == (0, 1)


def test_second_directory_import_does_not_double_hands(tmp_path):
    folder = tmp_path / "hist"
    folder.mkdir()
    (folder / "main.txt").write_text(_FRENCH, encoding="utf-8")
    database = tmp_path / "cash.sqlite3"
    connection = sqlite3.connect(database)
    connection.execute(
        "CREATE TABLE players (name TEXT NOT NULL, pool_key TEXT NOT NULL, "
        "sample_hands INTEGER NOT NULL, statistics TEXT NOT NULL, data TEXT NOT NULL, "
        "PRIMARY KEY (name, pool_key))"
    )
    connection.commit()
    connection.close()
    destinations = {"cash": database, "mtt": tmp_path / "mtt.sqlite3", "jackpot": tmp_path / "jackpot.sqlite3"}
    assert import_directory(folder, destinations) == 1
    assert import_directory(folder, destinations) == 0
    connection = sqlite3.connect(database)
    hands = connection.execute(
        "SELECT sample_hands FROM players WHERE name = 'Hero'"
    ).fetchone()[0]
    connection.close()
    assert hands == 1


def test_import_text_still_fills_a_simple_database(tmp_path):
    database = tmp_path / "simple.sqlite3"
    assert import_text(_FRENCH, {"cash": database}) == 1
    connection = sqlite3.connect(database)
    row = connection.execute("SELECT sample_hands FROM players WHERE name = 'Hero'").fetchone()
    connection.close()
    assert row[0] == 1
