# Exercices stratégiques corrigés

Toutes ces situations sont construites. Les équités données sont des entrées pédagogiques. Les réponses proposent une décision ou une branche conditionnelle, sans revendiquer une résolution générale du jeu.

## Exercice 1 Retrouver la position

Deux joueurs restent. Le bouton poste la petite blinde. Qui parle en premier avant et après le flop ?

Réponse : bouton/SB parle en premier préflop et en dernier postflop. BB ferme l'action préflop dans l'arbre ordinaire et agit en premier postflop. À trois joueurs, le bouton n'est pas SB. Une erreur ici inverse les arguments de réalisation d'équité et peut rendre une recommandation de limp ou de probe incohérente.

## Exercice 2 Calculer le SPR en duel

HU 12 BB avant blindes, SB ouvre à 2 BB, BB paie. Quel pot et quel SPR au flop sans ante ?

Réponse : chaque joueur a investi 2 BB au total. Le pot est de 4 BB, pas de 5,5 BB : la SB ne constitue pas une contribution morte supplémentaire puisqu'elle participe à la main. Chacun conserve 10 BB, SPR 2,5. Une top paire n'a pas automatiquement intérêt à shove 2,5 pots ; une petite value bet peut conserver les mains dominées.

## Exercice 3 Le call d'un tapis

Turn, pot 8 BB, adversaire shove 4 BB. Hero possède une équité fournie de 30 % contre la range exacte. Est-ce un call en modèle linéaire ?

Réponse : le pot final vaut 16 BB et le prix est 4, soit un seuil de 25 %. EV = 0,30 × 12 - 0,70 × 4 = 0,8 BB. Call gagne contre fold dans ce modèle. Si trois joueurs restent avec paiements non linéaires, les stacks et prix sont nécessaires ; le résultat en jetons ne suffit plus.

## Exercice 4 Un bluff sans showdown value

River, pot 6 BB, Hero envisage de miser 3 BB. Le taux de fold est une hypothèse de 40 %. Le bluff est-il profitable ? Est-il nécessairement supérieur au check ?

Réponse : EV = 0,40 × 6 - 0,60 × 3 = 0,6 BB si le bluff perd toujours lorsqu'il est payé. Le seuil de folds est un tiers. Si checker possède une valeur supérieure à 0,6, le bet n'est pas le meilleur choix malgré une EV positive. Il faut distinguer le seuil théorique et l'observation réelle des folds : le 40 % de cet exercice n'est pas une statistique de joueur.

## Exercice 5 Lire les paiements

Deux parties identiques ne diffèrent que par le prix du vainqueur : 10 ou 5 000. Puis une troisième paie 4 000/600/400. Comment adapter le raisonnement ?

Réponse : un facteur positif commun sur un prix unique change l'échelle de l'EV, sans changer l'ordre des actions dans le même modèle. La troisième partie ajoute des écarts de classement et une conversion ICM potentiellement non linéaire à trois joueurs. Il ne faut ni se crisper sur le seul montant ni ignorer une modification de répartition. Les variations de vitesse ou de tapis doivent aussi être contrôlées.

## Exercice 6 Une inversion ICM

Trois stacks de 100, prix 80/20/0. Hero choisit entre conserver son stack et affronter un autre stack égal sans argent mort. Avec une victoire il aurait 200 contre le troisième joueur à 100 ; une défaite l'élimine. Son équité supposée vaut 53 %.

Réponse : conserver vaut 100/3 = 33,333 unités. Gagner donne une valeur de 60 ; perdre zéro. Jouer vaut 31,8, donc refuser est supérieur malgré un gain de 6 jetons attendus. Le seuil est 5/9, environ 55,556 %. C'est un pari abstrait qui sert à isoler le modèle ; ne pas oublier les blindes et partages lors d'une vraie main.

## Exercice 7 Interpréter le limp

HU 16 BB, SB limp et Hero possède JTo en BB. La SB a déjà montré AA dans ses limps. Peut-on iso-shove automatiquement ?

Réponse : non. Un limp peut contenir des mains fortes et protéger le reste de la range. Checker conserve une option postflop ; une petite isolation reste possible dans un arbre cohérent. La seule présence d'une premium ne permet pas non plus d'affirmer que tous les limps sont forts. Il faut la fréquence des limps, leurs continuations face aux raises et des observations comparables.

## Exercice 8 La sixième place change la position

Six joueurs restent à 7 BB. Hero UTG possède K7o. Peut-il utiliser une range SB contre BB d'un duel ?

Réponse : non. Cinq joueurs restent à traverser et la domination est différente. Fold est une préférence heuristique prudente avec ces seules données. Les paiements et tous les stacks restent nécessaires pour une frontière plus précise. Si la même main se présente en duel SB/BB, sa valeur peut être supérieure, sans devenir un shove universel.

## Exercice 9 Règle de marque et données de partie

Un utilisateur dit jouer Twister Flash avec 500 jetons au départ. Les références datées indiquent 200. Que faire ?

Réponse : relever l'écart et demander la structure affichée ou le règlement du produit effectivement joué. La source datée n'autorise pas à remplacer une observation actuelle fiable ; le nom donné seul n'autorise pas non plus à déclarer les 500 jetons vérifiés. Donner un conseil conditionnel selon les BB réelles, tout en distinguant Twister classique et Flash. Aucun besoin d'un accès réseau pour appliquer cette discipline à l'usage du skill.

## Exercice 10 Très grande profondeur

Hero demande une analyse HU à 400 BB dans un Spin sans fournir l'opérateur. Peut-on refuser la profondeur ou annoncer que cette offre existe ?

Réponse : une situation de poker à 400 BB peut être analysée comme hypothèse explicite. Elle ne prouve pas que le produit commercial existe avec cette structure. La position, les nuts, les reverse implied odds et les futures mises prennent une importance accrue. Éviter de recopier un chart 100 BB ou une politique de stack off de faible SPR. Si la question porte sur l'offre commerciale, sa disponibilité reste non vérifiée.

## Exercice 11 Trois observations

Un joueur a fold trois fois face à un raise river. Peut-on en déduire qu'il sous-bluffe ses propres mises river ?

Réponse : non, ce sont deux comportements différents. Le fold face à une mise et la composition d'une range de mise ne mesurent pas la même faiblesse. De plus, trois observations ne déterminent pas un taux stable. Une adaptation correcte doit relier précisément la donnée à la branche visée, puis prévoir les conditions de retour à la référence.

## Exercice 12 Préparer la transition

Le short de la SB est éliminé d'un 3-max. Les deux autres passent en HU. Que faut-il mettre à jour ?

Réponse : positions et attribution du bouton pour la main suivante selon le règlement, stacks actuels et rapport effectif, blindes en cours, prix garantis et écart de gains, observations adverses pertinentes. Ne pas continuer à traiter le bouton comme une position séparée de la SB. Avec deux prix fixes, la valeur ICM devient affine ; les décisions de chip EV retrouvent le même classement dans ce modèle.

## Corriger les erreurs de raisonnement

Un exercice est manqué si la réponse propose une action impossible, confond jetons et monnaie, invente une équité ou prend les règles d'une autre room comme celles de la partie. Reprendre le chapitre concerné puis expliquer le mécanisme avec ses propres mots. Il n'est pas nécessaire de mémoriser une décimale pour reconnaître la bonne fonction de valeur.
