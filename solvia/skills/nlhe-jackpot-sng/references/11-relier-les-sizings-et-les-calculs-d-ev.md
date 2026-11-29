# Relier les sizings et les calculs d EV

## Unités et montants

Préflop, « raise à 2 BB » signifie une contribution totale de 2 BB sur la rue. Une SB ayant déjà posté 0,5 BB ajoute 1,5 BB. Postflop, exprimer la mise en montant et fraction du pot. Les tapis doivent être ceux restant au moment de l'action pour calculer un SPR et ceux avant la main pour reconstituer les gains et pertes. Les jetons déjà au milieu sont un coût passé ; ils comptent dans le pot gagné, mais ne doivent pas être payés une seconde fois dans le calcul du risque.

Les minimums de relance et les actions encore ouvertes doivent être respectés. Une relance all-in inférieure au minimum légal d'une relance complète peut ne pas rouvrir l'action pour un joueur ayant déjà parlé, selon les règles applicables. Sans historique exact, ne pas recommander une action dont la légalité est incertaine. Les exemples ordinaires ci-dessous n'utilisent pas cette exception.

## Cote d un call all in

Si le pot contient P avant la mise adverse, l'adversaire mise B et le call coûte B, le pot final vaut P+2B. Le seuil d'équité chip EV vaut B/(P+2B). Exemple construit : P=8 BB, B=4 BB, call 4 pour un pot final de 16 BB. Il faut 25 % d'équité contre la range de mise. Avec une équité hypothétique de 30 %, EV(call)=0,30×12−0,70×4=0,8 BB par rapport au fold, hors ICM et cas de partage.

Le chiffre de 30 % est une hypothèse pédagogique, pas une équité évaluée pour une main. Dans une main réelle, si aucune équité n'est fournie ou calculée dans les connaissances disponibles, ne pas l'inventer. Expliquer quelles catégories adverses rendent la main favorite ou dominée et donner un conseil conditionnel.

## Seuil de fold d un bluff sans équité

Pour miser B dans un pot P avec une main qui perd toujours si elle est payée, EV=F×P−(1−F)×B. Le seuil est F=B/(P+B). Un bluff demi-pot exige donc plus de 33,33 % de folds, un bluff pot plus de 50 %. Ces seuils ne signifient pas que l'adversaire doit toujours défendre exactement le complément : positions, ranges, mises futures et valeur du check modifient l'analyse complète.

Exemple construit : pot 6 BB, mise 3 BB, fold estimé sous hypothèse à 40 %. EV=0,40×6−0,60×3=0,6 BB. Mais si checker gagne parfois le pot, comparer ce 0,6 BB à l'EV du check, pas seulement à zéro. Un bluff théoriquement profitable contre le fold n'est pas automatiquement le meilleur usage d'une main possédant de la showdown value.

## Semi bluff

Si une mise all-in risque B dans P, obtient un fold avec probabilité F et possède équité e contre les calls, alors EV=F×P+(1−F)×[e×(P+B)−(1−e)×B], sous hypothèses HU sans paiements non linéaires. Une équité résiduelle réduit le besoin de folds. Elle n'autorise pas à appeler « semi-bluff » une mise qui ne fait jamais coucher et investit trop contre une range dominante.

L'analyse d'un shove préflop doit compter les blindes déjà postées et les calls asymétriques. Si la SB shove un stack total de 8 BB, son risque supplémentaire n'est pas 8 BB mais 7,5 BB au moment où elle agit. La BB n'ajoute pas 8 BB, mais 7 BB si elle avait 8 BB avant blindes. Employer les montants exacts évite les erreurs de seuil. Avec deux adversaires, il faut également plusieurs branches de call ; un modèle HU ne suffit plus.

## Géométrie des mises

Une suite de mises cohérente donne un sens aux sizings. Exemple construit : pot 4 BB, stacks restants 10 BB. Une mise flop de 1 BB payée donne pot 6 BB et 9 BB restants. Une mise turn de 3 BB payée donne pot 12 BB et 6 BB restants ; la river propose alors un shove demi-pot. Cette ligne est une illustration arithmétique, pas une prescription à appliquer à toutes les textures.

Le joueur doit se demander quelles mains paient chacune de ces mises et quels bluffs arrivent river. Un sizing ne devient pas bon parce qu'il permet d'investir exactement le tapis. Inversement, une ligne de petites mises peut être insuffisante si les meilleures mains veulent construire un gros pot contre des bluff catchers inélastiques.

## Références pratiques de tailles

| **Situation** | **Point de travail heuristique** | **Vérification avant emploi** |
| --- | --- | --- |
| Open court non all-in | Souvent examiner d'abord 2 BB | Réponse aux reshoves et minimum légal |
| Iso HU contre limp | Petite relance ou shove selon profondeur et range | Force cachée du limp et SPR créé |
| C-bet sur board statique favorable | Examiner 25 à 33 % pot | Défenses nombreuses et checks protégés |
| Value polarisée sur bonne turn | Examiner 60 à 100 % pot ou plus si justifié | Avantage de nuts, tapis et calls adverses |
| River bluff catcher | Comparer cote et range de mise | Sous-bluff documenté et paiements |

Ces tailles sont des candidats de raisonnement. Elles ne sont ni un menu obligatoire ni une preuve de fréquences optimales. Une action professionnelle peut être de checker lorsque aucune taille de mise ne gagne assez contre la range adverse.
