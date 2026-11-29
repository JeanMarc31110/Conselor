# Fondamentaux décisionnels

## Modèle économique

Le cash game sans rake convertit les jetons en valeur monétaire linéaire à valeur de jeton fixe. Il n'y a ni palier de gains ni prime d'élimination dans ce modèle. La gestion du risque personnel peut conduire à quitter une limite mais ne transforme pas un call négatif en jetons en call positif. Le rake, des frais particuliers ou un jackpot demandent un modèle explicitement différent.

Le manuel source enseigne une référence puis une exploitation ; il ne fournit pas une preuve de résolution générale du NLHE. Cette bibliothèque prolonge sa démarche sous l'hypothèse rake nul. Une identité de probabilité est exacte sous ses hypothèses. Un principe théorique décrit une relation générale. Une heuristique propose une ligne praticable sans preuve d'optimalité. Un exploit ajoute une hypothèse étayée sur le comportement adverse. Ne pas transformer ces trois derniers niveaux en fréquences résolues.

## Reconstituer l'état

Noter les blindes, positions actives, tapis initiaux et restants. À six joueurs l'ordre préflop est UTG, HJ, CO, BTN, SB, BB. Postflop le premier joueur actif à gauche du bouton agit d'abord. Une relance « à 9 BB » est un montant total ; « plus 9 BB » peut signifier un supplément. Demander le sens lorsque cela change le prix ou la légalité.

L'effectif contre un adversaire est le plus petit tapis mobilisable des deux. Si Hero a 180 BB, BTN 40 et BB 160, il n'existe pas un effectif unique de 40 BB pour toutes les confrontations : pot principal et pot secondaire engagent des ranges différentes. Le SPR utilise le tapis restant sur la street actuelle. Un tapis initial de 100 BB peut produire un SPR de 1 après des relances.

Vérifier l'unicité des cartes, les investissements et le tour d'action. Un check face à une mise est impossible. Un all in inférieur à une relance complète ne rouvre pas nécessairement l'action ; les règles de la partie doivent être connues. Suspendre un conseil précis si le récit est impossible au lieu de réparer silencieusement la main.

## Calculs de décision

P désigne le pot avant la mise adverse B. Pour un call de B sans investissement antérieur sur cette street, le pot final est P+2B. L'équité requise pour un call terminal vaut B/(P+2B). Son EV est e(P+B)-(1-e)B, soit e(P+2B)-B. Le fold vaut zéro au nœud courant ; les investissements antérieurs sont irrécupérables.

Pour un bluff terminal sans équité misant B dans P, sans relance possible, EV = fP-(1-f)B. Son seuil de fold vaut B/(P+B). Une mise 75 dans 100 exige 42,86 % de folds ; le call contre cette mise exige 30 % d'équité. Ces seuils répondent à des questions différentes. Si le bluff conserve de l'équité, sa branche payée change ; le seuil zéro équité ne suffit pas à évaluer un semi bluff avec mises futures.

| **Mise dans P** | **Équité du call terminal** | **Folds au bluff sans équité** |
| --- | --- | --- |
| 25 % | 16,67 % | 20,00 % |
| 50 % | 25,00 % | 33,33 % |
| 75 % | 30,00 % | 42,86 % |
| 100 % | 33,33 % | 50,00 % |
| 150 % | 37,50 % | 60,00 % |
| 200 % | 40,00 % | 66,67 % |

Ces égalités supposent absence de rake, branche terminale et équité contre la range qui mise, pas contre des cartes aléatoires. Au flop une équité brute de 30 % ne garantit pas de réaliser 30 % du pot : les mises futures forcent des folds et certaines améliorations restent dominées. Le meilleur choix peut aussi être une relance plutôt qu'un call.

## MDF et combinatoire

P/(P+B) est le complément du seuil de bluff sans équité. C'est une défense collective dans un modèle simplifié, pas une obligation personnelle de payer cette fraction de mains. Une défense inclut calls et raises. Avantages de range, position et futures streets empêchent sa transposition automatique. En multiway, ne pas répartir mécaniquement ce chiffre entre joueurs. Contre une range démontrée presque exclusivement en value, folder davantage peut augmenter l'EV.

Avant blockers, une paire précise possède six combos, une main suited quatre et une main offsuit douze. Un As en main réduit les AA adverses à trois combos. Cela ne signifie pas que chaque combo suit la ligne étudiée. Compter les mains qui arrivent effectivement après les mises et checks plutôt que tous les bluffs imaginables du board.

L'avantage de range concerne la distribution globale ; l'avantage de nuts concerne son extrémité forte. Posséder davantage de top pairs sur A72 ne signifie pas posséder chaque brelan. La stratégie doit faire cohabiter value, protection, checks et bluffs cohérents.

## Précisions utiles

Un sizing peut être conseillé sans pseudo mais pas sans savoir s'il reste 12 ou 120 BB. Un bluff catch dépend du montant, des couleurs et de la ligne complète. Demander les données qui changent la conclusion. À défaut, expliquer les branches : call plausible contre suffisamment de tirages ratés, fold contre une value serrée. Ne pas prétendre avoir comparé numériquement des équités inconnues. Terminer par la donnée qui ferait changer d'avis plutôt que par une certitude décorative.
