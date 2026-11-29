"""EV postflop conditionnelle avec incertitude explicite.

Le module ne fabrique pas de fréquences adverses ni de range de call. Les
comptages doivent provenir d'observations compatibles avec le spot. À la
river, l'équité est exacte conditionnellement aux familles estimées ; les
quantiles reflètent l'incertitude de fréquence. Avant la river, une erreur
Monte-Carlo approximative s'ajoute. Aucun intervalle ne couvre le biais des
historiques observés ni une stratégie future non modélisée.
"""
from __future__ import annotations

import math
import random
from collections import Counter, defaultdict
from decimal import Decimal, InvalidOperation
from pathlib import Path
from threading import RLock

from .pmu_hand_history import parse_money

_HISTORY_CACHE_LOCK = RLock()
_HISTORY_CACHE_KEY = None
_HISTORY_CACHE_EVENTS = ()


def _valid_count(value):
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError("les comptages doivent être des entiers positifs ou nuls")
    return value


def river_bet_ev(pot, bet, equity_if_called, fold, call, raise_, *,
                 prior=1.0, raise_ev=None, equity_if_checked=None):
    """Retourne l'EV d'un bet et son IC posteriori (en unités de pot).

    `raise_ev` est l'EV nette du bet initial si vilain relance, généralement
    `-bet` si le héros passe. Le prior symétrique évite de traiter zéro
    observation comme une fréquence certaine.
    """
    if pot <= 0 or bet <= 0:
        raise ValueError("pot et mise doivent être strictement positifs")
    if not 0 <= equity_if_called <= 1:
        raise ValueError("equity_if_called doit être entre 0 et 1")
    if equity_if_checked is not None and not 0 <= equity_if_checked <= 1:
        raise ValueError("equity_if_checked doit être entre 0 et 1")
    if prior <= 0:
        raise ValueError("prior doit être strictement positif")
    fold, call, raise_ = map(_valid_count, (fold, call, raise_))
    n = fold + call + raise_
    total = n + 3 * prior
    p_fold = (fold + prior) / total
    p_call = (call + prior) / total
    p_raise = (raise_ + prior) / total
    called_ev = equity_if_called * (pot + 2 * bet) - bet
    raised_ev = -bet if raise_ev is None else float(raise_ev)
    bet_ev = p_fold * pot + p_call * called_ev + p_raise * raised_ev
    check_ev = None if equity_if_checked is None else equity_if_checked * pot
    return {
        "pot": float(pot), "bet": float(bet), "bet_to_pot": float(bet / pot),
        "observations": n,
        "response_counts": {"fold": fold, "call": call, "raise": raise_},
        "response_posterior_mean": {
            "fold": p_fold, "call": p_call, "raise": p_raise,
        },
        "equity_if_called": float(equity_if_called),
        "ev_if_called": called_ev, "ev_if_raised": raised_ev,
        "ev_bet": bet_ev,
        "ev_check": check_ev,
        "ev_gain_vs_check": None if check_ev is None else bet_ev - check_ev,
        "uncertainty": "fréquences adverses seulement; range et equity_if_called conditionnelles",
    }


