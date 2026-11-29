# Construire le préflop à trois joueurs

## Bouton première entrée

Le bouton possède la position postflop, mais doit traverser deux adversaires préflop. Son avantage autorise une range plus large qu'une première position de table complète ; il ne justifie pas une ouverture automatique de toutes les mains. Le bas de range perd de la valeur contre des blindes qui défendent et surrelancent bien. Les stacks derrière peuvent être différents, ce qui rend le même open vulnérable à deux tailles de reshove.

Le tableau est une charpente heuristique, non une matrice exhaustive. Les notations s et o signifient assorti et non assorti ; « + » désigne des mains au moins aussi fortes dans la catégorie mentionnée, sans prétendre classer toutes les mains par une seule force.

| **Catégorie** | **Usage de travail au bouton 15 à 30 BB** | **Sensibilité principale** |
| --- | --- | --- |
| AA KK QQ AK | Relance de value, avec plan contre shove | Paiements et tapis multiples peuvent modifier l'engagement |
| JJ TT 99 AQ AJ KQ | Ouvertures solides, réponse aux reshoves à construire | Domination et range adverse de call |
| Petites paires | Open ou shove selon profondeur et défenses | Peu de réalisation dans les mauvais pots multiway |
| As assortis | Opens fréquents comme catégorie ; certains shoves plus courts | Bloqueur utile mais pas autorisation universelle de 4-bet |
| Broadways assortis | Bonne jouabilité en position | Coût d'un 3-bet et domination par les meilleures mains |
| Connecteurs assortis | Candidats lorsque profondeur et défenses le permettent | Perdant à payer trop cher un reshove |
| Rois et dames faibles non assortis | Sélection stricte au bas de range | Faible réalisation et paires dominées |
| Déchets non assortis et déconnectés | Folds de référence prudente sans preuve d'overfold | L'exploitation peut élargir si les deux blindes abandonnent trop |

À 12 BB, une petite relance conserve des mains capables de payer un reshove et certaines mains qui peuvent abandonner ; leur proportion ne doit pas rendre le raise automatiquement profitable à attaquer. À 18 BB, les branches postflop gagnent de l'importance. À 27 BB, le 3-bet non all-in adverse devient plus plausible et doit être anticipé. Une même main peut donc changer d'action sans changer de force absolue.

## Le bouton face à des blindes très différentes

Avec une SB à 5 BB et une BB à 25 BB, ouvrir gros pour « mettre la pression au short » augmente surtout le risque contre la BB. Un minraise peut préserver l'investissement mais doit avoir un plan sur le shove de chaque joueur. Si la SB shove 5 BB et la BB paie ou surrelance, la range de continuation du bouton doit considérer les deux ranges et le pot principal. Le simple fait de couvrir le short ne donne pas un droit profitable de tout payer.

Lorsque la BB abandonne trop et la SB joue serré, élargir les steals peut être cohérent. La preuve doit porter sur leurs occasions de défense pertinentes, pas sur le nombre total de mains vues. Une BB qui fold beaucoup sur un petit échantillon de pots très ICM n'est pas nécessairement faible en chip EV à tapis égaux.

## Small blind après fold du bouton

La SB conserve le désavantage de position postflop. Contrairement au HU, elle n'est pas bouton. Compléter avec une partie large de la range peut être une stratégie cohérente grâce au faible supplément, mais doit garder assez de mains fortes pour ne pas offrir une isolation gratuite. Relancer permet de prendre l'initiative et d'extraire de la value ; cette option devient coûteuse si la BB réagit bien et joue en position.

Le plan peut distinguer les mains fortes qui profitent de raises, des mains moyennes qui apprécient un pot modeste et des mains de bas de range qui abandonnent. La protection du limp peut utiliser des premiums, des mains capables de limp-call et, à faible profondeur, de limp-shove. Aucune fréquence de répartition n'est fournie comme optimale. Face à un joueur qui shove tous les limps, renforcer la range de limp-call et retirer les limps incapables de supporter la pression peut améliorer la robustesse.

## Small blind face à un open bouton

Payer en SB donne un prix attrayant, mais laisse la BB parler et une mauvaise position pour la suite. Les calls froids doivent éviter de réunir uniquement des mains moyennes facilement dominées. Le 3-bet de value tire parti des opens larges ; ses bluffs doivent survivre à un call ou profiter d'une fold equity suffisante. À faible profondeur, le reshove peut mieux réaliser l'équité qu'un 3-bet laissant presque aucun espace.

Une simplification 3-bet ou fold peut aider à éviter de mauvais calls, mais elle ne remplace pas une stratégie complète dans tous les environnements. Si le bouton ouvre trop, la BB ne squeeze jamais et les adversaires jouent très mal postflop, certains calls retrouvent une justification. Dire pourquoi les conditions changent vaut mieux que déclarer que call SB est toujours interdit.

## Big blind face à un open

La BB ferme l'action si la SB a passé. Elle reçoit des cotes favorables et doit défendre davantage que la SB contre un petit open. Elle peut payer des mains qui ne mériteraient pas un cold call ailleurs, car un jeton est déjà investi et il n'y a plus de squeeze derrière. Cela ne signifie pas « payer any two » : la mauvaise réalisation d'équité hors de position et les paiements peuvent exclure une partie du bas.

Face à un open 2 BB du bouton et fold SB, le pot contient 3,5 BB avant le call de la BB : 2 du bouton, 0,5 de SB et 1 de BB. Il faut ajouter 1 BB pour un pot final de 4,5 BB, soit 22,22 % d'équité brute si l'on allait immédiatement à l'abattage. Ce seuil n'est pas une range de call : il n'intègre ni les mises futures ni l'ICM. Une main qui atteint ce seuil brut peut encore être un mauvais call.

## Limpers isolations et squeezes

Une isolation vise à jouer un pot favorable contre la range de limp. Une taille plus grande est justifiée si le limpeur paie trop avec des mains faibles, mais exige une range qui profite de ce supplément. Contre un limp protégé, augmenter aveuglément taille et fréquence se heurte aux limp-raises et aux bonnes réalisations adverses. Sur deux limps, l'iso doit également tenir compte des deux ranges et du faible nombre de folds simultanés parfois obtenus.

Un squeeze après open et call peut récupérer davantage d'argent mort, mais la range de call n'est pas nécessairement faible. À 20 BB, le tapis restant après un squeeze non all-in peut être presque engagé ; la décision doit être construite dès le préflop. À 60 BB, le squeeze crée un SPR différent et exige de sélectionner les mains qui supportent une défense. Le mot « pression » ne suffit pas à justifier un risque élevé.

## Choisir entre deux actions plausibles

Une main comme A5s peut être candidate à relance, limp en duel ou shove selon profondeur et contexte. Le bloqueur As réduit certaines combinaisons fortes adverses et le caractère assorti aide la réalisation. Mais le shove peut perdre plus qu'un limp contre un joueur qui paie trop avec de meilleurs As. À l'inverse, un adversaire qui fold trop aux shoves et punit bien les petits pots rend le shove plus attractif. Si les données ne départagent pas, annoncer une préférence heuristique et donner la condition d'inversion ; ne pas attribuer des fréquences à la main pour décorer la réponse.
