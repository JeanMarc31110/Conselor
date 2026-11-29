# Dévier de la référence avec une raison vérifiable

## Le contrat d'une exploitation

Une adaptation professionnelle répond à six questions : quelle tendance est identifiée, quelles observations la soutiennent, quelle faiblesse elle crée, quelle action change, pourquoi l'EV peut augmenter, et dans quelles conditions revenir à la référence. Sans cette chaîne, le mot exploitant risque de couvrir une préférence personnelle.

La stratégie de référence vise la meilleure action théorique disponible pour le nœud. Si aucune solution exacte n'est fournie, utiliser une heuristique de construction et l'annoncer. Une adaptation peut être raisonnable sans prouver sa supériorité chiffrée ; elle ne doit pas être présentée comme une EV calculée.

## Adversaire qui paie trop

Tendance : le joueur call des mains faibles aux tailles observées. Preuve attendue : plusieurs showdowns et occasions comparables, pas un seul hero call gagné. Faiblesse : ses calls protègent insuffisamment sa range contre la value et privent les bluffs de FE. Adaptation : miser plus souvent pour value avec les mains qui dominent ses calls, envisager une taille supérieure si les calls restent peu sensibles au prix, retirer les bluffs sans équité.

Le gain attendu vient des paiements trop larges, pas de l'idée que le joueur est « mauvais ». Si le sizing supérieur fait disparaître tous les calls moins bons, la value chère peut perdre son intérêt. Revenir vers la référence quand les folds augmentent ou que l'action tardive révèle une range devenue plus forte.

## Adversaire qui abandonne trop les blindes

Tendance : folds fréquents à de petites ouvertures dans une configuration précise. Faiblesse : le coût du vol est faible relativement au pot mort. Adaptation : élargir les opens avec priorité aux mains jouables et garder une taille économe si elle obtient le même résultat. Prévoir le reshove et ne pas confondre la fréquence de fold avec une garantie sur la prochaine main.

Le seuil de FE d'un bluff pur peut aider à comprendre la pression, mais un open préflop a des branches postflop et plusieurs joueurs à traverser. Le calcul de bluff river n'est donc pas un solve préflop. Réduire l'extension si l'adversaire défend plus, si un autre joueur s'adapte ou si l'ICM expose davantage le héros.

## Adversaire qui mise gros seulement en value

Tendance : dans plusieurs occasions tardives, les grosses mises montrées sont très fortes et les bluffs plausibles semblent absents. Faiblesse : sa range polarisée contient trop de value pour imposer les défenses théoriques habituelles. Adaptation : folder davantage de bluff catches, surtout ceux qui bloquent ses rares bluffs et ne bloquent pas sa value.

Le gain attendu est la réduction de calls insuffisamment rémunérés. Il ne faut pas retirer les calls avec des mains qui battent une partie de sa value sans vérifier cette comparaison. Revenir à une défense plus large si de nouveaux bluffs apparaissent, si les tailles changent ou si les situations ne sont plus comparables.

## Adversaire agressif sans discipline

Tendance : trop de mises ou relances avec mains faibles dans le nœud pertinent. Adaptation : conserver des mains fortes en check, payer avec de meilleurs bluff catches, réduire les bluffs qui seront relancés, et value les mains qui dominent ses continuations. Un call plus large doit rester limité par la cote, les ranges et l'ICM.

L'erreur inverse est de « laisser bluffer » quand l'adversaire aurait payé une grosse mise avec moins bien mais checke souvent derrière. Le trap doit être soutenu par sa propension à miser, pas par son agressivité générale. Revenir à la référence si sa fréquence ou sa sélection de mises se resserre.

## Pression ICM exploitante

La structure peut prévoir une défense serrée chez un stack couvert. Exploiter exige de vérifier que le joueur réagit effectivement de cette façon. Si le joueur ignore les paliers et paie trop, le bluff perd son intérêt même si son call est mauvais en EV de tournoi. Le héros ne doit pas se sacrifier pour démontrer l'erreur adverse.

Choisir la cible et la taille avec les autres joueurs derrière. Un open large contre deux moyens tapis prudents peut être bon ; la présence d'un short primé prêt à shove et d'un leader agressif change la branche. Le retour à la référence intervient après la bulle, une élimination, un changement de couverture ou une adaptation observée.

## Les déviations doivent avoir une amplitude proportionnée

Une petite information peut justifier un petit déplacement, pas une reconstruction complète. Déplacer une main frontière du fold vers l'open est différent d'ouvrir toutes les mains. Retirer quelques bluff catches est différent de folder toute sa range contre une mise. Plus le coût d'erreur est grand, plus la preuve nécessaire doit être forte.

L'IA doit enfin expliquer les alternatives. « Value plus cher » est incomplet si la seule cible qui paie moins bien n'existe pas sur ce runout. « Bluff davantage » est incomplet sans nommer les folds visés. Un conseil exploitant est vérifiable lorsqu'il indique ce qu'il attend de l'adversaire et ce qui l'invaliderait.
