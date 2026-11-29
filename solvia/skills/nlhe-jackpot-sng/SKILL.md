---
name: nlhe-jackpot-sng
description: Conseil live pour le Jackpot Sit and Go (Twister, Spin, Expresso), PMU et PokerStars. Manuel professionnel complet, exploitation prioritaire quand les stats HUD brutes le permettent.
---

# nlhe-jackpot-sng

Skill Solvia du format **Jackpot Sit and Go : Twister, Spin et Expresso** (clé `jackpot`). Le texte intégral du manuel source est découpé par chapitre dans `references/`, sans résumé ni coupe. Source d'origine : `docs/skills_source/`.

Le contrat (`references/contrat.md`) prime sur tout le reste : JSON court, exploitation d'abord, chiffres déjà dans la fiche Calculs, stratégie dans ce skill. Aucun outil ni lecture de fichier. PMU et PokerStars utilisent ce même skill.

Ordre des chapitres :

1. `references/contrat.md` — Contrat Solvia
2. `references/00-introduction.md` — Introduction
3. `references/01-parcours-de-lecture.md` — Parcours de lecture
4. `references/02-construire-une-decision-de-jackpot-sit-and-go.md` — Construire une décision de Jackpot Sit and Go
5. `references/03-identifier-les-formats-et-leurs-regles.md` — Identifier les formats et leurs règles
6. `references/profondeurs.md` — Stratégies selon les tapis effectifs
7. `references/05-construire-le-preflop-a-trois-joueurs.md` — Construire le préflop à trois joueurs
8. `references/06-maitriser-le-heads-up.md` — Maîtriser le heads up
9. `references/07-jouer-un-jackpot-a-six-joueurs.md` — Jouer un Jackpot à six joueurs
10. `references/08-construire-le-jeu-au-flop.md` — Construire le jeu au flop
11. `references/09-decider-a-la-turn.md` — Décider à la turn
12. `references/10-decider-a-la-river.md` — Décider à la river
13. `references/11-relier-les-sizings-et-les-calculs-d-ev.md` — Relier les sizings et les calculs d EV
14. `references/12-multiplicateurs-paiements-et-icm.md` — Multiplicateurs paiements et ICM
15. `references/13-lire-les-profils-et-construire-les-adaptations.md` — Lire les profils et construire les adaptations
16. `references/14-situations-commentees.md` — Situations commentées
17. `references/15-exercices-strategiques-corriges.md` — Exercices stratégiques corrigés
18. `references/16-annexes-de-decision-et-glossaire.md` — Annexes de décision et glossaire
19. `references/17-sources-officielles-et-limites.md` — Sources officielles et limites

## Repère solveur préflop

Si le prompt contient « Solveur préflop », ce sont les EV d'arbres 6-max sans rake ni ICM (absents traités comme couchés, profondeur sur grille 20-200 BB). Utilise-les comme repère chip-EV ; corrige pour les paiements/ICM et les stats HUD, et dis-le dans reason.
