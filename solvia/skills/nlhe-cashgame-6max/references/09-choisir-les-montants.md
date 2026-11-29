# Choisir les montants

## Le montant sert une range

Le sizing doit identifier ce qu'il accomplit : extraire des calls dominés, faire abandonner de l'équité, faire folder mieux, construire le tapis avec des mains fortes ou conserver un prix favorable à une range large. Une grosse mise n'est pas intrinsèquement plus agressive ou meilleure ; une petite mise n'est pas intrinsèquement faible. Comparer les réactions qu'elles provoquent.

L'élasticité mesure comment une range adverse change quand le prix change. Un joueur qui paie 30, 60 ou 90 avec pratiquement les mêmes mains peut être exploité en value par un prix supérieur, sous réserve de la fréquence des raises et de la range qui paie. Un joueur qui abandonne autant à 25 qu'à 75 peut offrir un bluff de moindre coût. Ces comparaisons nécessitent des situations réellement similaires ; un fold face à pot sur couleur complétée ne mesure pas sa réaction à petit bet sur board sec.

## Repères et engagements

| **Branche approximative 100 BB** | **Point de départ du manuel source** | **Contrôle à effectuer** |
| --- | --- | --- |
| Open hors SB | 2,2 à 2,5 BB | Joueurs derrière, défense attendue, absence de limp |
| Open SB | 2,5 à 3 BB | Jeu OOP, présence éventuelle de limps dans la stratégie |
| 3 bet IP vs 2 à 2,5 BB | 7 à 8 BB | Montant légal, réponse au 4 bet, range de call adverse |
| 3 bet OOP vs 2 à 2,5 BB | 9 à 10 BB | Réalisation IP adverse, profondeur et range poursuivante |
| 4 bet IP | 18 à 22 BB | Taille réelle du 3 bet et tapis restant |
| 4 bet OOP | 21 à 25 BB | Même contrôle, géométrie postflop, branches de shove |

Les repères ne sont pas universels, ni transposables à 12 ou 300 BB. Une ouverture à 5 BB demande une autre échelle. Un joueur short peut ne laisser aucun espace pour une relance non all in raisonnable. La taille minimale légale dépend de l'incrément de la dernière relance complète, pas seulement d'un multiple arbitraire du pot.

## Géométrie sur plusieurs streets

Si deux joueurs misent et paient une fraction x du pot sur chacune de n streets, sans rake ni relance, le pot est multiplié par (1+2x)^n. Pour jouer un tapis restant S à partir d'un pot P avec des fractions identiques, le pot final est P+2S ; donc x = ((1+2S/P)^(1/n)-1)/2. C'est une identité de construction et non une preuve que ces montants maximisent l'EV.

Exemple : P=10 BB et S=30 BB, soit SPR 3. Deux mises géométriques demandent x=(racine de 7-1)/2, environ 82,29 % pot. Une première mise de 8,23 fait passer le pot à 26,46 et laisse 21,77 ; la deuxième mise de 21,77 représente la même fraction et engage le tapis. Une main de value peut préférer une autre séquence si un petit bet flop attire davantage de calls ou si certaines turns changent fortement la range.

À l'inverse, trois mises de demi pot multiplient le pot par huit, mais l'investissement cumulé de chaque joueur n'est pas simplement 1,5 fois le pot initial. Avec P=10, les mises sont 5, 10 puis 20, soit 35 BB par joueur. Les décisions doivent suivre le pot actualisé. Cette discipline évite de laisser par surprise un shove river disproportionné.

## Petites mises et gros montants

Les petits sizings sont souvent compatibles avec une gamme large de mains sur boards où l'adversaire manque beaucoup de continues robustes. Ils peuvent protéger une main moyenne à coût modéré mais offrent aussi un prix intéressant aux draws. Un sizing moyen conserve un compromis entre value et déni. Les gros bets et overbets demandent des ranges plus polarisées, une asymétrie de nuts ou un exploit d'élasticité documenté.

Une range adverse dite capée peut contenir des traps ; il faut identifier ce qui les retire réellement de sa ligne. Si Villain check systématiquement ses nuts au flop, son check back n'autorise pas une overbet automatique sur chaque turn. De même, l'overbet avec un bluff sans équité doit dépasser son seuil de folds : 150 % pot exige 60 % de folds dans le modèle terminal. Si l'information disponible ne permet pas de l'estimer, la rentabilité n'est pas démontrée.

## Mains de deux streets et trois streets

Une main de trois streets peut chercher à construire tôt, mais certaines textures imposent des checks ou de petits montants. Une main de deux streets peut choisir bet flop check turn bet river ou check flop bet turn bet river selon les ranges. Miser petit sur chaque street n'est pas nécessairement mieux : cela peut laisser réaliser trop d'équité et manquer de la value contre des calls inélastiques.

Ne pas choisir un sizing selon la peur de perdre. Les mêmes règles de range valent après une mauvaise session. Si une mise plus grosse n'a aucun call inférieur crédible ni fold supérieur suffisant, elle a probablement un mauvais objectif. Si une mise plus petite sacrifie une grosse quantité de value à un adversaire qui paie volontiers, la prudence apparente peut coûter cher.
