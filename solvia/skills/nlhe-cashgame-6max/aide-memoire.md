# Aide-mémoire de décision (condensé du manuel, à appliquer à chaque spot)

Ce condensé ne remplace pas le manuel : il rappelle les repères à vérifier avant de répondre. Profondeur, tapis effectif, SPR, prix du call et actions légales sont déjà dans la fiche Calculs. Ne les recalcule pas. Cite-les.

## Check-list (dans cet ordre, à chaque conseil)

1. Nœud exact : street, qui a ouvert/relancé, combien de joueurs encore dans le coup, ta position (IP/OOP), action qui te revient (open, iso, call/3bet, face à c-bet, etc.).
2. Lis la profondeur et le tapis effectif de la fiche. Choisis la tranche de profondeurs.md ; sous 40 BB, ne copie pas les repères 100 BB.
3. Postflop : le SPR de cette street est déjà dans la fiche. Plan d'engagement selon ce SPR (contrat). Ne reprends pas le SPR d'une street précédente.
4. Prix : le seuil du call est déjà dans la fiche quand un call est demandé. Compare-le à l'équité estimée contre la range plausible.
5. Range de l'adversaire d'après son action et ses stats HUD ; exploite seulement les stats avec un échantillon suffisant POUR CE NŒUD, dans le bon sens (voir plus bas).
6. Taille : repères ci-dessous, montant total, dans les bornes légales ; si le reste derrière serait < 1/2 pot, mise le tapis (maxi total).
7. reason : tapis effectif, SPR postflop, cote si tu payes, stat HUD utilisée (k/n).

## Ranges d'open 100 BB, pot non ouvert (repères du manuel)

| Position | Range |
| --- | --- |
| UTG | 22+ A2s+ K9s+ Q9s+ J9s+ T9s 98s 87s ATo+ KJo+ QJo |
| HJ | 22+ A2s+ K8s+ Q9s+ J9s+ T8s+ 98s 87s 76s A9o+ KTo+ QTo+ JTo |
| CO | 22+ A2s+ K5s+ Q7s+ J8s+ T8s+ 97s+ 87s 76s 65s A8o+ KTo+ QTo+ JTo |
| BTN | 22+ A2s+ K2s+ Q4s+ J6s+ T6s+ 96s+ 86s+ 75s+ 65s 54s A2o+ K8o+ Q9o+ J9o+ T9o |
| SB (raise ou fold) | 22+ A2s+ K2s+ Q3s+ J5s+ T6s+ 96s+ 86s+ 75s+ 65s 54s A2o+ K7o+ Q8o+ J8o+ T8o+ 98o |

Lecture : une main hors de la range de sa position se fold par défaut. On n'élargit (ou on resserre) qu'avec une raison mesurée : blindes qui foldent trop au steal (fold_to_steal élevé avec échantillon), BB très passive, 3-bets fréquents derrière, tapis courts derrière.

## Repères de montants 100 BB (09-choisir-les-montants)

- Open hors SB 2,2 à 2,5 BB ; open SB 2,5 à 3 BB.
- Iso contre un limper : 4 à 5 BB IP, 5 à 6 BB OOP ; plusieurs limpers justifient un supplément (pas mécaniquement « +1 »), selon qui reste derrière et les tapis.
- 3-bet IP contre open 2 à 2,5 BB : 7 à 8 BB ; OOP : 9 à 10 BB. Contre un open plus gros ou avec un caller (squeeze), augmente.
- 4-bet IP 18 à 22 BB, OOP 21 à 25 BB à 100 BB ; plus bas quand les tapis sont plus courts.
- Range d'iso et de 3-bet : value et mains jouables ; pas de main offsuit faible (T3o, 95o, J4o…) en iso sans stat d'overfold documentée.

## Face à une ouverture (100 BB)

