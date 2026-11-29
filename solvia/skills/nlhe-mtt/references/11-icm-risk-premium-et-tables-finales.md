# ICM risk premium et tables finales

## Ce que mesure le modèle

L'Independent Chip Model attribue une probabilité de classement à partir des stacks, puis pondère les paiements correspondants. Dans sa forme standard, il ne prend pas directement en compte la compétence, l'ordre des blindes, les futures augmentations ou la dynamique des primes. C'est un modèle de valeur et non une observation du futur. Les principes sont documentés notamment par le cours ICM du MIT et le glossaire Risk Premium de GTO Wizard ; les exemples chiffrés ci dessous sont construits pour ce manuel.

La non linéarité de la valeur des jetons existe dès que la structure de gains n'est pas winner takes all ; son importance pratique varie. Dire que « l'ICM commence à la bulle » est donc faux. En début de grand field, la chip EV peut constituer une approximation pratique, à condition d'annoncer cette simplification et d'éviter de la transporter vers une grosse décision monétaire.

## Un calcul complet à trois joueurs

Situation pédagogique volontairement simplifiée : trois stacks de 50, 30 et 20 unités, paiements de 50, 30 et 20 unités monétaires. Le héros possède 30. On ignore blindes, position et jeu futur pour isoler la conversion de valeur.

La probabilité ICM du héros de terminer premier est 30/100 = 0,30. Sa probabilité de finir deuxième est la somme des deux cas où un autre joueur gagne : (50/100) × (30/50) + (20/100) × (30/80) = 0,30 + 0,075 = 0,375. Sa probabilité de troisième place est donc 1 - 0,30 - 0,375 = 0,325. Sa valeur vaut 0,30 × 50 + 0,375 × 30 + 0,325 × 20 = 32,75 unités monétaires.

Supposons maintenant qu'il puisse refuser un pari ou jouer ses 30 contre 30 du leader, sans pot mort. S'il gagne, les stacks deviennent 20, 60 et 20. Sa probabilité de première place est 0,60 ; celle de deuxième est 0,20 × (60/80) + 0,20 × (60/80) = 0,30 ; celle de troisième est 0,10. Sa valeur devient 0,60 × 50 + 0,30 × 30 + 0,10 × 20 = 41.

S'il perd, il termine troisième et reçoit 20. Refuser conserve 32,75. Le seuil d'équité monétaire q satisfait q × 41 + (1 - q) × 20 = 32,75, soit q = 12,75/21 = 60,7142857 %. Le seuil en jetons était seulement 50 %. Le risk premium de ce pari abstrait est donc d'environ 10,714 points de pourcentage.

Avec une probabilité de gain hypothétique de 55 %, jouer produit 33 jetons attendus contre 30 en refusant, mais une valeur de 0,55 × 41 + 0,45 × 20 = 31,55, inférieure à 32,75. Le pari gagne 3 jetons attendus tout en perdant 1,20 unité monétaire d'espérance. Aucune équité de main réelle n'est affirmée : 55 % est une donnée de l'exercice. Une vraie main inclurait les blindes, antes, ranges, éventuels partages et autres branches.

## Seuil général de décision

Si Ufold est la valeur de tournoi après fold, Uwin celle après call gagnant et Ulose celle après call perdant, le seuil dans un modèle binaire sans partage est (Ufold - Ulose)/(Uwin - Ulose). Il faut calculer les trois états cohérents, en tenant compte des contributions déjà engagées. Ajouter simplement « 5 % d'ICM » à une cote n'est pas une méthode générale.

Le risk premium dépend du duel précis. Le héros peut être très exposé contre le leader et beaucoup moins contre un short qu'il couvre largement. Sa valeur dépend aussi des autres stacks et des paiements : remplacer un troisième joueur de 20 BB par un joueur de 1 BB peut fortement changer le coût d'une élimination. La profondeur relative complète donc la profondeur effective.

## Bulle et paliers

À la bulle, un gros saut de paiement rend certaines pertes particulièrement coûteuses. Les stacks moyens peuvent disposer d'une bonne espérance de cash sans gagner beaucoup de jetons supplémentaires, tout en perdant beaucoup si le leader les élimine. Les calls marginaux deviennent alors des candidats naturels au resserrement ; les petites agressions qui exploitent les folds peuvent garder de la valeur.

Un short n'est pas autorisé à attendre dans toutes les situations. S'il doit poster des blindes avant les autres et n'a presque aucune chance de survivre passivement, il peut devoir prendre un risque. À l'inverse, un micro stack peut avoir intérêt à conserver sa fraction de blinde si une élimination extérieure est pratiquement imminente. Il faut des données : paiements, nombre de joueurs, stacks et rotation. La peur de bust ne remplace pas ce bilan.

Les paliers après l'entrée dans l'argent ne font pas disparaître l'ICM. L'importance peut augmenter de nouveau en fin de tournoi, mais aucune courbe universelle ne résout tous les événements. Une structure très plate, une table finale avec plusieurs shorts et un gros écart de paiement créent une dynamique différente d'un événement très orienté vers la première place.

## Gros et moyens tapis

Le leader peut appliquer une pression rentable aux stacks qui ne veulent pas risquer leur survie. Cela ne signifie pas ouvrir chaque main : il reste d'autres leaders, des shorts peu sensibles à la pression et des ranges de défense capables de payer. Une exploitation doit cibler les joueurs qui foldent effectivement, avec des tailles compatibles avec le risque pris.

Le stack moyen doit distinguer agresser et payer. Le shove conserve la possibilité de gagner sans showdown ; le call doit réaliser sa valeur contre la range adverse. Mais un shove sans FE contre un adversaire qui couvre et paie largement peut être très coûteux. Les slogans « toujours être l'agresseur » et « ne jamais payer en ICM » sont tous deux faux.

## Le heads up final

Quand il ne reste que deux joueurs et deux prix fixes, chaque joueur possède déjà le deuxième prix. L'enjeu supplémentaire est la différence entre premier et deuxième. Dans le modèle ICM standard, la valeur du stack est alors affine en sa fraction des jetons : deuxième prix + fraction de jetons × écart des prix. Maximiser les jetons maximise donc cette valeur, sans risk premium ICM additionnel. Les primes, accords, règles spéciales ou différences de compétence peuvent ajouter d'autres considérations ; ne pas annoncer l'équivalence sans vérifier ces conditions.

## Limites et discipline

Une valeur ICM statique peut sous représenter l'avantage d'une position future ou l'urgence des blindes. Une approximation ne doit pas être déguisée en certitude. Pour les décisions proches, demander les données manquantes et annoncer que la ligne est sensible au modèle. Pour une décision loin du seuil, une recommandation qualitative peut être robuste même sans décimales.

La compétence professionnelle consiste à combiner une comptabilité exacte, une range plausible et la bonne fonction de valeur. Le modèle ne corrige pas une range adverse inventée. Une valeur calculée à partir d'entrées fausses reste une mauvaise base de décision.