def compare_river_sizings(pot, sizings, equity_if_called, *, prior=1.0,
                          samples=20000, seed=0, equity_by_family=None,
                          family_counts=None, family_prior=0.5,
                          equity_trials=None):
    """Compare des sizings avec postérieurs sur réponses, familles et MC optionnel."""
    if samples < 100:
        raise ValueError("au moins 100 tirages sont requis")
    if equity_by_family is not None:
        if (not isinstance(equity_by_family, (list, tuple)) or len(equity_by_family) != 5
                or not isinstance(family_counts, (list, tuple)) or len(family_counts) != 5):
            raise ValueError("équités et comptages doivent couvrir les cinq familles")
        if family_prior <= 0:
            raise ValueError("family_prior doit être strictement positif")
        family_counts = list(map(_valid_count, family_counts))
        active_families = [i for i, value in enumerate(equity_by_family) if value is not None]
        if not active_families:
            raise ValueError("aucune équité familiale disponible")
        alpha_family = [family_counts[i] + family_prior for i in active_families]
        denom_family = sum(alpha_family)
        posterior_family = [0.0] * 5
        for i, alpha in zip(active_families, alpha_family):
            posterior_family[i] = alpha / denom_family
        equity_if_called = sum(
            posterior_family[i] * float(equity_by_family[i]) for i in active_families
        )
    else:
        active_families = []
        alpha_family = []
    rng = random.Random(seed)
    results = []
    for item in sizings:
        if not isinstance(item, dict):
            raise ValueError("chaque sizing doit être un dictionnaire")
        item_family_counts = item.get("call_family_counts", family_counts)
        active_for_item = active_families
        alpha_for_item = alpha_family
        item_equity = equity_if_called
        if equity_by_family is not None:
            if not isinstance(item_family_counts, (list, tuple)) or len(item_family_counts) != 5:
                raise ValueError("comptages de famille absents pour un sizing")
            item_family_counts = list(map(_valid_count, item_family_counts))
            active_for_item = [i for i, value in enumerate(equity_by_family) if value is not None]
            alpha_for_item = [item_family_counts[i] + family_prior for i in active_for_item]
            item_total = sum(alpha_for_item)
            item_equity = sum(
                (alpha / item_total) * float(equity_by_family[i])
                for i, alpha in zip(active_for_item, alpha_for_item)
            )
        base = river_bet_ev(
            pot, item["bet"], item_equity,
            item.get("fold", 0), item.get("call", 0), item.get("raise", 0),
            prior=prior, raise_ev=item.get("raise_ev"),
        )
        counts = base["response_counts"]
        alpha = [counts[k] + prior for k in ("fold", "call", "raise")]
        raised_ev = base["ev_if_raised"]
        draws = []
        for _ in range(samples):
            parts = [rng.gammavariate(a, 1.0) for a in alpha]
            denom = sum(parts)
            if active_for_item:
                family_draws = [rng.gammavariate(a, 1.0) for a in alpha_for_item]
                family_total = sum(family_draws)
                equity_draw = 0.0
                for i, weight in zip(active_for_item, family_draws):
                    family_equity = float(equity_by_family[i])
                    if equity_trials:
                        # Approximate finite-runout Monte Carlo error conditional
                        # on the sampled family weights; this is not range error.
                        sigma = math.sqrt(max(0.0, family_equity * (1 - family_equity)
                                              / equity_trials))
                        family_equity = min(1.0, max(0.0, rng.gauss(family_equity, sigma)))
                    equity_draw += (weight / family_total) * family_equity
            else:
                equity_draw = equity_if_called
            called_ev = equity_draw * (pot + 2 * base["bet"]) - base["bet"]
            draws.append((parts[0] * pot + parts[1] * called_ev + parts[2] * raised_ev) / denom)
        draws.sort()
        base["ev_interval_95"] = [draws[int(0.025 * (samples - 1))], draws[int(0.975 * (samples - 1))]]
        base["ev_median"] = draws[samples // 2]
        base["label"] = str(item.get("label", f"{item['bet'] / pot:.0%} pot"))
        if active_for_item:
            base["call_range_observations"] = sum(item_family_counts)
            base["call_range_scope"] = item.get("call_range_scope", "non précisé")
            base["uncertainty"] = (
                "fréquences fold/call/raise et familles au call"
                + ("; erreur Monte-Carlo d'équité approximée" if equity_trials else "")
                + "; contexte et biais de sélection non quantifiés"
            )
        results.append(base)
    results.sort(key=lambda row: row["ev_bet"], reverse=True)
    if results:
        best_low = results[0]["ev_interval_95"][0]
        rivals_high = [row["ev_interval_95"][1] for row in results[1:]]
        results[0]["decision_confidence"] = (
            "intervals_separated" if all(best_low > high for high in rivals_high)
            else "overlap_no_clear_winner"
        )
    return results


def average_future_terminal_ev(board, deck, terminal_ev):
    """Moyenne exhaustive de la valeur terminale jusqu'à la river.

    `terminal_ev` reçoit un board de cinq cartes. Sur turn: toutes les rivers;
    sur flop: toutes les paires sans remise. `deck` doit déjà exclure les
    cartes privées et autres cartes mortes connues. Cela ne modélise
    pas les mises intermédiaires : l'appelant doit fournir une valeur terminale
    cohérente et les résultats restent conditionnels à sa stratégie future.
    """
    from itertools import combinations

    if len(board) not in (3, 4):
        raise ValueError("board attendu au flop (3 cartes) ou turn (4 cartes)")
    known = tuple(board)
    cards = tuple(card for card in deck if card not in set(known))
    needed = 5 - len(known)
    if len(set(known)) != len(known) or len(cards) < needed:
        raise ValueError("cartes du board invalides ou paquet incomplet")
    values = [float(terminal_ev(known + runout)) for runout in combinations(cards, needed)]
    if not values:
        raise ValueError("aucun runout disponible")
    return {"mean": sum(values) / len(values), "runouts": len(values),
            "uncertainty": "aucune incertitude future de mise incluse"}


def extract_postflop_responses(games):
    """Extrait les réponses aux mises avec garde de cohérence des sommes.

    Les `sum` bruts ne sont employés qu'après concordance de la somme des
    actions avec `player.bet` pour chaque joueur (tolérance 0,01 EUR). Les
    mains avec tapis/all-in ou plus de deux joueurs actifs sont exclues.
    Aucun nom, combo ou identifiant de main n'est exposé.
    """
    from .combo_equity import _cards, classify_combo
    from .range_estimate import board_texture

    observations = []
    seen_gamecodes = set()
    for game in games:
        if not game.get("complete"):
            continue
        gamecode = game.get("gamecode")
        if gamecode and gamecode in seen_gamecodes:
            continue
        if gamecode:
            seen_gamecodes.add(gamecode)
        actions = game.get("actions", ())
        if any(action.get("action") == "all_in" for action in actions):
            continue
        players = game.get("player_data") or {}
        if not players:
            continue
        raw_sums = defaultdict(float)
        parsed_amounts = []
        for action in actions:
            amount = parse_money(action.get("sum", ""))
            if amount is None or amount < 0:
                parsed_amounts.append(None)
                continue
            value = float(amount)
            parsed_amounts.append(value)
            raw_sums[action.get("player")] += value
        if any(value is None for value in parsed_amounts):
            continue
        reconciled = True
        for name in game.get("players", ()):
            final_bet = parse_money(players.get(name, {}).get("bet", ""))
            if final_bet is None or abs(raw_sums[name] - float(final_bet)) > 0.01001:
                reconciled = False
                break
        if not reconciled:
            continue

        pot = 0.0
        action_pots = []
        for amount in parsed_amounts:
            action_pots.append(pot)
            pot += amount

        for index, action in enumerate(actions):
            street = action.get("street")
            board = (game.get("boards_by_street") or {}).get(street, [])
            if street not in {"flop", "turn", "river"} or action.get("action") != "bet":
                continue
            if len(board) != {"flop": 3, "turn": 4, "river": 5}[street]:
                continue
            actor = action.get("player")
            pot_before = action_pots[index]
            wager = parsed_amounts[index]
            if not actor or pot_before <= 0 or wager <= 0:
                continue
            folded_before = {row.get("player") for row in actions[:index]
                             if row.get("action") == "fold"}
            if len(set(game.get("players", ())) - folded_before) != 2:
                continue
            ratio = wager / pot_before
            if ratio < 0.33:
                bucket = "<33%"
            elif ratio < 0.67:
                bucket = "33-67%"
            elif ratio <= 1.0:
                bucket = "67-100%"
            else:
                bucket = ">100%"

            response = None
            for row in actions[index + 1:]:
                if row.get("street") != street or row.get("player") == actor:
                    break
                if row.get("action") in {"fold", "call", "raise"}:
                    response = row
                    break
            if response is None:
                continue
            responder = response.get("player")
            label = response["action"]
            family = None
            if label == "call":
                pocket = (game.get("pockets") or {}).get(responder, [])
                if len(pocket) == 2:
                    parsed_pocket = _cards(pocket)
                    parsed_board = _cards(board)
                    if len(parsed_pocket) == 2 and len(parsed_board) == len(board):
                        family = classify_combo(parsed_pocket, parsed_board)
            observations.append({
                "date": game.get("startdate", ""),
                "_hand_key": gamecode or f"event-{len(observations)}",
                "big_blind_eur": str(game.get("big_blind_eur") or "unknown"),
                "street": street,
                "texture": board_texture(board),
                "size_bucket": bucket,
                "response": label,
                "call_family": family,
                "sizing_verified": True,
                "sizing_validation": "action sums reconciled to final player.bet within 0.01 EUR",
            })
    return observations


def extract_river_responses(games):
    """Rétrocompatibilité : réponses river extraites avec la validation stricte."""
    return [row for row in extract_postflop_responses(games) if row["street"] == "river"]


def load_recent_postflop_responses(history_dir=None, *, max_files=100):
    """Charge/calcule une fois les historiques PMU récents, avec cache mtime."""
    from .auto_observations import resolve_history_dir
    from .pmu_hand_history import parse_session_xml

    directory = Path(history_dir) if history_dir else resolve_history_dir()
    files = sorted(directory.glob("*.xml"), key=lambda path: path.stat().st_mtime_ns)[-max_files:]
    key = tuple((str(path.resolve()), path.stat().st_size, path.stat().st_mtime_ns) for path in files)
    global _HISTORY_CACHE_KEY, _HISTORY_CACHE_EVENTS
    with _HISTORY_CACHE_LOCK:
        if key == _HISTORY_CACHE_KEY:
            return tuple(_HISTORY_CACHE_EVENTS)
        games = []
        for path in files:
            try:
                games.extend(parse_session_xml(path.read_bytes()))
            except (OSError, ValueError):
                continue
        _HISTORY_CACHE_EVENTS = tuple(extract_postflop_responses(games))
        _HISTORY_CACHE_KEY = key
        return tuple(_HISTORY_CACHE_EVENTS)


def benchmark_response_frequencies(observations, *, prior=1.0):
    """Évalue les fréquences par limite et taille sur une coupure chrono 80/20.

    Les scores mesurent uniquement la prédiction de la première réponse
    observée. Ils ne valident ni range adverse, ni EV contrefactuelle.
    """
    rows = sorted((row for row in observations if row.get("sizing_verified") is True and row.get("date") and
                   row.get("response") in {"fold", "call", "raise"}),
                  key=lambda row: row["date"])
    hands = defaultdict(list)
    for index, row in enumerate(rows):
        hands[row.get("_hand_key", f"row-{index}")].append(row)
    ordered_hands = sorted(hands.values(), key=lambda group: group[0]["date"])
    if len(ordered_hands) < 10:
        return {"status": "insufficient_data", "observations": len(rows),
                "hands": len(ordered_hands)}
    cut = max(1, int(len(ordered_hands) * 0.8))
    train = [row for group in ordered_hands[:cut] for row in group]
    test = [row for group in ordered_hands[cut:] for row in group]
    labels = ("fold", "call", "raise")
    global_counts = Counter(row["response"] for row in train)
    by_bucket = defaultdict(Counter)
    for row in train:
        key = (_limit_key(row.get("big_blind_eur")), row.get("street", "river"), row["size_bucket"])
        by_bucket[key][row["response"]] += 1

    def probabilities(counts):
        denom = sum(counts.values()) + prior * len(labels)
        return {label: (counts[label] + prior) / denom for label in labels}

    brier, logloss, base_brier, base_logloss = [], [], [], []
    base_probs = probabilities(global_counts)
    for row in test:
        key = (_limit_key(row.get("big_blind_eur")), row.get("street", "river"), row["size_bucket"])
        probs = probabilities(by_bucket[key])
        brier.append(sum((probs[label] - (label == row["response"])) ** 2 for label in labels))
        logloss.append(-math.log(max(probs[row["response"]], 1e-15)))
        base_brier.append(sum((base_probs[label] - (label == row["response"])) ** 2 for label in labels))
        base_logloss.append(-math.log(max(base_probs[row["response"]], 1e-15)))
    return {
        "status": "evaluated", "train_observations": len(train),
        "test_observations": len(test), "train_date_end": train[-1]["date"],
        "train_hands": cut, "test_hands": len(ordered_hands) - cut,
        "test_date_start": test[0]["date"],
        "train_by_limit_and_size": {
            f"bb={blind}|street={street}|size={size}": dict(by_bucket[(blind, street, size)])
            for blind, street, size in sorted(by_bucket)
        },
        "multiclass_brier_mean": sum(brier) / len(brier),
        "multiclass_log_loss_mean": sum(logloss) / len(logloss),
        "global_baseline_brier_mean": sum(base_brier) / len(base_brier),
        "global_baseline_log_loss_mean": sum(base_logloss) / len(base_logloss),
        "limitation": "prédiction des réponses observées seulement; aucun label d'EV contrefactuelle",
    }


def benchmark_call_range_families(observations, *, prior=0.5, min_context=20):
    """Holdout chronologique des familles révélées après call et showdown."""
    rows = [row for row in observations
            if row.get("sizing_verified") is True
            and row.get("response") == "call"
            and isinstance(row.get("call_family"), int)
            and 0 <= row["call_family"] < 5
            and row.get("date")]
    hands = defaultdict(list)
    for index, row in enumerate(rows):
        hands[row.get("_hand_key", f"row-{index}")].append(row)
    ordered = sorted(hands.values(), key=lambda group: group[0]["date"])
    if len(ordered) < 10:
        return {"status": "insufficient_data", "showdown_calls": len(rows),
                "hands": len(ordered)}
    split = max(1, int(len(ordered) * 0.8))
    train = [row for group in ordered[:split] for row in group]
    test = [row for group in ordered[split:] for row in group]
    global_counts = Counter(row["call_family"] for row in train)
    by_context = defaultdict(Counter)
    by_limit_street = defaultdict(Counter)
    for row in train:
        context = (_limit_key(row.get("big_blind_eur")), row.get("street"),
                   row.get("size_bucket"))
        by_context[context][row["call_family"]] += 1
        by_limit_street[context[:2]][row["call_family"]] += 1

    def probs(counts):
        denom = sum(counts.values()) + 5 * prior
        return [(counts[i] + prior) / denom for i in range(5)]

    strat_brier, strat_log = [], []
    base_brier, base_log = [], []
    source_counts = Counter()
    base = probs(global_counts)
    for row in test:
        context = (_limit_key(row.get("big_blind_eur")), row.get("street"),
                   row.get("size_bucket"))
        if sum(by_context[context].values()) >= min_context:
            prediction = probs(by_context[context])
            source_counts["limit_street_size"] += 1
        elif sum(by_limit_street[context[:2]].values()) >= min_context:
            prediction = probs(by_limit_street[context[:2]])
            source_counts["limit_street"] += 1
        else:
            prediction = base
            source_counts["global_fallback"] += 1
        label = row["call_family"]
        strat_brier.append(sum((prediction[i] - (i == label)) ** 2 for i in range(5)))
        strat_log.append(-math.log(max(prediction[label], 1e-15)))
        base_brier.append(sum((base[i] - (i == label)) ** 2 for i in range(5)))
        base_log.append(-math.log(max(base[label], 1e-15)))
    return {
        "status": "evaluated", "train_showdown_calls": len(train),
        "test_showdown_calls": len(test), "train_hands": split,
        "test_hands": len(ordered) - split,
        "train_date_end": train[-1]["date"], "test_date_start": test[0]["date"],
        "prediction_context_counts": dict(source_counts),
        "multiclass_brier_mean": sum(strat_brier) / len(strat_brier),
        "multiclass_log_loss_mean": sum(strat_log) / len(strat_log),
        "global_baseline_brier_mean": sum(base_brier) / len(base_brier),
        "global_baseline_log_loss_mean": sum(base_log) / len(base_log),
        "limitation": "callers shown at showdown only; flop/turn labels are selected by reaching showdown",
    }


def _limit_key(value):
    try:
        number = Decimal(str(value))
        return format(number.normalize(), "f") if number > 0 else "unknown"
    except (InvalidOperation, TypeError, ValueError):
        return "unknown"


def postflop_response_model(observations, *, big_blind_eur, street, size_bucket,
                            texture=None, min_responses=25, min_call_hands=20):
    """Retourne le modèle pool vérifié d'une limite/street/taille.

    Les familles exactes de call sont texture-spécifiques si le support suffit;
    sinon elles sont poolées sur les textures et signalées comme telles.
    """
    limit = _limit_key(big_blind_eur)
    rows = [row for row in observations
            if row.get("sizing_verified") is True
            and _limit_key(row.get("big_blind_eur")) == limit
            and row.get("street") == street
            and row.get("size_bucket") == size_bucket]
    counts = Counter(row["response"] for row in rows)
    if sum(counts.values()) < min_responses:
        return {"status": "insufficient_responses", "response_counts": dict(counts),
                "observations": sum(counts.values()), "limit": limit,
                "street": street, "size_bucket": size_bucket}
    called = [row for row in rows if row["response"] == "call"
              and isinstance(row.get("call_family"), int)
              and 0 <= row["call_family"] < 5]
    selected = [row for row in called if row.get("texture") == texture] if texture else []
    scope = "texture-specific"
    if len(selected) < min_call_hands:
        selected = called
        scope = "texture-pooled"
    family_counts = [0] * 5
    for row in selected:
        family_counts[row["call_family"]] += 1
    if sum(family_counts) < min_call_hands:
        return {"status": "insufficient_call_showdowns", "response_counts": dict(counts),
                "observations": sum(counts.values()), "call_hands": sum(family_counts),
                "limit": limit, "street": street, "size_bucket": size_bucket}
    return {"status": "ready", "response_counts": dict(counts),
            "observations": sum(counts.values()), "call_family_counts": family_counts,
            "call_hands": sum(family_counts), "call_range_scope": scope,
            "limit": limit, "street": street, "size_bucket": size_bucket}


def estimate_spot_bet_sizings(spot, *, observations=None, min_responses=25,
                              min_call_hands=20, samples=5000, equity_trials=1000):
    """Evaluate legal sizings for PMU cash heads-up, or abstain.

    At flop/turn a call branch assumes check-down to river. Future betting and
    check EV are not modeled.
    """
    if not isinstance(spot, dict):
        return {"status": "unavailable", "reason": "spot absent"}
    if isinstance(equity_trials, bool) or not isinstance(equity_trials, int) or equity_trials < 1:
        return {"status": "unavailable", "reason": "nombre de tirages d'équité invalide"}
    room = spot.get("room")
    if room not in {"pmu", "pokerstars"} or spot.get("game_format") != "cash":
        return {"status": "unavailable", "reason": "source limitée au cash PMU ou PokerStars"}
    street = spot.get("street")
    if street not in {"flop", "turn", "river"}:
        return {"status": "unavailable", "reason": "street postflop absente"}
    if spot.get("history_incomplete"):
        return {"status": "unavailable", "reason": "historique de la main incomplet"}
    if len(spot.get("active_opponents") or []) != 1:
        return {"status": "unavailable", "reason": "moteur limité au heads-up"}
    limits = spot.get("limits") if isinstance(spot.get("limits"), dict) else {}
    if (not limits.get("can_bet") or not limits.get("can_check")
            or _positive_number(spot.get("to_call_bb")) > 1e-9):
        return {"status": "unavailable", "reason": "spot sans choix check/bet légal"}
    limit = (spot.get("table_limit") or {}).get("big_blind_eur")
    if _limit_key(limit) == "unknown":
        return {"status": "unavailable", "reason": "limite PMU inconnue"}
    pot = _positive_number(spot.get("pot_bb"))
    hero = spot.get("hero") if isinstance(spot.get("hero"), dict) else {}
    board = spot.get("board")
    if pot <= 0 or len(hero.get("cards") or []) != 2 or not isinstance(board, list):
        return {"status": "unavailable", "reason": "pot, cartes ou board indisponibles"}
    if observations is None:
        if room == "pmu":
            observations = load_recent_postflop_responses()
        else:
            from .stars_postflop_history import load_recent_stars_postflop_responses
            observations = load_recent_stars_postflop_responses()
    from .range_estimate import board_texture
    texture = board_texture(board)
    try:
        committed = float(hero.get("committed_bb", 0.0))
        max_total = float(limits["max_total_bb"])
        min_total = float(limits["min_bet_to_bb"])
    except (KeyError, TypeError, ValueError):
        return {"status": "unavailable", "reason": "bornes de mise illisibles"}
    max_increment = max_total - committed
    min_increment = max(0.0, min_total - committed)
    if max_increment <= 0 or max_increment < min_increment:
        return {"status": "unavailable", "reason": "tapis insuffisant pour miser"}

    # Prune unsupported contexts before running the more expensive equity MC.
    candidates = []
    for ratio in (0.25, 0.50, 0.85, 1.25):
        bet = min(max(pot * ratio, min_increment), max_increment)
        if bet <= 0:
            continue
        bucket = _size_bucket(bet / pot)
        if any(row["size_bucket"] == bucket for row in candidates):
            continue
        model = postflop_response_model(
            observations, big_blind_eur=limit, street=street,
            size_bucket=bucket, texture=texture,
            min_responses=min_responses, min_call_hands=min_call_hands,
        )
        if model["status"] != "ready":
            continue
        family_counts = model["call_family_counts"]
        candidates.append({
            "label": f"{bucket} pot", "bet": bet, "size_bucket": bucket,
            "fold": model["response_counts"].get("fold", 0),
            "call": model["response_counts"].get("call", 0),
            "raise": model["response_counts"].get("raise", 0),
            "call_range_scope": model["call_range_scope"],
            "call_range_observations": model["call_hands"],
            "call_family_counts": family_counts,
            "response_observations": model["observations"],
        })
    if not candidates:
        return {"status": "unavailable",
                "reason": "pas assez d'observations réconciliées pour ce spot"}

    from .combo_equity import hero_equity_by_family
    family_equities = hero_equity_by_family(hero["cards"], board, trials=equity_trials)
    if family_equities is None:
        return {"status": "unavailable", "reason": "équité par famille indisponible"}
    equity_by_family = family_equities["equity_by_family"]
    for candidate in candidates[:]:
        family_counts = candidate["call_family_counts"]
        available = [i for i, value in enumerate(equity_by_family) if value is not None]
        denom = sum(family_counts[i] + 0.5 for i in available)
        if denom <= 0:
            candidates.remove(candidate)
            continue
    if not candidates:
        return {"status": "unavailable", "reason": "équité indisponible pour les familles observées"}
    counts = candidates[0]["call_family_counts"]
    available = [i for i, value in enumerate(equity_by_family) if value is not None]
    weights = [counts[i] + 0.5 for i in available]
    total_weight = sum(weights)
    mean_equity = sum((weight / total_weight) * equity_by_family[i]
                      for i, weight in zip(available, weights))
    results = compare_river_sizings(
        pot, candidates, mean_equity, samples=samples,
        equity_by_family=equity_by_family, family_counts=counts,
        equity_trials=family_equities.get("equity_trials"),
    )
    return {
        "status": "estimated", "street": street, "texture": texture,
        "limit_eur": _limit_key(limit), "equity_if_called": mean_equity,
        "results": results,
        "assumptions": [
            f"pool {room} de la même grosse blinde; fréquences ventilées par street et sizing",
            "range de call issue des cartes révélées au showdown; texture spécifique si l'échantillon suffit",
            "fold supposé face à une relance adverse",
            "EV de check non mesurée",
            "continuation après call au flop/turn supposée check-down jusqu'à la river",
            (f"équité pré-river estimée par Monte-Carlo ({equity_trials} tirages par famille); erreur MC approchée dans l'intervalle"
             if street != "river" else "équité river exacte par énumération des combos vivants"),
        ],
    }


def _positive_number(value):
    try:
        return max(0.0, float(value))
    except (TypeError, ValueError):
        return 0.0


def _size_bucket(ratio):
    if ratio < 0.33:
        return "<33%"
    if ratio < 0.67:
        return "33-67%"
    if ratio <= 1.0:
        return "67-100%"
    return ">100%"
