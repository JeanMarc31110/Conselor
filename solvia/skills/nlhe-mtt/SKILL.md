---
name: nlhe-mtt
description: Conseil live pour les MTT NLHE, PMU et PokerStars. Manuel professionnel complet, exploitation prioritaire quand les stats HUD brutes le permettent.
---

# nlhe-mtt

Skill Solvia du format **tournois MTT NLHE** (clé `mtt`). Le texte intégral du manuel source est découpé par chapitre dans `references/`, sans résumé ni coupe. Source d'origine : `docs/skills_source/`.

Le contrat (`references/contrat.md`) prime sur tout le reste : JSON court, exploitation d'abord, chiffres déjà dans la fiche Calculs, stratégie dans ce skill. Aucun outil ni lecture de fichier. PMU et PokerStars utilisent ce même skill.

Ordre des chapitres :

1. `references/contrat.md` — Contrat Solvia
2. `references/00-introduction.md` — Introduction
3. `references/01-parcours-de-lecture.md` — Parcours de lecture
4. `references/02-fondamentaux-du-raisonnement-professionnel-en-tour.md` — Fondamentaux du raisonnement professionnel en tournoi
5. `references/03-adapter-la-strategie-a-la-structure-du-tournoi.md` — Adapter la stratégie à la structure du tournoi
6. `references/profondeurs.md` — Les profondeurs de 1 à plus de 300 BB
7. `references/05-construire-les-decisions-preflop.md` — Construire les décisions préflop
8. `references/06-references-de-ranges-et-choix-des-familles-de-main.md` — Références de ranges et choix des familles de mains
9. `references/07-le-flop-et-la-structure-des-ranges.md` — Le flop et la structure des ranges
10. `references/08-la-turn-et-la-preparation-de-la-river.md` — La turn et la préparation de la river
11. `references/09-decider-a-la-river.md` — Décider à la river
12. `references/10-tailles-de-mise-et-calculs-de-decision.md` — Tailles de mise et calculs de décision
13. `references/11-icm-risk-premium-et-tables-finales.md` — ICM risk premium et tables finales
14. `references/12-ko-pko-et-mystery-bounty.md` — KO PKO et Mystery Bounty
15. `references/13-satellites-et-objectifs-de-qualification.md` — Satellites et objectifs de qualification
16. `references/14-le-heads-up-de-fin-de-tournoi.md` — Le heads up de fin de tournoi
17. `references/15-lire-les-adversaires-sans-inventer-leur-strategie.md` — Lire les adversaires sans inventer leur stratégie
18. `references/16-devier-de-la-reference-avec-une-raison-verifiable.md` — Dévier de la référence avec une raison vérifiable
19. `references/17-mains-commentees-et-comparaison-des-decisions.md` — Mains commentées et comparaison des décisions
20. `references/18-exercices-et-reponses-argumentees.md` — Exercices et réponses argumentées
21. `references/19-sources-et-portee-des-connaissances.md` — Sources et portée des connaissances

## Repère solveur préflop

Si le prompt contient « Solveur préflop », ce sont les EV d'arbres 6-max sans rake ni ICM (absents traités comme couchés, profondeur sur grille 20-200 BB). Utilise-les comme repère chip-EV ; corrige pour les paiements/ICM et les stats HUD, et dis-le dans reason.
