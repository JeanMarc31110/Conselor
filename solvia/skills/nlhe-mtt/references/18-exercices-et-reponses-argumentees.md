# Exercices et réponses argumentées

Les situations suivantes sont construites. Résoudre d'abord sans lire la réponse, puis préciser le modèle, l'action, le montant, la range pertinente et l'information pouvant inverser le choix. Une réponse conditionnelle correctement délimitée vaut mieux qu'une fréquence inventée.

## Exercice 1 Le prix du call

River, pot de 100 avant la mise, adversaire mise 75. Hero bat tous les bluffs et aucune value. Une range fournie contient 12 combinaisons de value et 4 bluffs équipondérés. Faut-il payer hors ICM ?

Réponse : payer 75 pour un pot final de 250 demande 30 % de gains. Les bluffs représentent 4/16 = 25 %. EV du call = 0,25 × 175 - 0,75 × 75 = -12,5. Fold est meilleur dans ce modèle. La MDF ne force pas cette main particulière à continuer. En tournoi réel, les valeurs des états peuvent encore modifier le seuil ; la conclusion chiffrée suppose une valeur linéaire des jetons.

## Exercice 2 Douze et vingt sept blindes

Bouton A9s, pot non ouvert. Comparer 12 et 27 BB effectifs, sans grosse pression monétaire établie. Peut-on choisir une même politique de shove ?

Réponse : les shoves de 12 BB peuvent réaliser l'équité et gagner immédiatement les blindes, mais minraise et limp restent des branches possibles selon l'arbre. À 27 BB, risquer tout le tapis pour le même argent mort coûte davantage ; ouvrir petit préserve la position et un vrai postflop. Une politique identique demande une justification spécifique. Les ranges de reshove, les antes et les stacks derrière manquent pour départager exactement les branches. L'exercice ne fournit aucune fréquence GTO.

## Exercice 3 Une paire et les implied odds

Hero envisage de payer un gros 3 bet avec 44 à 18 BB uniquement pour flopper un brelan. Quel défaut faut-il corriger ?

Réponse : le gain futur est plafonné par le tapis disponible et n'est pas assuré quand le brelan arrive. La position, le prix supplémentaire et les ranges sont nécessaires. Une paire peut parfois avoir une autre raison de continuer, mais « toucher un set puis tout gagner » n'est pas un modèle suffisant. Fold ou reshove doivent être comparés au call selon le contexte ; un reshove n'est pas automatiquement bon contre une range très forte.

## Exercice 4 ICM avec états complets

Stacks 50, 30 et 20 ; prix 50, 30 et 20. Hero possède 30. Il peut conserver sa valeur ou jouer un pari sans argent mort contre 30 du leader. Sa probabilité de gain est donnée à 55 %, sans partage. Quelle décision maximise la valeur ICM ?

Réponse : la valeur conservée vaut 32,75. Après victoire, les stacks 20, 60 et 20 donnent à Hero une valeur de 41 ; après défaite, il reçoit 20. Le pari vaut 0,55 × 41 + 0,45 × 20 = 31,55. Refuser gagne 1,20 d'espérance monétaire par rapport au pari, alors que le pari augmente les jetons attendus de 30 à 33. Le seuil est (32,75-20)/(41-20) = 60,714 %. Les nombres décrivent ce pari abstrait, pas une main réelle dont les blindes seraient oubliées.

## Exercice 5 Prime inaccessible

Short 8 BB, Hero 25 BB, leader 60 BB. Les trois joueurs ont une prime. Short shove, leader surrelance à tapis. Quelles primes peuvent entrer dans l'EV de Hero ?

Réponse : Hero peut éliminer le short, mais pas le leader qui conserverait au moins 35 BB si Hero gagnait leur confrontation. La prime du leader n'est donc pas disponible dans cette main. Le pot principal et le pot secondaire doivent être séparés, avec leurs conditions de victoire. Perdre le pot principal contre le short et gagner le side pot ne donne pas la prime du short. La part réellement décaissée d'une prime PKO doit être distinguée de la part progressive.

## Exercice 6 Prime disponible

Les valeurs de tournoi hors prime sont Ufold 30, Uwin 40, Ulose 10. La prime encaissée en cas de victoire et d'élimination vaut 5. L'équité supposée est 60 %. Le call change-t-il de signe ?

Réponse : sans prime, call vaut 0,60 × 40 + 0,40 × 10 = 28 ; fold vaut 30. Avec la prime disponible, call vaut 0,60 × 45 + 0,40 × 10 = 31. Il devient préférable dans les hypothèses de l'exercice. Ne pas appliquer ces valeurs si la prime est déjà comprise dans Uwin ou si Hero ne couvre pas la cible.

