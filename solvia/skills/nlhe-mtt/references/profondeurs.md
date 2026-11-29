# Les profondeurs de 1 à plus de 300 BB

## Lire le tapis comme une contrainte de branches futures

Les catégories ci dessous décrivent des transitions, pas des frontières mathématiques. Un tapis de 18 BB n'est pas mécaniquement un tapis de 15 BB ; un ante, un open adverse ou une prime importante peut déplacer le meilleur choix. Pour chaque action, mesurer le stack restant et le pot qui existera si elle est suivie. Le SPR est le tapis effectif restant divisé par le pot au début de la street ; en multiway, préciser à quel adversaire il se rapporte.

Les tailles proposées sont des points de départ heuristiques en BB totales, en pot non ouvert et sans contraintes ICM extrêmes. Elles ne sont ni des fréquences exactes ni des charts de push/fold. Les ranges finales dépendent aussi des joueurs restant à parler et de ceux qui peuvent reshove.

| **Effectif** | **Préflop et familles prioritaires** | **Taille et fold equity** | **Conséquence postflop** |
| --- | --- | --- | --- |
| 1 à 5 BB | Choisir des engagements à forte réalisation immédiate ; mains à cartes hautes, paires et As gagnent souvent en intérêt relatif | Shove souvent candidat ; la FE chute quand les blindes reçoivent une très bonne cote | SPR quasi nul ; distinguer pot principal, portions non contestées et éventuel side pot |
| 5 à 10 BB | Open shove, raise court et limp SB selon contexte ; les mains spéculatives ne peuvent compter sur de grosses implied odds | Le montant gagné sans showdown représente une part majeure du tapis | Beaucoup de flops terminent la décision ; aucune règle ne force à payer une action multiway très forte |
| 10 à 15 BB | Combiner raise/call, raise/fold, shove et jeu de SB ; préparer la réponse au reshove | 2 BB est un candidat d'open, pas un automatisme ; shove enlève les branches postflop | Pot simple encore jouable ; une petite mise peut laisser un shove turn |
| 15 à 20 BB | Des opens non all in restent importants ; reshoves conditionnés par open, joueurs derrière et couverture | Une relance non all in trop grosse réduit la place du fold ultérieur | SPR bas après 3 bet ; top paires solides valent plus que spéculation dominée |
| 20 à 30 BB | Open petits, défenses en position, 3 bet shove et 3 bet non all in coexistent | Environ 2 à 2,3 BB pour examiner un open ; calibrer le 3 bet avec sa réponse au shove | 27 BB permet des plans de deux ou trois streets que 12 BB ne permet pas |
| 30 à 40 BB | Plus de calls et 3 bets non all in ; suited broadways robustes | 2 à 2,5 BB selon table ; relance hors position souvent plus forte | Plusieurs décisions après flop ; surveiller le SPR créé par le 3 bet |
| 40 à 60 BB | Les ranges peuvent réaliser davantage ; développer flats en position et jeu de blindes | L'open petit garde de la maniabilité ; les 4 bets demandent un plan | À 45 BB, pot control et choix turn redeviennent centraux |
| 60 à 100 BB | Position, domination et structure des ranges prennent du poids | Le 3 bet peut être polarisé ou linéaire selon la défense ; éviter les bluffs sans jouabilité | Trois streets possibles ; top paire ne justifie pas tout le stack |
| 100 à 150 BB | Ajouter sélectivement des mains à potentiel de nuts ; ne pas élargir les offsuit dominées par simple profondeur | Taille préflop dépend du risque d'entrer multiway et du profil | À 120 BB, les reverse implied odds deviennent coûteuses |
| 150 à 200 BB | Importance des paires et mains assorties dans les bons prix et positions | Un gros 4 bet peut laisser un SPR encore significatif | La force relative de couleur non max et de quinte basse doit être réévaluée |
| 200 à 300 BB | Discipline de position, sélection des confrontations entre gros tapis | Les montants absolus d'overbet peuvent menacer une survie que le petit pot ne justifie pas | Les ranges de très gros pots se concentrent ; prévoir les cartes qui renversent les nuts |
| Plus de 300 BB | Aucun tableau standard universel ; raisonner depuis les ranges et les branches autorisées | Ne pas copier un chart 100 BB ; annonce explicite des limites de la référence | Très forte dépendance aux nuts, bloqueurs, position et taille finale du pot |

