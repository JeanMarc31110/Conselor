# KO PKO et Mystery Bounty

## Identifier la règle avant la stratégie

Un KO classique verse une prime lorsqu'un adversaire est éliminé. Un PKO partage souvent la prime entre un paiement immédiat et une augmentation de la prime du vainqueur, mais la proportion est une règle de produit et doit être vérifiée. La page officielle PokerStars consultée le 29 octobre 2026 décrit un partage 50/50 dans son PKO standard. Ce n'est pas une loi universelle des tournois à primes.

Le Mystery Bounty ajoute une distribution de primes cachées et une phase d'activation. Le calendrier exact, le contenu des enveloppes, l'attribution en cas de partage et la prime du vainqueur relèvent de l'événement. La page officielle PokerStars Live consultée décrit deux phases et une activation après la bulle pour son format présenté ; ne pas étendre ce point à toute room ni à tout tournoi live.

## Couverture et pots latéraux

Pour éliminer un joueur, il faut gagner le pot contenant ses derniers jetons. Un héros plus court ne peut pas gagner la prime d'un adversaire qu'il ne peut éliminer, même s'il gagne la main contre lui. En multiway, gagner le side pot ne signifie pas nécessairement avoir éliminé le joueur all in du pot principal.

Situation pédagogique : short à 8 BB, héros à 25 BB, leader à 60 BB. Le héros peut viser la prime du short mais pas celle du leader dans cette main. S'il isole à tapis, il doit encore analyser le risque de perdre son stack contre le leader ; ajouter simplement la prime du short au pot global peut rendre le shove artificiellement attractif. Les scénarios doivent être séparés.

## Garder les unités cohérentes

Une prime est payée en monnaie, un pot est exprimé en jetons. Pour les combiner, il faut une valeur de tournoi cohérente, pas ajouter 20 euros à 20 BB. Une conversion locale de type bounty power peut aider à raisonner, mais elle dépend du stade et de la structure ; une valeur linéaire naïve devient fragile quand l'ICM est fort.

Un modèle pédagogique en unités monétaires peut être écrit directement. Supposons Ufold = 30, Uwin = 40 et Ulose = 10 pour la seule composante de tournoi, et une prime immédiatement encaissée de 5 uniquement quand le call gagne et élimine l'adversaire. Le call vaut q × (40 + 5) + (1 - q) × 10. Le seuil est 20/35 = 57,142857 %, contre 20/30 = 66,666667 % sans prime. Cette prime peut donc rendre profitable un call auparavant trop juste.

Ces valeurs sont des entrées construites pour illustrer le mécanisme. Elles ne constituent pas une équité calculée pour une main. Le modèle n'attribue aucune valeur supplémentaire à une prime future ou à la partie ajoutée sur la tête du héros ; l'intégrer demanderait un modèle cohérent des branches futures. Ne pas compter deux fois la même composante.

## PKO et changements de ranges

Un joueur couvert et primé peut recevoir davantage de calls. Ses bluffs perdent alors de la FE et certaines mains de value deviennent plus rentables. Le joueur qui couvre peut élargir certaines continuations, mais il doit toujours comparer l'équité contre la range adverse, la prime disponible et le coût monétaire de sa perte éventuelle. « Il y a une prime » ne rend pas chaque chasse profitable.

Les primes modifient aussi les squeezes et les isolations. Une relance peut empêcher d'autres joueurs de capturer la prime, mais elle peut également isoler le héros contre une range plus forte et faire disparaître des contributions favorables. L'agression doit être comparée au call, pas seulement au fold.

À la table finale, la valeur des paliers et celle des primes peuvent tirer dans des directions opposées. Le bon conseil expose les deux composantes. Une décision positive en chip EV plus prime peut encore être mauvaise une fois les risques de classement pris en compte ; inversement, une grosse prime peut compenser un risk premium dans un scénario précis.

## Mystery Bounty et valeur moyenne restante

Avant l'activation, ne pas traiter une élimination comme un paiement immédiat si le règlement ne le prévoit pas. Après activation, l'espérance d'une enveloppe dépend des primes encore disponibles et de la règle de tirage. Si dix enveloppes équiprobables restent, une de 1000 et neuf de 100, la moyenne vaut (1000 + 900)/10 = 190. Cette moyenne change dès qu'une enveloppe est retirée.

L'EV du héros n'est pas simplement 190 ajoutés au pot : il faut multiplier par la probabilité d'obtenir effectivement l'enveloppe dans chaque branche, avec couverture et élimination. Si les primes ne sont pas équiprobables ou si les règles de sélection diffèrent, la moyenne doit être adaptée. Une grosse prime déjà distribuée ne continue pas à soutenir les calls futurs.

## Exploiter sans surinterpréter

Un adversaire qui paie trop pour les primes peut être value plus cher et moins bluffé. Il faut une preuve : plusieurs calls excessifs dans des configurations comparables, pas une seule victoire contre le héros. Un joueur qui ignore complètement une prime disponible peut au contraire folder trop, mais cette tendance doit être distinguée d'une prudence correcte sous ICM.

Le retour à une référence plus équilibrée est indiqué quand les primes changent, quand l'adversaire adapte ses calls, ou quand le tournoi passe à une phase où les paliers dominent. Les hypothèses de PKO ne doivent pas contaminer un freezeout sans prime ni un Mystery avant activation.