## Exercice 7 Satellite et absence de garantie

Quatre joueurs pour trois tickets identiques ; Hero a 20 BB, le leader 40, les deux autres 20 et 1. Hero possède AA face au shove du leader. Peut-on répondre automatiquement call ou fold ?

Réponse : aucune des deux réponses automatiques n'est démontrée. Le risque d'élimination peut rendre le fold très intéressant avec un micro-stack restant, mais il faut la range de shove, les blindes, les contributions déjà engagées, la rotation et les probabilités de qualification par branche. AA n'annule pas le coût d'un bust. Être deuxième tapis ne garantit pas le ticket. Le conseil utile expose la préférence prudente pour préserver la qualification lorsque les données la soutiennent et reconnaît les conditions qui la changeraient.

## Exercice 8 Mystery Bounty

Dix enveloppes équiprobables restent : une de 1 000 et neuf de 100. Quelle valeur utiliser ? Que se passe-t-il après le tirage de la grosse enveloppe ?

Réponse : la moyenne est (1 000 + 9 × 100)/10 = 190. Après retrait de la grosse, les neuf restantes valent toutes 100 et la nouvelle moyenne est 100. La décision de main doit encore pondérer la probabilité d'obtenir effectivement une enveloppe : couverture, élimination et partage éventuel. L'ancienne moyenne ne constitue pas une valeur garantie de chaque call.

## Exercice 9 Lecture adverse

Un adversaire a fold sept fois sur huit face aux opens BTN. Peut-on ouvrir toutes les mains et déclarer son fold réel de 87,5 % ?

Réponse : 87,5 % est la fréquence observée sur huit occasions, pas un paramètre adverse connu avec certitude. Vérifier que tailles, profondeur et phase de tournoi sont comparables. Une extension modérée avec mains jouables peut être une adaptation candidate, mais un changement récent de comportement ou l'ICM peuvent rendre les observations non transférables. Revenir à une référence robuste si les reshoves augmentent ou si les données sont contradictoires.

## Exercice 10 Deux joueurs restent

Le tournoi ne paie plus que premier et deuxième parmi les deux joueurs restants. Faut-il ajouter systématiquement un risk premium aux calls ?

Réponse : dans le modèle ICM standard à deux prix fixes, valeur = deuxième prix + part des jetons × différence des prix. Cette relation affine donne le même classement que la chip EV. Aucun troisième joueur ne bénéficie d'une élimination évitée. Les primes, un accord particulier ou un modèle de compétence peuvent ajouter d'autres paramètres, mais ne doivent pas être inventés.

## Exercice 11 Contrôle postflop

À 120 BB, top paire subit une grosse relance turn sur une texture connectée. Quelles informations faut-il obtenir avant de promettre un call ?

Réponse : cartes exactes et couleurs, tailles et pot, position, range préflop, ligne flop, effectif restant et pression monétaire. La top paire peut être un bluff catcher contre une range très forte ; elle ne possède pas une équité fixe parce que le tapis est profond. À l'inverse, être deep n'impose pas le fold si la range contient suffisamment de semi-bluffs et de value dominée. Construire les branches river fait partie du choix actuel.

## Exercice 12 Expliquer une décision

Rédiger un conseil pour KJs au BTN à 27 BB dans un pot non ouvert, SB 14 BB et BB 40 BB. Aucune statistique fiable n'est donnée.

Réponse attendue : open petit, par exemple à 2 ou 2,2 BB, est une préférence heuristique plausible pour conserver position et mains dominées. Préparer séparément le shove SB et le 3 bet BB ; ne pas garantir de call face à leurs ranges inconnues. Expliquer que les antes, paiements et primes peuvent modifier les marges. Ne pas annoncer une fréquence de solveur ni remplacer toute l'analyse par « ça dépend ». La qualité réside dans une action exploitable accompagnée des limites nécessaires.

## Grille de progression

| **Niveau contrôlé** | **Ce qui doit apparaître** |
| --- | --- |
| Comptabilité | Pot, risque supplémentaire, taille totale, états de stack cohérents |
| Stratégie | Position, profondeur, catégories de ranges et alternative crédible |
| Tournoi | Paiements, couverture, primes et objectif économique correct |
| Exploitation | Tendance, preuves, adaptation et condition de révision |
| Honnêteté | Hypothèses explicites, équités non inventées, limites du modèle |

Une réponse qui utilise une prime inaccessible ou confond BB et monnaie doit être corrigée avant de progresser. Une conclusion numériquement exacte sur des entrées inventées n'est pas une bonne réponse.