## De 1 à 5 BB

À 1 BB, poster la blinde peut déjà engager tout le tapis. Il reste néanmoins des décisions : entrer UTG ou attendre, compléter une fraction, choisir une occasion avant la blinde, et tenir compte de tickets ou de primes. « Aucun fold possible » serait faux tant que le joueur peut choisir de ne pas investir. La survie d'un satellite peut même donner de la valeur à un reste minuscule si un autre joueur sera éliminé très prochainement ; cela demande des faits, pas une espérance vague.

À 4 BB, un shove n'impose pas une lourde menace à la BB : elle a déjà payé une partie du prix. Les mains capables de gagner un showdown ont donc davantage de poids que des bloqueurs isolés utilisés pour un bluff de 25 BB. Après un call multiway, surveiller la possibilité qu'un joueur attaque un pot latéral ; le héros all in ne peut pas gagner la partie du pot qu'il n'a pas couverte.

## De 5 à 10 BB

Un gain de 2,5 BB peut représenter plus du quart du tapis. L'importance de la fold equity n'autorise pourtant pas tout shove : la range de call et les joueurs derrière changent le risque. Une main offsuit faible avec un seul bloqueur peut mal se défendre quand elle est payée. Une petite paire conserve une équité brute mais peut rencontrer beaucoup de mains qui la dominent ou des overcards.

En SB contre BB, le limp reste une option réelle dans certains arbres ; face à un joueur qui relance toujours all in, une stratégie de limp doit prévoir ses calls et ses folds. Si le modèle de référence n'inclut que shove/fold, ne pas le présenter comme la solution de l'arbre complet. En MTT 9 max UTG, les nombreuses ranges derrière empêchent de copier le duel de blindes.

## De 10 à 15 BB

À 12 BB, min raise/fold peut perdre trop souvent si les adversaires reshove correctement ; cela ne le rend pas toujours mauvais. La question est de savoir quelles mains profitent de l'ouverture petite, lesquelles peuvent payer et lesquelles préfèrent prendre la FE du shove. Les premiums peuvent parfois induire une relance ; les mains intermédiaires souffrent davantage de devoir ouvrir puis abandonner. L'ICM peut modifier ces relations.

Postflop, le faible tapis restant facilite la réalisation des bonnes top paires, mais une relance multiway sur une texture défavorable demeure un signal fort. Ne pas confondre « peu de jetons derrière » et « obligation stratégique de payer ». Les jetons déjà investis ne doivent pas transformer un call négatif en call positif.

## De 15 à 20 BB

À 18 BB, la possibilité de reshove contre un open trop large a une valeur substantielle. Elle doit inclure la range qui paie : un ouvreur UTG serré peut rendre une main séduisante comme A5s mauvaise à shove. La paire moyenne et les broadways forts n'ont pas les mêmes besoins : la première cherche souvent à éviter plusieurs cartes hautes, les seconds peuvent dominer les calls d'un adversaire trop large.

Construire l'open autour de petites tailles et d'un plan contre chaque tapis derrière. Ne pas traiter tous les 3 bets comme des invitations à 4 bet bluff : un 3 bet non all in à cette profondeur peut être extrêmement engagé. Le flop d'un pot 3 bet possède souvent un SPR si faible que le plan doit être défini préflop.

## De 20 à 30 BB

À 27 BB, il devient possible de call un open en position avec une main adaptée, de défendre BB sans tout engager, et de relancer petit avec une range structurée. Le shove reste candidat pour certaines mains et configurations, mais son coût est supérieur à celui d'un shove 12 BB pour un pot initial similaire. L'exigence de fold equity augmente quand le risque augmente plus vite que le pot à voler.

Une ouverture à 2,2 BB suivie par BB crée, sans ante ni SB pour simplifier, un pot de 4,4 BB et un stack restant de 24,8 BB : SPR environ 5,64. Avec 12 BB et le même open, SPR environ 2,23. Ajouter antes et SB diminue ces valeurs ; cela explique concrètement pourquoi les plans ne sont pas interchangeables.