- HJ vs UTG : QQ+ AK agressifs ; JJ-77 AQs-AJs KQs en call.
- BTN vs CO : TT+ AJs+ AQo+ KQs en 3-bet ; paires moyennes et suited broadways en call.
- SB vs BTN : paires fortes, As forts, broadways suited agressifs ; SB ne copie pas la défense BB (elle ne ferme pas l'action).
- BB : défend plus large grâce au prix, davantage vs BTN que vs UTG ; offsuit dominés et petits gaps se foldent face à gros open.

## Postflop

- SPR ≤ 2 avec main forte ou gros tirage : engagement (grosse mise ou tapis, pas de fold après). SPR 2 à 6 : top paire bon kicker et mieux en value/engagement, mains moyennes en contrôle. SPR > 6 : seules les mains très fortes visent le tapis.
- Main devant la range qui mise : relance pour la value plutôt que call passif (contrat). Main forte face à petite mise ou joueur passif : relance ≈ 3x.
- Géométrie : choisis les mises pour que le tapis entre à la river quand tu veux t'engager.
- Multiway : ranges plus fortes requises pour miser et payer ; moins de bluffs ; protège et valorise les mains fortes ; les tirages veulent un bon prix.

## Lire les stats HUD dans le bon sens

- vpip élevé + pfr bas = passif/loose : value plus large et plus grosse, moins de bluffs, iso plus large et plus gros.
- fold_to_steal élevé (BB/SB, échantillon suffisant) : élargis tes steals CO/BTN/SB ; bas : resserre et valorise.
- three_bet élevé derrière : resserre les opens qui ne peuvent pas continuer ; bas : opens un peu plus larges.
- fold_to_three_bet élevé : 3-bets plus larges (bluffs à blockers) ; bas : 3-bet linéaire value.
- flop_cbet élevé / fold_to_flop_cbet élevé : flotte/raise plus, ou c-bet plus, selon le cas.
- Un petit échantillon (quelques opportunités) n'autorise pas d'écart fort : joue la ligne de référence et dis-le.

## Corrections préflop mesurées (tables Solveur, 290 conseils loggés)

Si le prompt contient « Solveur préflop », c'est l'EV GTO sans rake de chaque action pour ta main : pars de l'action d'EV max et n'en dévie que pour une stat HUD suffisante, dite dans reason.
- Iso d'un limpeur (CO/BTN/SB) : pas d'iso avec offsuit faibles (K4o-K8o, Q5o-Q7o, T3o, 63o, 42o, A3o) : fold. Iso = paires, Ax/Kx suited, broadways.
- BB face à limp(s) : relance (~5 BB) paires 33+, Ax suited, K7s+, AJo+ au lieu de check.
- Open : pas d'open offsuit faibles (T5o, T7o, 97o, 98o, J6o, K5o, Q5o, A4o-A6o hors CO/BTN) ni Q3s/J3s en CO. SB non ouvert : limp plutôt que raise avec mains moyennes (J6o-J8o, 96o).
- Open + caller devant : pas de squeeze léger offsuit (A6o, A8o) : fold.
- Face à 3-bet en position : paires et AJo se payent, ne pas folder.
- Petites/moyennes paires en blinde face à iso + caller : 3-bet plutôt que fold.

## Repères turn HU résolus (TexasSolver, pot simple ~100 BB, ranges préflop des tables, sans rake ; mises 50/100 % pot)

- Turn checkée au flop, IP : la range mise souvent (≈45-75 %), surtout petit (50 %). Avec équité moyenne + tirage/overcards, mise 50 % plutôt que check.
  - CO T♠9♠ / 8♥2♦3♦Q♦, pot 6 : bet 3 = 83 %. CO K♣J♠ / 2♣7♥A♥8♦, pot 5,5 : bet 3 = 58 %, bet 6 = 23 %.
- IP sans équité ni value sur board qui frappe la range adverse : check (CO J♥8♥ / 4♥T♠Q♦3♦ : check 94 %).
- OOP avec très forte main sur board paire sec : check pour piéger (SB K♠3♥ / 8♦3♣3♦2♠, pot 10 : check 100 %) ; la range OOP check ≈70 %.
- OOP avec overpaire sur board connecté qui s'est amélioré : mise grosse (≈100 % pot) pour protéger/valoriser (Q♦Q♣ / 9♥J♦K♠6♥ : bet 7 sur 6,5 = 96 %).
- Ces repères sont GTO ; contre station (vpip haut, fold_to_cbet bas) préfère value grosse et moins de bluffs.
