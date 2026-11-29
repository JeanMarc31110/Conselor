# Tailles de mise et calculs de décision

## Parler en montants sans ambiguïté

Préflop, écrire la taille totale de la relance en BB. Postflop, écrire le montant et sa fraction du pot avant la mise. Une relance « trois fois » doit préciser si elle porte sur la mise adverse ou sur le total du pot. Vérifier aussi la relance minimale légale et les conséquences d'un petit all in qui ne rouvre pas nécessairement l'action selon les règles de l'événement.

Les tailles sont des instruments au service d'une range. Un open petit risque peu pour voler, mais offre une meilleure cote aux blindes. Un gros 3 bet réduit la réalisation du caller et construit le pot ; il peut aussi faire fold les mains dominées recherchées. Le sizing doit donc répondre à la range adverse et au stack, pas à une habitude visuelle.

## Points de départ heuristiques

| **Nœud** | **Candidat à examiner** | **Variables qui imposent une adaptation** |
| --- | --- | --- |
| Open 15 à 40 BB | Environ 2 à 2,3 BB totales | Antes, joueurs derrière, tendance à call, ICM |
| Open 40 à 100 BB | Environ 2 à 2,5 BB totales | Format de table, position, élasticité des calls |
| Iso contre limp | Plus grand qu'un open si value et calls nombreux | Nombre de limpers, position, effectifs, risque de shove |
| 3 bet en position | Examiner environ 2,5 à 3,5 fois l'open lorsque la profondeur le permet | À faible tapis, un shove ou une taille plus petite change l'arbre |
| 3 bet hors position | Examiner une taille supérieure au candidat en position | Réalisation du caller, profondeur et composition de range |
| C bet petite taille | Environ 20 à 35 % du pot comme candidat | Avantage de range, texture, multiway, SPR |
| Bet moyen | Environ 40 à 75 % du pot comme candidat | Value ciblée et prix des tirages |
| Grosse mise ou overbet | Range plus polarisée et cible clairement définie | Avantage de nuts, profondeur, bloqueurs, ICM |

Ces intervalles ne prescrivent aucune fréquence exacte. Une stratégie résolue peut utiliser d'autres tailles ; un exploit justifié peut s'en écarter fortement. À 10 BB, reprendre un 3 bet de trois fois l'open sans regarder le stack restant est particulièrement dangereux.

## Cotes et seuils

Pour un call all in sans mises futures, si le pot avant le call vaut P et le complément C, l'équité minimale en chip EV vaut C/(P + C). Par exemple, payer 8 dans un pot de 12 exige 8/20 = 40 %. Le pot de 12 inclut déjà la mise adverse. Si la main peut encore faire face à d'autres mises, ce seuil d'équité brute n'est plus une décision complète : réalisation, reverse implied odds et branches futures interviennent.

Pour un bluff pur risquant B afin de gagner un pot P, avec perte de toute la mise en cas de call et aucune équité, la FE d'indifférence est B/(P + B). Miser 50 dans 100 exige plus de 33,33 % de folds. Cela ne signifie pas qu'un semi bluff ayant de l'équité exige autant de folds, ni qu'un joueur réel fold à cette fréquence.

Un shove peut être analysé avec un modèle simple. Définir D comme le pot déjà présent, S comme le montant supplémentaire investi par le héros, C comme le supplément du caller, f comme la probabilité que tout le monde fold et q comme l'équité contre le caller. Alors EV en jetons = fD + (1 - f)[q(D + C) - (1 - q)S]. Le modèle suppose un seul caller possible, sans autre branche ni valeur ICM.

Avec D = 2,5, S = 10, C = 10 et q = 35 %, la branche où le héros est payé vaut 0,35 × 12,5 - 0,65 × 10 = -2,125 BB. La FE nécessaire est 2,125/(2,5 + 2,125), soit environ 45,95 %. Ce sont des variables pédagogiques définies, pas une main de poker dont l'équité aurait été inventée. En multiway ou PKO, il faut distinguer les scénarios et les unités.

## Planifier plusieurs streets

Supposons un pot P et un stack restant S par joueur, en heads up. Après une mise b suivie, le pot devient P + 2b et le stack S - b. Cette relation suffit à vérifier la taille du shove suivant. Avec P = 10 et S = 20, miser 5 puis être payé crée un pot de 20 et laisse 15 : le shove suivant vaut 75 % du pot. Une mise de 2 laisse un pot de 14 et un stack de 18 : le shove suivant est un overbet d'environ 129 %.

Il n'existe pas de nécessité de faire grossir le pot régulièrement : le meilleur plan dépend de la range et des cartes futures. Le calcul permet simplement d'éviter une incohérence, par exemple une petite mise avec une main qui ne peut supporter aucune des mises river qu'elle crée.

## Adapter sans devenir lisible

Un adversaire qui paie presque le même éventail contre une demi mise et une mise de pot offre une possibilité de value plus chère. Il faut néanmoins garder à l'esprit que la taille peut révéler la force si le joueur l'observe. Contre une cible inattentive, une simplification exploitante peut être rentable ; contre un régulier attentif, la cohérence globale des ranges reste importante.

Le sizing doit enfin respecter l'objectif de tournoi. Menacer le tapis d'un joueur couvert peut produire beaucoup de folds ; engager le sien contre un leader pendant qu'un short est proche d'être éliminé peut coûter un risk premium élevé. Les mêmes montants de BB peuvent donc correspondre à des pressions monétaires très différentes.