## De 30 à 40 BB

Le joueur peut engager une part significative préflop sans être automatiquement all in au flop. Les petites paires en call ont besoin de conditions réalistes : prix, positions, risque de squeeze, possibilité de gagner d'autres pots que les sets, et paiement adverse lorsqu'un set touche. Une règle universelle du type « toujours call si vingt fois derrière » masque ces variables.

Les 3 bets hors position cherchent souvent à diminuer l'avantage de réalisation du caller par un pot plus gros et une range plus forte. Mais un gros sizing qui ne fait jamais fold le joueur récréatif doit être soutenu par plus de value, pas par davantage de bluffs automatiques.

## De 40 à 60 BB

À 45 BB, un mauvais barrel turn peut coûter plus que le seul préflop. Choisir quelles top paires misent deux streets, lesquelles checkent une street et quels tirages continuent dépend de l'évolution des ranges. La possibilité de bet/fold subsiste sur de nombreuses lignes ; annoncer le plan à l'avance réduit les engagements impulsifs.

La différence entre pot simple et pot 3 bet devient cruciale. Pour 45 BB, un pot simple à 5 BB laisse près de 9 de SPR, alors qu'un pot 3 bet à 18 BB peut n'en laisser qu'environ 2. Les chiffres exacts demandent les contributions réelles. Un conseil basé sur le stack seul est incomplet.

## De 60 à 100 BB

Les mains fortes d'une paire ne dominent plus systématiquement les gros pots. Il faut préserver des mains capables de check call, des tirages qui peuvent bluff et des mains très fortes dans les checks. La position permet de choisir la taille finale ; hors position, les reverse implied odds des broadways offsuit faibles deviennent particulièrement visibles.

L'approche professionnelle conserve une séparation entre agressivité rentable et volonté de protéger à tout prix. Miser gros une paire vulnérable peut faire fold seulement les mains qu'elle battait et recevoir l'action des meilleures. Le contrôle de pot sert alors à continuer contre une range plus faible.

## De 100 à 150 BB

À 120 BB, call une main assortie dominée pour « toucher couleur » peut perdre beaucoup quand la couleur supérieure est possible. Le potentiel de nuts et les bloqueurs gagnent en intérêt ; la simple augmentation de profondeur n'élargit pas toute la range. La présence de shorts à 15 BB derrière peut conserver une contrainte de reshove dans une confrontation par ailleurs profonde.

Les 4 bets doivent intégrer les calls et les 5 bets possibles. Un 4 bet bluff choisi seulement parce qu'il bloque AA peut être fragile si sa jouabilité est mauvaise et si le profil adverse 3 bet très peu. La profondeur rend les erreurs de construction de range plus longues et plus coûteuses.

## De 150 à 200 BB

Les pots à fortes implied odds demandent de gagner suffisamment lorsque la main touche, sans se faire dominer. Une petite paire peut parfois prendre un pot sur une texture favorable, mais un set n'est plus une garantie de stack off profitable sur chaque runout. Penser en force relative et en éventails de nuts plutôt qu'en nom de combinaison.

Un tournoi reste un tournoi : les deux plus gros stacks d'une table finale peuvent avoir 170 BB, mais l'ICM rend leur collision différente d'un pot de cash game de même profondeur. Le modèle monétaire et la couverture restent nécessaires, même quand la technique postflop ressemble au jeu deep.

## De 200 à 300 BB et au delà

Les arbres deviennent très sensibles aux tailles disponibles. Une référence résolue à 100 BB ne dit pas combien de fois un joueur doit overbet 250 BB river. L'IA doit conserver ses principes de range et annoncer cette limite. Les bluffs profonds exigent de la crédibilité sur plusieurs streets, des bloqueurs pertinents et une cible de fold plausible ; un bloqueur seul ne finance pas la mise.

En pratique, garder les gros pots pour les mains qui supportent l'agression et pour les bluffs présentant une bonne logique de range. Réduire l'exposition des mains dominées hors position. Ne pas prétendre qu'un tapis très profond oblige à jouer chaque connecteur assorti. Le coût d'une erreur peut largement dépasser le petit avantage de réalisation imaginé au préflop.
