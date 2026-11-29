Stratégie professionnelle des tournois No Limit Holdem

Édition française du 29 octobre 2026

Ce manuel développe un raisonnement par format, profondeur, position et information adverse. Chaque recommandation doit conserver ses hypothèses et distinguer un résultat mathématique démontré, une référence théorique et une heuristique de jeu.

Les cas construits servent à apprendre à décider. Ils ne constituent ni des historiques de parties authentifiés ni des sorties de solveur. Les règles commerciales citées correspondent aux pages officielles consultées et au territoire indiqué.

# Parcours de lecture

1. Fondamentaux du raisonnement professionnel en tournoi

2. Adapter la stratégie à la structure du tournoi

3. Les profondeurs de 1 à plus de 300 BB

4. Construire les décisions préflop

5. Références de ranges et choix des familles de mains

6. Le flop et la structure des ranges

7. La turn et la préparation de la river

8. Décider à la river

9. Tailles de mise et calculs de décision

10. ICM risk premium et tables finales

11. KO PKO et Mystery Bounty

12. Satellites et objectifs de qualification

13. Le heads up de fin de tournoi

14. Lire les adversaires sans inventer leur stratégie

15. Dévier de la référence avec une raison vérifiable

16. Mains commentées et comparaison des décisions

17. Exercices et réponses argumentées

18. Sources et portée des connaissances

# Fondamentaux du raisonnement professionnel en tournoi

## Objet et progression

Ce manuel enseigne à transformer une description de main en décision argumentée. Il s'adresse à un joueur avancé ou à une IA de conseil : connaître les combinaisons ne suffit plus ; il faut préciser ce qui rend un call, un fold ou une relance préférable dans la situation décrite. La progression part de la comptabilité du pot et des ranges, introduit les profondeurs, développe le jeu par street, puis ajoute la valeur monétaire des stacks et les structures particulières.

Trois étiquettes doivent rester visibles dans le raisonnement. Un **résultat mathématique sous hypothèses** découle d'une formule et de données annoncées. Un **principe théorique documenté** décrit un mécanisme établi, sans donner automatiquement la solution exacte d'une main. Une **heuristique professionnelle** simplifie une décision pour la rendre applicable. Une **adaptation exploitante** s'appuie sur une tendance adverse identifiable. Le fait qu'une ligne soit plausible ne la transforme pas en solution GTO.

## Définir ce que l'on maximise

La chip EV mesure l'espérance de jetons. L'EV monétaire mesure l'espérance des gains du tournoi à partir des résultats possibles. Les deux peuvent diverger quand élimination, paliers ou tickets donnent une valeur non linéaire aux jetons. L'ICM est un modèle de conversion des stacks et paiements en espérance de gains ; il ne contient pas à lui seul toutes les dynamiques futures. Dans un PKO, les primes déjà gagnées et la possibilité d'en gagner d'autres doivent aussi entrer dans le bon bilan.

Pour conseiller une décision isolée, les frais d'inscription déjà payés sont un coût passé. Ils restent indispensables à l'étude de la rentabilité globale, du choix d'un événement ou d'un re entry. Dire qu'un call est positif en jetons ne prouve donc ni qu'il est positif en EV de tournoi, ni que le tournoi est rentable après frais. Ne jamais mélanger ces trois niveaux.

## Informations indispensables d'une main

Décrire les stacks au début de la main, puis soustraire chaque engagement. Un héros à 27 BB contre deux adversaires à 12 et 60 BB ne joue pas une unique profondeur : la confrontation avec le short peut produire un pot principal et le duel avec le leader un pot latéral. La couverture pour les primes est également différente. Le tapis moyen du tournoi ne remplace aucun de ces effectifs.

Relever le nombre de joueurs ayant reçu des cartes et l'ordre d'action réel. En 6 max, UTG est aussi LJ dans une nomenclature courante ; en 9 max, UTG est beaucoup plus éloigné du bouton. Écrire les sièges et non seulement une étiquette ambiguë. En heads up, le bouton poste la petite blinde et agit en premier préflop, puis en dernier après le flop. Après une élimination, vérifier que la main suivante suit bien la nouvelle rotation.

Le pot doit inclure blindes, antes et contributions, sans ajouter deux fois les montants déjà postés. Une mise annoncée « 4 » peut être un total ou un incrément ; le conseil doit clarifier cette ambiguïté avant de calculer. Les antes individuels et le big blind ante créent des coûts de rotation différents quand les tables deviennent courtes. La règle de priorité des paiements pour un joueur qui ne couvre pas blinde et ante est celle de l'événement.

## Ranges et décisions conditionnelles

Une range est un ensemble de mains avec des poids possibles. Elle doit expliquer l'action observée : une range d'open n'est pas une range de call d'un shove et une range de bet flop n'est pas sa partie qui mise trois streets. Les bloqueurs déplacent le nombre de combinaisons, mais la probabilité qu'un joueur choisisse une action peut peser davantage que cet effet combinatoire.

Commencer par les mains fortes compatibles, ajouter les mains intermédiaires et les bluffs plausibles, puis examiner les mains qui auraient pris une autre ligne. Pour un call river, comparer la proportion de bluffs parmi les mains qui misent effectivement ; ne pas comparer sa paire à toute la range préflop. Face à une relance de joueur passif, la mise à jour peut être beaucoup plus forte que face à un joueur agressif, à condition que le profil soit observé.

Un conseil utile peut être conditionnel : « si l'adversaire shove les petits As assortis et des broadways, le call se défend mieux ; s'il ne shove que ses fortes paires et AK, le fold devient préférable ». Cette formulation identifie la variable stratégique au lieu d'inventer une statistique. Sans équité calculée pour ces ranges, ne pas ajouter de pourcentages précis.

## Position et réalisation d'équité

L'équité brute mesure la part moyenne du pot à l'abattage si les cartes restantes sont distribuées. La réalisation d'équité dépend des mises futures : une main dominée hors position peut abandonner sa part, tandis qu'un tirage en position gagne parfois sans toucher. La cote immédiate n'est donc pas une autorisation universelle de défendre.

Les pots multiway amplifient ce problème. La probabilité qu'un adversaire possède une main forte augmente avec le nombre de joueurs ; les bluffs doivent faire coucher plusieurs ranges ; les mains capables de faire les nuts gagnent en intérêt. Une top paire faible peut conserver de la showdown value tout en cessant d'être une main de trois mises pour value.

## Méthode de comparaison

Avant de choisir, définir deux ou trois candidats réalistes et ce que chacun accomplit. Un bet peut faire payer moins bien, faire coucher mieux, empêcher une carte gratuite, ou construire un pot pour une range polarisée. Il n'a pas besoin d'accomplir toutes ces choses. Un check protège des mains moyennes et peut garder les bluffs adverses ; il ne signifie pas toujours abandonner.

Enfin, faire un audit de contradiction. Une mise de protection doit viser des mains ayant de l'équité et pouvant fold ; une mise de value doit recevoir des calls moins bons ; un bluff doit identifier les meilleures mains qui se couchent. Si l'explication ne nomme aucune cible, elle doit être revue. Les chapitres suivants rendent cette méthode concrète selon profondeur, street et structure.

# Adapter la stratégie à la structure du tournoi

## Les dimensions qui se combinent

Un tournoi peut être à la fois 6 max, turbo, re entry, PKO et multi day. Ces étiquettes décrivent des dimensions différentes : nombre de sièges, vitesse, possibilité de retour, distribution des récompenses et calendrier. Identifier chaque dimension évite de traiter une catégorie commerciale comme une stratégie unique.

Les types d'événements cités sont documentés par les règles et présentations officielles PokerStars consultées le 29 octobre 2026. Leur disponibilité dépend du marché et du lobby. Les conséquences stratégiques ci dessous sont des analyses de structure ; elles ne prouvent pas la présence d'un événement précis sur un compte français.

## Freezeout

L'élimination termine la participation. Cela ne signifie pas qu'il faut refuser un risque positif : l'objectif reste l'EV des gains. La discipline consiste à distinguer une prise de risque soutenue par la range et le modèle monétaire d'une recherche de survie sans calcul. En début de tournoi, les pots profonds méritent un plan sur plusieurs streets ; près de la fin, les paliers peuvent devenir dominants.

## Re entry

Une élimination peut permettre une nouvelle inscription pendant la période prévue. La nouvelle entrée a un coût réel et éventuellement des frais. L'existence de ce droit ne rend pas un mauvais call profitable. Pour la main présente, raisonner sur l'EV du stack et des primes ; pour le choix de revenir, comparer le coût total et l'espérance de la nouvelle entrée.

Si la possibilité de retour influence l'objectif global, elle doit être intégrée explicitement, pas utilisée comme excuse pour ignorer les paliers. Les stacks et le nombre d'entrées peuvent changer pendant la période d'inscription tardive. Une estimation d'ICM basée sur un field figé est alors une approximation à annoncer.

## Rebuy et add on

Un rebuy peut ajouter des jetons selon des conditions précises ; un add on peut être disponible à une pause, parfois avec un rapport jetons/prix différent. Identifier la période, le montant et la limite. Il faut distinguer jetons achetables et jetons gagnés, sans supposer que l'achat est automatiquement rentable.

L'approche de l'add on peut modifier les stacks futurs et le coût d'une élimination, mais les mains doivent encore être jouées selon leurs branches réelles. Un gros tapis ne bénéficie pas forcément d'un avantage linéaire si les autres peuvent acheter beaucoup de jetons à bon prix. Le calcul de participation doit inclure ces dépenses possibles.

## Deepstack

Le nom commercial ne fixe pas l'effectif d'une main. Un tournoi deepstack peut produire un duel à 12 BB contre un short. Quand les deux joueurs sont réellement profonds, la position, les nuts et les reverse implied odds deviennent centrales. Une paire ne gagne pas le droit de jouer 200 BB parce que le tournoi est encore tôt.

## Turbo et hyper turbo

Des niveaux plus courts augmentent la fréquence des décisions à faible profondeur et l'urgence des blindes futures. Ils ne changent pas la cote mathématique d'une main donnée. La vitesse réduit le temps disponible pour attendre une meilleure occasion, mais ne transforme pas un shove négatif contre une range donnée en choix correct sans autre raison.

Préparer les branches courtes, les défenses de blindes et les reshoves devient prioritaire. Il reste néanmoins du postflop à 10, 15 ou 20 BB. Réduire tout hyper turbo au push/fold laisse de l'EV potentielle et confond un arbre simplifié avec le jeu complet.

## KO PKO et Mystery Bounty

Lire le chapitre spécialisé. Les primes changent la récompense d'une élimination et les ranges adverses. Il faut connaître couverture, part immédiatement versée, prime progressive, activation Mystery et règles de pot. Une énorme prime du leader inaccessible au héros ne doit pas améliorer artificiellement son call.

## Shootout

Dans un shootout ordinaire, progresser exige de gagner sa table ou d'atteindre la condition prévue pour le tour. Les paiements intermédiaires et reports de stack doivent être identifiés. Le jeu passe progressivement de table pleine à short handed puis heads up ; conserver une range UTG 9 max quand il reste trois joueurs serait une erreur majeure.

Un all in shootout automatique constitue une autre catégorie, sans décisions de jeu une fois lancé selon le produit officiel décrit. Le présent skill ne doit pas inventer un avantage stratégique dans une séquence où l'opérateur impose les all in.

## Tables 6 max 8 max et 9 max

Le nombre de joueurs modifie les positions et la fréquence des blindes. Les ranges de début de parole doivent être plus fortes lorsque davantage de joueurs restent à agir. Quand une table se dégarnit, les étiquettes ne suffisent plus : compter les ranges derrière. Les antes individuels diminuent avec le nombre de sièges occupés, alors qu'un big blind ante peut conserver son montant selon le règlement.

Le transfert entre formats est donc un travail de structure : ordre d'action, coût de rotation, ranges et joueurs de reshove. Une charte 6 max ne devient pas une charte 9 max en ajoutant trois folds au début sans examiner la sélection des mains restantes.

## Heads up et multi day

Le heads up final exige la mécanique particulière des blindes et des ranges larges ; voir le chapitre dédié. Une structure multi day conserve les mêmes principes de décision, mais la fermeture d'une journée, les niveaux reportés et les règles de re entry ou de cumulation de stacks peuvent compter. Ne pas supposer qu'il faut absolument finir la journée : l'objectif économique dépend des gains et des règles, pas du confort d'avoir un sac de jetons.

La fatigue et le temps disponible peuvent affecter l'exécution, mais ne doivent pas servir à inventer une supériorité mathématique d'une ligne. Pour les variantes en ligne à pauses, phases ou tables rapides, vérifier ce qui change réellement : composition de table, temps de réflexion, information adverse et structure des récompenses. Les mécanismes stratégiques restent séparés des noms commerciaux.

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

# Construire les décisions préflop

## Partir de la position réelle

En 9 max, UTG agit avec huit ranges derrière ; en 8 max, sept ; en 6 max, cinq. L'élargissement progressif vers le bouton découle de la probabilité qu'un adversaire possède une main forte et de l'avantage de position après le flop. Il ne faut pas ajouter mécaniquement une quantité fixe de mains par siège. Les stacks de reshove, la pression ICM et les défenses réelles modifient la progression.

En début de parole, commencer par une range plus robuste : paires, As forts et broadways assortis qui ne dépendent pas exclusivement du vol. Au CO et au BTN, davantage de mains peuvent profiter de la FE et de la position. En SB, le duel restant permet de jouer plus de mains mais impose le désavantage postflop ; une stratégie de limp peut accompagner les raises, spécialement quand le tapis ne permet pas plusieurs grosses relances.

Les antes augmentent la récompense immédiate du vol et améliorent parfois le prix de défense. Cela peut élargir à la fois l'agression et la continuation ; leur présence ne prouve pas à elle seule que tous les opens doivent être plus larges. Sous ICM, un caller peut devoir rester serré malgré une bonne cote en jetons.

## Choisir entre open petit et shove

Une petite ouverture conserve les mains adverses faibles et risque moins pour le vol. Elle laisse aussi une opportunité de reshove. Un shove réalise immédiatement sa FE mais risque davantage et élimine les gains d'un postflop favorable. Une main ne préfère pas automatiquement shove parce qu'elle craint un flop.

À 12 BB au bouton, les deux options doivent être examinées pour des catégories différentes ; à 18 BB, les branches raise/call et raise/fold gagnent de la place ; à 27 BB, un shove pour gagner un petit pot demande une justification plus forte. Les exceptions peuvent venir d'un adversaire trop passif, d'un risk premium élevé chez les blindes couvertes, d'une prime ou d'une structure de satellite. La taille du stack n'est donc que la première variable.

Avant d'open, annoncer les réponses face au short qui shove, au leader qui 3 bet et au joueur récréatif qui call. Si la main doit fold contre chaque réaction fréquente et réalise mal son équité quand elle est payée, l'open peut être trop ambitieux. Une stratégie d'ouverture doit supporter les branches réalistes, pas seulement celle où tout le monde fold.

## Répondre à un open

Un call peut conserver des mains dominées chez l'ouvreur et éviter de s'isoler contre une range trop forte. Il exige une position et une réalisation suffisantes, tout en tenant compte du risque de squeeze. Un 3 bet peut gagner sans flop, créer un pot de value ou priver d'équité ; son intérêt baisse si les seules mains qui continuent dominent largement la nôtre.

Face à un open tôt, privilégier des continuations plus fortes et moins dominées. Face à un open tardif, les ranges plus larges permettent de défendre davantage, mais le profil réel prime. Un joueur qui ouvre très peu au bouton ne doit pas être traité comme un régulier ouvrant large uniquement parce qu'il est au bouton.

En BB, le prix direct est souvent attractif ; il faut cependant compter seulement le complément à payer et intégrer le désavantage de position. Les suited mains à connexions peuvent réaliser mieux que des offsuit déconnectées de même équité brute. À très faible SPR, les cartes hautes et la domination de top paire prennent davantage d'importance. Sous ICM, la conversion en EV de tournoi peut encore changer l'ordre.

## 3 bet linéaire, polarisé et reshove

Une construction linéaire sélectionne des mains fortes et les meilleures mains suivantes ; elle convient souvent à une cible qui call trop et 4 bet peu. Une construction polarisée sépare les mains de value des bluffs et conserve certaines mains intermédiaires en call ; elle suppose une vraie possibilité de faire fold et une capacité à supporter les réponses. Ces mots décrivent une structure, pas une autorisation de surbluffer.

Le reshove doit être comparé à fold et à call. Les bloqueurs de grosses mains sont utiles, mais l'équité contre la range de call et les joueurs derrière comptent aussi. À 18 BB contre un open UTG de joueur serré, un As assorti faible peut rester un fold malgré le bloqueur. Contre un steal excessif du CO, une paire moyenne ou un broadway fort peut avoir beaucoup plus d'intérêt.

Un short all in suivi d'un call crée une décision d'isolation différente d'un open normal : l'ouvreur ne peut plus fold la portion principale, et le caller peut être fort ou piégé. Compter séparément l'équité dans le pot principal et celle dans un éventuel pot latéral. Une prime n'est disponible que si le héros couvre le joueur primé et gagne le pot qui l'élimine selon le règlement applicable.

## 4 bet et engagement

À 20 à 30 BB, un 4 bet non all in peut engager une grande part du tapis et rendre le bluff peu flexible. À 100 BB et plus, la branche de call du 4 bet et le jeu postflop retrouvent de l'importance. La taille ne doit pas être copiée d'un autre effectif sans reconstituer le SPR.

Avec une premium, comparer la value perdue en faisant fold les mains faibles et le risque de laisser plusieurs adversaires entrer. Slowplay n'est pas synonyme de sophistication ; il est préférable seulement quand les gains conservés dépassent les pertes de protection et de construction du pot. Face à un joueur qui call n'importe quelle taille avec moins bien, une relance plus grosse peut devenir la meilleure exploitation.

## Les erreurs qui précèdent le flop

La première est de défendre une main parce qu'elle figure dans un chart prévu pour une autre taille, un autre ante ou une autre position. La deuxième est d'utiliser une range d'open comme range de call d'un shove. La troisième est d'inventer une fréquence mixte pour masquer une décision incertaine. Enfin, « être engagé » ne remplace pas le calcul : les jetons déjà mis sont perdus pour le choix présent, mais ils influencent le pot et donc la cote réelle.

La bonne sortie de l'analyse est une catégorie et un plan : quelles mains ouvrent, lesquelles supportent une relance, lesquelles préfèrent call, quelles mains bluffent et pourquoi. Les tableaux du chapitre suivant servent de repères de construction, sans revendiquer une optimisation exacte.

# Références de ranges et choix des familles de mains

## Ce que les tableaux signifient

Les catégories ci dessous sont des heuristiques qualitatives de travail en chip EV, pas des ranges complètes ni des fréquences GTO. Elles n'autorisent pas à dire qu'une main précise doit être jouée à une fréquence donnée. Une solution documentée ne devient applicable qu'après correspondance de format, nombre de joueurs, positions, stacks de tous les intervenants, antes, tailles et actions disponibles.

Notation : s signifie assorti, o dépareillé, + inclut les mains plus fortes de la même famille. Une expression comme AJs+ désigne AJs, AQs et AKs ; elle n'inclut pas AJo. Les paires ont six combinaisons avant bloqueurs, les mains assorties quatre et les dépareillées douze. Ce comptage exact ne fixe pas les poids stratégiques.

## Noyaux et extensions conditionnelles

| **Situation** | **Familles robustes à examiner en premier** | **Extensions possibles** | **Raisons de retirer des mains** |
| --- | --- | --- | --- |
| UTG 9 max avec 40 à 60 BB | Fortes paires, As forts, broadways assortis | Paires intermédiaires, certaines mains assorties connectées | Nombreux joueurs derrière, 3 bets fréquents, ICM défavorable |
| LJ UTG 6 max avec 40 à 60 BB | Même logique avec moins de ranges derrière | Plus de paires et mains assorties jouables | Blinds agressives, gros tapis couvrant, faiblesse de réalisation |
| HJ ou CO avec 20 à 30 BB | Mains soutenant open petit et réactions aux reshoves | As assortis et broadways selon joueurs derrière | Short qui reshove largement, prime attirant les calls |
| BTN avec 20 à 30 BB | Paires, cartes hautes et mains assorties selon défenses | Steals avec jouabilité et bloqueurs | BB très collante et SB agressive, couverture ICM défavorable |
| SB non ouverte avec 10 à 20 BB | Mains de limp, raise et shove selon réponse BB | Mains faibles seulement si branche rentable identifiée | BB qui isole bien, faible FE, enjeu de tournoi important |
| BB contre petit open tardif avec 20 à 40 BB | Mains ayant prix et réalisation acceptables | Assorties connectées et cartes hautes adaptées | Open réellement serré, multiway, ICM ; BB ferme normalement l'action préflop |
| 3 bet contre caller trop large | Premiums et bonnes mains qui dominent ses calls | Value plus fine si preuves suffisantes | Pas de bluffs automatiques contre une range qui ne fold pas |
| 3 bet contre joueur qui fold trop | Value et bluffs ayant bloqueurs/jouabilité | Extensions mesurées selon la taille et la position | Faible échantillon, adversaire qui s'adapte, joueurs derrière |

## Exemples de noyaux concrets

Ces exemples rendent les familles lisibles. Ils supposent 30 à 60 BB, antes ordinaires, pot non ouvert, aucune prime et pas de forte contrainte ICM identifiée. Ce sont des **noyaux et extensions de travail**, pas des ranges complètes certifiées. « Noyau » signifie commencer l'analyse par ces mains robustes ; il n'autorise pas à payer automatiquement un shove avec chacune.

| **Position** | **Exemples de noyau pour un open petit** | **Exemples de mains à examiner ensuite** | **Filtre décisif** |
| --- | --- | --- | --- |
| UTG 9 max | 99+, AJs+, AQo+, KQs | 77 à 88, ATs, AJo, KJs, QJs, JTs | Huit joueurs derrière et risques de domination |
| UTG LJ 6 max | 88+, ATs+, AJo+, KJs+, KQo, QJs | 55 à 77, A5s, A9s, QTs, JTs, T9s | Moins de ranges derrière mais mêmes contraintes de réaction |
| CO | 66+, A9s+, ATo+, KTs+, KJo+, QTs+, JTs | Petites paires, As assortis plus faibles, QJo, T9s, 98s | BTN et blindes, surtout leurs stacks de reshove |
| BTN | 55+, A8s+, ATo+, KTs+, KTo+, QTs+, QJo, JTs | Petites paires, autres As, K9s, Q9s, J9s, T9s, 87s | Degré de défense des blindes et réalisation postflop |
| SB contre BB | AA à JJ et AK pour construire la value ; nombreuses autres mains nécessitent une branche limp ou raise | A5s, KTo, Q9s, 76s comme mains de choix entre branches | Réaction de BB aux limps, raises et shoves ; pas de chart BTN transposée |
| BB contre BTN 2 BB | QQ à TT, AQ, AJs, KQs sont des continuations robustes à répartir entre call et relance | 76s, T8s, K9o, QTo et petites paires selon prix et profil | BB a déjà investi 1 BB ; sa range de call n'est pas sa range de 3 bet |

Les mains absentes ne sont pas déclarées folds. Les petites paires et faibles As peuvent appartenir à des ranges d'open adaptées ; le tableau choisit des exemples pour raisonner sans fabriquer une frontière exacte. Les catégories doivent être resserrées ou redistribuées quand le tapis baisse, quand l'ICM augmente, ou quand les actions adverses filtrent leur range.

Pour un **call**, 88 en position contre un open de 2 BB à 45 BB peut profiter de sa jouabilité et du prix ; en SB avec un joueur de squeeze agressif en BB, la même main doit envisager un autre plan. Pour un **3 bet**, AQs contre un CO qui ouvre et call trop peut entrer dans une construction linéaire de value ; contre UTG 9 max très serré, le call ou une ligne plus prudente mérite examen. Pour un **4 bet**, QQ à 45 BB contre un 3 bet large peut chercher la value, mais contre un joueur dont les seuls 3 bets observés sont KK et AA, le même engagement n'est pas justifié par la force absolue.

Pour un **shove**, A5s à 18 BB contre un steal excessif de BTN peut profiter de la FE et de ses bloqueurs, sans être un shove automatique contre UTG serré. Pour un **fold**, KTo face à un open UTG 9 max et un 3 bet avant le héros souffre souvent de domination et constitue un candidat naturel au fold. Ces exemples donnent une préférence conditionnelle, pas une équité ni une fréquence inventée.

## Hiérarchie relative des mains

AK et AQ combinent domination et blocage de mains fortes, mais AQ contre une range de stack off UTG très forte peut être dominée. Une petite paire possède souvent une équité brute correcte en duel all in ; elle peut mal réaliser son équité dans un pot profond hors position. Un connecteur assorti gagne en potentiel de nuts avec de la profondeur et de la position, mais sa valeur baisse quand il n'existe plus assez de mises futures pour rentabiliser ses tirages.

Un As assorti faible a un bloqueur utile et peut faire couleur max. Cela en fait un candidat possible de certaines branches agressives ; cela ne signifie pas qu'il faut toujours le 3 bet. Contre une range qui 4 bet seulement en value et call peu, le plan diffère de celui contre une range qui call beaucoup. Sous ICM, même un bluff contenant de bons bloqueurs peut risquer trop d'EV monétaire.

Les broadways offsuit produisent souvent une top paire, mais rencontrent de la domination et réalisent moins bien dans les gros pots profonds. Un joueur doit donc distinguer « touche souvent quelque chose » et « peut gagner suffisamment quand l'action grossit ». Le deepstack augmente les gains possibles des nuts et les pertes possibles des secondes meilleures mains.

## Matrice de réponse à une relance

| **Adversaire et arbre** | **Call** | **3 bet ou 4 bet de value** | **Bluff** |
| --- | --- | --- | --- |
| Ouvreur serré début de parole | Mains robustes et prix suffisant | Haut de range avec vraie value contre ses continuations | Peu attractif sans folds identifiés |
| Stealer large qui fold aux relances | Mains réalisant bien en position | Value conservée contre sa défense | Bloqueurs et plan face au 4 bet, extension modérée |
| Joueur récréatif qui call largement | Bonnes mains dominantes, attention multiway | Plus linéaire, taille adaptée aux calls | Réduire les mains sans équité ni FE |
| Régulier agressif qui 4 bet | Calls protégeant la range | Mains qui supportent son éventail d'agression | Dépend du prix et de sa réaction, aucune guerre d'ego |
| Joueur sous pression ICM et couvert | Attention à sa range de call devenue forte | Value calibrée à ses continuations | Pression possible si ses folds sont réels et les stacks derrière favorables |

## Un protocole pour une main frontière

Prenons KJo au CO avec 27 BB, exemple pédagogique sans solution chiffrée. Examiner d'abord l'action avant le CO et les stacks derrière. Si le pot est non ouvert avant le héros, les blindes serrées et l'ICM faible, open petit peut être une référence raisonnable. Si le BTN couvre et 3 bet beaucoup pendant qu'un short à 8 BB dispose d'une grosse prime, la même ouverture rencontre des réactions très différentes. La réponse doit décrire cette différence plutôt que citer « KJo est une ouverture » hors contexte.

Pour un call de shove, définir une range de shove et la cote ; en tournoi ajouter la conversion monétaire. Ne jamais inventer le résultat d'une comparaison d'équité. Il est préférable d'expliquer qu'une main proche du seuil nécessite une range adverse mieux définie que d'annoncer 51,7 % sans calcul.

## Conservation d'une référence

Quand un chart ou une solution est fourni par l'utilisateur, garder sa date, son arbre et ses hypothèses. Les tableaux présents servent alors à expliquer les écarts et non à remplacer les données exactes. Si aucun résultat exact n'est disponible, le conseil doit rester catégoriel : ligne privilégiée, ligne alternative, variables décisives et incertitude. La précision utile porte d'abord sur la situation, pas sur un faux nombre de décimales.

# Le flop et la structure des ranges

## Reconstituer avant de miser

Le flop commence par le pot, le tapis restant, les positions et les ranges issues du préflop. Une top paire à SPR 1,5 ne se joue pas comme une top paire à SPR 12. Il faut aussi savoir qui peut avoir les meilleures combinaisons. L'avantage moyen de range et l'avantage sur les nuts sont deux propriétés différentes : un relanceur peut avoir davantage de grosses paires tout en possédant moins de quintes sur un flop connecté.

Classer la texture selon hauteur, connectivité, présence de deux cartes de même couleur, et possibilité de changements majeurs turn. « Sec » ne signifie pas absence de décisions : sur A72 rainbow, des paires et As faibles ont toujours besoin de choisir les streets de value et de bluff catch. Sur JT9 bicolore, de nombreuses turns déplacent les nuts et la réalisation d'équité.

## C bet et check

Une petite mise est intéressante quand beaucoup de mains adverses ont une décision difficile pour peu de risque et quand la range du miseur garde un avantage global. Une grosse mise privilégie souvent une range plus polarisée, capable de valoriser les fortes mains et de soutenir les bluffs. Ce sont des mécanismes ; le pourcentage de c bet et la taille exacte restent dépendants du nœud.

Checker peut protéger les mains moyennes et laisser l'adversaire bluffer. Il faut conserver des mains fortes dans cette branche pour ne pas abandonner automatiquement face aux mises. Une stratégie où toutes les bonnes mains misent et tous les checks sont faibles peut être exploitable ; une simplification doit connaître ce coût.

Avant de miser une main moyenne, demander quelles mains moins bonnes paient, quelles meilleures mains foldent et ce qui se passe sur une relance. S'il n'existe ni value ni bluff crédible, le check peut mieux préserver l'EV. Une mise « pour savoir » achète souvent une information trop chère et ne constitue pas un objectif stratégique suffisant.

## Jouer en position et hors position

En position, le héros peut observer un check, prendre une carte gratuite et contrôler davantage la taille finale. Cela rend certaines mains de showdown plus faciles à checker derrière. Il peut aussi miser pour retarder l'équité adverse lorsqu'un check lui coûte plus que la value abandonnée.

Hors position, une petite mise ne résout pas automatiquement le désavantage. Prévoir les calls, les raises et les turns défavorables. Une stratégie de check call doit conserver assez de mains pour les cartes futures ; une stratégie de check raise doit représenter de la value et sélectionner des bluffs qui supportent la continuation. Les bons tirages ne doivent pas tous suivre la même branche si cela déséquilibre les autres.

## Le bas SPR

À SPR faible, l'importance de faire les nuts diminue relativement : une bonne top paire ou une overpaire peut supporter un engagement qui serait excessif très deep. La quantité de jetons déjà au pot donne parfois un bon prix à un tirage, mais il faut calculer le complément réel. Les outs apparents peuvent être dominés, particulièrement en multiway.

Avec 18 BB préflop, un pot 3 bet peut laisser moins d'une mise de pot. Dans cette situation, choisir un petit c bet puis fold une grande partie de sa range peut être incohérent si le prix offert au shove est excellent. L'erreur est souvent préflop : le joueur a créé un SPR qu'il n'avait pas prévu. Il faut examiner la main présente, sans payer aveuglément au nom de cette erreur passée.

## Le multiway

Une mise doit traverser plusieurs ranges. Les bluffs sans équité perdent souvent de l'attrait, les mains de value demandent davantage de robustesse et les réactions fortes méritent plus de respect. Cela ne signifie pas qu'il faut toujours checker jusqu'à une combinaison très forte : une main peut encore value des paires faibles ou des tirages, mais le nombre et la qualité des cibles doivent être nommés.

Les ranges de call et de raise d'un joueur multiway peuvent différer fortement de ses ranges heads up. Une statistique globale de c bet ne doit pas être transférée sans précaution. En PKO, un short all in peut aussi créer un pot latéral où les incitations ne sont pas les mêmes que dans le pot principal.

## Exemple de plan de flop

Situation pédagogique : BTN ouvre à 2,2 BB, BB call, effectif initial 45 BB, flop K72 rainbow. Le BTN avec KQ possède une main de value plausible contre des K moins bons et certaines paires. Une petite mise peut être candidate, mais checker certaines bonnes mains protège aussi la branche de check. Sans range exacte, ne pas annoncer une fréquence résolue.

Si BB call, l'analyse turn doit se demander quelles mains restent : Kx, paires, quelques backdoors ou slowplays. Si BB check raise, KQ n'est plus comparé à la range de défense préflop entière. À 120 BB, le coût d'une continuation sur plusieurs mises fortes change encore ; à 12 BB, l'engagement devient beaucoup plus proche. Le plan doit donc inclure les branches futures avant le c bet.

# La turn et la préparation de la river

## Mettre à jour les ranges

Après bet et call flop, les deux ranges sont filtrées. La turn peut favoriser l'un des joueurs, compléter un tirage ou créer de nouveaux bluffs. Une overcard au board ne profite pas automatiquement au relanceur : vérifier si elle appartient aux mains qui ont suivi flop. Une carte basse peut être excellente pour le défenseur sur une texture où ses quintes se complètent.

La meilleure question est « quelles catégories ont changé de rôle ? ». Une top paire devenue deuxième paire peut encore bluff catch ; un tirage manqué peut gagner un backdoor ou perdre ses outs propres ; un brelan peut devenir plus vulnérable tout en restant une forte value. L'action dépend de la range qui continue à la nouvelle taille.

## Miser une deuxième fois

Une value turn cherche des calls moins bons qui seront encore assez nombreux. Si le profil adverse call flop très large puis fold turn presque tout sauf ses bonnes mains, augmenter automatiquement la taille avec une main moyenne peut éliminer les cibles. Un check peut préserver de la value river ou induire des bluffs.

Un bluff de deuxième barrel doit identifier ce que la carte permet de faire fold et quelle équité reste si le joueur paie. Les semi bluffs à outs propres supportent mieux le call que des mains dominées sans amélioration. Les bloqueurs comptent, mais un bloqueur de top paire est moins utile si la cible principale est une autre partie de la range. La sélection se fait par objectif, pas par une règle abstraite.

## Contrôler la géométrie du pot

Le montant restant river dépend des mises précédentes. Une petite mise turn peut laisser un overbet river ; une grosse mise peut rendre le shove river plus petit que le pot. Ce choix modifie la pression et les ranges qui peuvent continuer. Il faut calculer les montants réels, pas décider qu'une main est « trois streets de value » sans regarder le pot.

Avec une range polarisée et un avantage de nuts, une grosse taille peut être candidate. Avec beaucoup de mains intermédiaires, une stratégie plus petite ou un check peut mieux conserver les calls dominés et la flexibilité. Sous ICM, les gros pots exposant le héros couvert demandent une évaluation monétaire supplémentaire ; le simple potentiel de gain ne suffit pas.

## Les checks actifs

Checker n'est pas toujours perdre l'initiative. Un check peut garder la range adverse large, éviter une relance coûteuse, protéger sa range et préparer une mise river. La main doit alors avoir un plan contre une mise : call, fold, parfois raise. Une stratégie qui check « pour contrôler » puis paie toute taille ne contrôle plus réellement le risque.

En position, prendre la carte gratuite avec un tirage peut être préférable quand le bluff fait peu fold et que l'équité est bonne. Hors position, check call avec un tirage doit intégrer la possibilité d'une grosse mise river quand il rate. Les implied odds doivent être plausibles : si l'adversaire voit le tirage rentrer et ne paie jamais, elles sont plus faibles que le stack disponible.

## Faire face à une relance

Une relance turn concentre souvent davantage de force qu'une mise flop, surtout chez un profil passif. Ce constat peut justifier un fold exploitant si des observations fiables le soutiennent. Il ne doit pas être universalisé à tous les joueurs ou tous les formats. Un régulier peut disposer de semi bluffs crédibles ; un joueur en chasse de prime peut surjouer certaines mains.

Comparer la cote immédiate, les outs propres, les mises futures et la valeur de tournoi. Un tirage couleur non max ne possède pas toujours neuf outs gagnants. Une paire avec gutshot peut être dominée dans plusieurs directions. Si aucune range adverse n'est identifiable, expliquer les conditions d'un call plutôt que fabriquer une équité exacte.

## Exemple de changement de plan

Situation pédagogique : HJ ouvre, BTN call, flop Q84 avec deux piques ; HJ bet, BTN call. Turn 5 de pique. Avec AQ sans pique, le HJ doit reconnaître que certaines couleurs se complètent et que les calls moins bons deviennent moins évidents. Il peut conserver de la showdown value sans posséder une mise automatique.

Avec l'As de pique, la main bloque certaines couleurs fortes et possède une amélioration possible ; cela modifie les candidats mais ne prouve pas qu'il faut miser gros. Les ranges de call flop, la profondeur et le profil déterminent l'effet réel du bloqueur. Le bon conseil décrit ces variables et prépare les rivers, au lieu de réciter « troisième pique donc check ».

# Décider à la river

## Séparer value et bluff catch

À la river, il n'existe plus de protection contre une carte future. Une mise doit être payée par moins bien, faire coucher mieux, ou parfois fonctionner comme une petite mise avec une range mixte spécifique. Une main qui gagne souvent au showdown n'est pas automatiquement une mise de value ; si les mains moins bonnes foldent et les meilleures paient, le check peut être supérieur.

Une main de bluff catch bat les bluffs et perd contre la value. Son équité contre la range entière dépend donc de la part de bluffs réellement mise à cette taille. Les probabilités doivent être construites depuis la ligne, pas depuis la seule force absolue de la main. Une paire peut être un bon call contre une range polarisée, et une double paire un mauvais call contre une range sans bluffs crédibles.

## La cote exacte sous hypothèses

Si le pot avant la mise est P et que l'adversaire mise B, le call coûte B et le pot final après call vaut P + 2B. Le seuil d'équité en chip EV est B/(P + 2B). Pour P = 100 et B = 75, il est de 75/250 = 30 %. Le seuil comprend les partages dans une équité correctement définie. Il ne suffit pas à résoudre une décision ICM quand la perte et le gain ont des valeurs monétaires différentes.

Dans un modèle polarisé où le héros gagne contre tous les bluffs et perd contre toute la value, 30 % de bluffs dans la range de mise rendent le call indifférent pour cette taille. La proportion bluff/value correspondante vaut 0,30/0,70, soit environ 0,429. Ce calcul n'affirme pas qu'un adversaire réel possède ce ratio. Il décrit le point d'indifférence du modèle.

## Choisir un bluff

Le candidat idéal ne doit pas sacrifier trop de showdown value, doit bloquer des calls et laisser possibles des folds. Un tirage raté qui bloque justement les autres tirages ratés adverses peut réduire la proportion de mains qui se couchent. Un bloqueur de nuts peut être utile si la range adverse contient suffisamment de mains intermédiaires capables de fold ; il est inutile si le joueur paie presque toujours avec sa paire.

La cohérence de la ligne compte. Un shove river représentant une couleur ne convainc pas si les mains assorties correspondantes auraient presque toutes pris une autre branche préflop ou flop. La profondeur et la taille influencent aussi les calls : un joueur peut payer une demi mise de pot et fold un overbet, sans que l'une des deux réactions soit incohérente.

## Value fine et profil

Contre un adversaire qui paie trop avec les mains faibles, ajouter des mises de value plus fines et réduire les bluffs sans cible. La taille peut augmenter si ses calls sont peu sensibles au prix. Il faut toutefois une observation de calls effectifs ou une tendance répétée ; une seule main curieuse ne suffit pas à établir une politique.

Contre un joueur qui ne mise gros river qu'avec des mains très fortes, le fold exploitant peut être supérieur au bluff catch théorique. Le raisonnement doit préciser la preuve, la range de value plausible et les bluffs absents. « Les joueurs ne bluffent jamais » est une généralisation non étayée. Le retour à une défense plus standard intervient si de nouveaux showdowns ou comportements contredisent la tendance.

## ICM et gros calls

Un call perdant qui élimine un stack moyen pendant qu'un très petit tapis reste en jeu peut coûter plus d'EV de tournoi que ne le suggère la cote. Un call gagnant ne compense pas toujours ce coût. Le seuil doit être calculé à partir des valeurs de tournoi dans les branches fold, gain et perte ; voir le chapitre ICM. Un petit call qui ne menace pas la position relative peut avoir un premium très différent.

Cela ne veut pas dire fold toutes les mains moyennes à la table finale. Un adversaire qui abuse de la pression peut rendre certaines défenses nécessaires. Le modèle doit comparer les branches avec sa range de bluff réelle ou plausible, et non utiliser l'ICM comme une raison générale de craindre chaque pot.

## Vérification finale d'une recommandation

Reconstituer la range arrivée river, retirer les mains impossibles à cause des cartes, distinguer ce qui mise et ce qui check, puis comparer le prix à l'objectif. Pour un bluff, nommer les meilleurs folds visés ; pour une value, nommer les calls moins bons. Pour un call, présenter les bluffs crédibles et ce qui soutient leur fréquence qualitative.

S'il manque l'action turn, la couleur d'une carte ou la taille exacte de la mise, signaler que ces informations peuvent inverser le résultat. Une recommandation provisoire doit être conditionnelle. Il est plus professionnel d'identifier le nœud non résolu que d'annoncer une certitude artificielle.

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

# Satellites et objectifs de qualification

## Le paiement plat change l'objectif

Dans un satellite classique attribuant des tickets identiques aux derniers survivants, terminer premier ne rapporte pas davantage qu'obtenir le dernier ticket. La valeur du stack dépend alors principalement de la probabilité de qualification, pas de la conquête de tous les jetons. Ce mécanisme est présenté par les ressources officielles PokerStars Learn sur les satellites ; les décisions décrites ici restent conditionnelles aux règles et stacks de l'événement.

Un ticket non transférable n'a pas automatiquement la même valeur personnelle que du cash. Pour comparer des actions dans le même satellite à tickets identiques, un facteur constant de valeur du ticket ne change pas le classement des probabilités de qualification. Pour décider d'entrer ou de re entrer, sa valeur réelle pour le joueur, les frais et les conditions d'utilisation deviennent essentiels.

## Évaluer la sécurité sans inventer de garantie

Le total de jetons divisé par le nombre de tickets donne le stack moyen de qualification si tous les tickets sont identiques. Ce n'est pas un seuil garantissant le ticket. La distribution des stacks, les blindes à venir, le nombre de tables et le rythme des éliminations peuvent faire évoluer les probabilités.

Un joueur classé troisième pour dix tickets n'est pas mathématiquement assuré de gagner s'il peut perdre ses jetons. Un joueur avec une forte marge peut néanmoins disposer d'une très haute probabilité et devoir refuser un gros risque. Le bon langage est « qualification très probable selon ces données » plutôt que « ticket garanti », sauf si les règles et l'état rendent réellement l'issue acquise.

## Gros tapis et stacks moyens

Près de la fin, ajouter des jetons peut peu augmenter la chance d'obtenir le ticket alors qu'en perdre beaucoup peut la diminuer fortement. Les confrontations entre gros stacks deviennent particulièrement coûteuses. Il peut être correct de folder une main premium dans certaines structures extrêmes, mais la main n'est jamais foldée uniquement parce que le mot satellite apparaît.

Il faut comparer les branches : qualification après fold, après victoire et après défaite. Un call contre un stack de 1 BB qui ne menace pas le héros peut être très différent d'un call pour tout son tapis contre le leader. La préservation d'un ticket probable n'oblige pas à refuser toute possibilité d'éliminer un short à un prix faible.

## Les petits tapis doivent décider

Attendre a un coût réel : antes, blindes et baisse future de FE. Si le héros est parmi ceux qui doivent agir pour éviter d'être éliminés avant la qualification, l'inaction peut être plus risquée qu'un shove bien choisi. Si un autre joueur est all in et que le héros dispose d'une marge, le fold peut au contraire capturer beaucoup de valeur.

Une stratégie de vol vise les joueurs dont les ranges de call sont très contraintes, avec un montant de risque adapté. Elle ne doit pas supposer qu'un gros stack paiera serré par rationalité théorique : un joueur qui ignore l'objectif du satellite peut call trop et rendre le bluff mauvais. L'exploitation doit donc combiner incitation théorique et réaction observée.

## Satellites à seuil ou à cible

Certains événements qualifient lorsqu'un stack atteint une cible de jetons, ou utilisent plusieurs tours et des règles de report. Il faut lire la condition exacte au lieu de transposer la bulle classique. Quand atteindre un seuil donne immédiatement le ticket, la valeur marginale d'un pot peut dépendre du franchissement de ce seuil et non seulement du classement des survivants.

Une structure attribuant plusieurs tickets puis du cash résiduel n'est pas parfaitement plate. Le joueur doit connaître la récompense du premier non qualifié et les éventuels remboursements. Un accord ou un ticket spécifique peut encore modifier la valeur. Ces données sont indispensables avant une recommandation sur un gros call de bulle.

## Exemple de décision conditionnelle

Situation pédagogique : cinq joueurs, quatre tickets identiques, héros deuxième stack à 35 BB, leader à 70 BB, autres stacks 12, 4 et 2 BB. Le leader shove et le héros possède QQ. Sans positions, ante, rotation ni range du leader, aucun seuil exact ne peut être annoncé. Le fold est un candidat très sérieux parce qu'il conserve une forte chance de qualification et laisse les micro stacks exposés ; le gain supplémentaire peut avoir peu de valeur.

Si le même héros n'a que 3 BB et doit poster BB avant les autres, la logique change. Il peut avoir besoin de jouer une main forte maintenant, même si l'objectif reste de survivre. Cet exemple montre pourquoi le manuel ne donne pas une règle « QQ fold en satellite ». Le bon conseil expose les branches et les données manquantes.

## Discipline et erreurs fréquentes

Ne pas utiliser l'ICM pour justifier une collusion, un partage d'informations cachées ou une action interdite ; la stratégie concerne les décisions individuelles permises. Le jeu main par main peut réduire l'intérêt du rythme de table, et les règles de temps doivent être respectées. Les anciennes recommandations de ralentissement ne doivent pas être copiées sans vérifier le règlement.

Les erreurs les plus coûteuses sont d'accumuler après avoir une qualification très probable, d'attendre avec un stack qui ne peut plus survivre, et de surestimer un classement instantané. La correction consiste à examiner la probabilité de qualification dans les branches réelles, pas à choisir systématiquement entre courage et prudence.

# Le heads up de fin de tournoi

## Nouvelle mécanique et nouvel objectif

En heads up NLHE standard, le bouton poste la SB et agit en premier préflop, puis en dernier postflop. La BB agit en dernier préflop et en premier postflop. Cette inversion doit être vérifiée avant de lire la main. Les positions ne sont pas celles du duel SB contre BB après les folds d'une table pleine : dans ce dernier cas, SB reste hors position après le flop.

Avec deux prix fixes et sans autre récompense, l'ICM standard devient linéaire sur l'écart entre première et deuxième place. Cela permet de raisonner en chip EV sur cet enjeu. Une prime finale, un accord ou une règle particulière peut demander un bilan supplémentaire. Les frais déjà payés ne modifient pas le choix de la main présente.

## Préflop selon profondeur

À 1 à 5 BB, les engagements directs dominent souvent les candidats et la BB reçoit un prix très attractif. À 5 à 10 BB, limp et petite ouverture peuvent exister selon l'arbre et les réactions ; une solution de shove/fold ne prouve pas leur inutilité. À 10 à 20 BB, construire des branches limp/call, limp/fold, raise/call, raise/fold et shove permet de répondre à différents profils sans rendre chaque main lisible.

À 20 à 40 BB, la position du bouton et la possibilité de jouer des pots simples prennent du poids. Les mains intermédiaires peuvent préférer garder le pot petit plutôt que transformer leur équité en bluff de gros pot. Les 3 bets non all in demandent un plan contre les calls et les 4 bets ; une taille trop chère peut perdre de la value avec les mains qui voulaient être suivies par moins bien.

À 40 à 100 BB, les défenses restent plus larges que dans les positions initiales d'une table pleine, mais les mains dominées hors position souffrent. Au delà de 100 BB, et davantage à 200 ou 300 BB, privilégier les mains capables de supporter les branches profondes et identifier les reverse implied odds. Les douze tranches du chapitre profondeurs s'appliquent avec ces positions et ces ranges différentes ; aucune ne peut être remplacée par une charte HU unique.

## Limp et raise

Le limp peut réaliser l'équité de mains qui ne souhaitent pas affronter un gros 3 bet et conserver les erreurs d'un adversaire. Il doit inclure des mains suffisamment fortes pour ne pas être systématiquement attaqué. Face à un joueur qui check trop et joue passivement, limper plus peut être une exploitation ; face à un joueur qui isole bien, il faut des réponses structurées.

Le raise prend de la FE et construit le pot en position. Sa taille doit être choisie avec la défense adverse. Un joueur qui fold trop à 2 BB peut être attaqué avec peu de risque ; augmenter à 3 BB sans raison peut payer trop cher le même gain. Un joueur qui call toutes les tailles avec moins bien peut au contraire offrir une value plus chère.

## Postflop à ranges larges

Les paires moyennes et ace high gagnent de la valeur relative parce que les deux ranges contiennent davantage de mains faibles. Cela ne signifie pas qu'il faut payer trois grosses mises avec n'importe quelle paire. À chaque street, filtrer la range qui choisit réellement l'action et la taille.

La BB doit conserver des checks qui peuvent continuer et des check raises crédibles. Le bouton peut prendre des cartes gratuites et varier la taille finale. À faible SPR, la force de top paire et des tirages robustes facilite l'engagement ; à grand SPR, les nuts et les bloqueurs prennent davantage de poids. La profondeur modifie donc autant la sélection des mains que le nombre de streets à value.

## Ajustements de match

Une séquence répétée peut fournir une information plus ciblée qu'une statistique globale. Si l'adversaire a fold plusieurs fois à une taille précise dans des pots comparables, augmenter les steals peut être raisonnable, avec une confiance mesurée. S'il commence à reshove, retirer les mains qui ne supportent pas cette réaction et réintroduire davantage de value.

Une adaptation doit être réversible. Le but n'est pas de démontrer que le héros a découvert un profil définitif, mais de tirer parti d'une tendance tant qu'elle reste plausible. Les montants de récompense ne prouvent pas qu'un joueur sera plus prudent ; le comportement observé est nécessaire pour une exploitation forte.

# Lire les adversaires sans inventer leur stratégie

## Une statistique décrit un échantillon

Le VPIP indique la fréquence d'investissement volontaire préflop dans l'échantillon concerné. Le PFR décrit la fréquence de relance préflop selon la définition du logiciel. Le 3 bet est conditionnel aux occasions de 3 bet, pas au total de mains. Un fold to c bet dépend des occasions réellement observées. Sans dénominateur et sans contexte, le pourcentage peut être trompeur.

Un adversaire avec un PFR de 40 % sur dix mains n'a pas nécessairement une range d'ouverture de 40 %. Il peut avoir reçu de bonnes cartes, joué short handed ou traversé une période de pression ICM favorable. Un joueur avec zéro 3 bet sur trois occasions ne prouve pas qu'il n'a aucun bluff de 3 bet. Le conseil doit conserver une confiance proportionnée à l'information.

## Comparer des situations comparables

Séparer positions, profondeurs et phases du tournoi. Un joueur qui fold beaucoup la BB à 18 BB près d'une bulle peut défendre correctement à 60 BB loin des paliers. Une fréquence globale mélange ces nœuds et ne permet pas une conclusion forte. Les données les plus utiles ressemblent à la situation présente : même position, même ordre de mise, tailles proches et incitations similaires.

Les showdowns apportent des informations concrètes mais sélectionnées. Les bluffs non payés ne sont pas montrés ; les mains faibles qui foldent n'apparaissent pas. Voir deux premiums à l'abattage n'établit donc pas à lui seul une range sans bluffs. Il faut combiner fréquence d'action, occasions et mains révélées sans inventer les cartes cachées.

## Les profils comme hypothèses de travail

| **Hypothèse de profil** | **Éléments concrets utiles** | **Ajustement candidat** | **Ce qui manque pour conclure** |
| --- | --- | --- | --- |
| Passif qui paie trop | Calls répétés avec moins bien aux tailles observées | Value plus fine et parfois plus chère | Sensibilité réelle à une taille supérieure |
| Serré qui fold trop | Folds récurrents dans des occasions de défense comparables | Davantage de steals à faible risque | Effet des bonnes mains non reçues et de l'ICM |
| Agressif qui bluffe beaucoup | Combinaisons de bluff montrées et séquences répétées | Défenses mieux soutenues, traps sélectionnés | Distribution complète de ses tailles et value |
| Régulier adaptatif | Réactions changeantes aux tendances du héros | Revenir à des ranges cohérentes, varier les branches utiles | Son adaptation actuelle reste en partie cachée |
| Chasseur de primes excessif | Calls faibles alors que la prime ne compense pas plausiblement le risque | Réduire les bluffs et augmenter la value contre ses calls | Taille de prime, couverture et effet des paliers |
| Joueur trop prudent à la bulle | Folds répétés malgré des prix et spots favorables | Pression sur les branches où il peut encore fold | Il peut disposer d'une contrainte ICM réelle |

Ces profils ne sont pas des identités fixes. Le même joueur peut être trop large préflop, trop passif flop et trop orienté value river. L'exploitation doit viser la faiblesse locale, pas un portrait global.

## Distinguer erreur et adaptation correcte

Un fold très serré peut être bon sous ICM ; un call large peut être bon avec une prime immédiatement accessible ; un limp à 12 BB peut appartenir à une stratégie structurée. Avant de qualifier l'action d'erreur, vérifier l'objectif et la branche. Une décision inhabituelle n'est pas automatiquement mauvaise.

De même, une ligne perdante dans une main ne prouve pas qu'elle était négative en espérance. Un bluff bien choisi peut être payé et un mauvais call peut gagner. Juger le processus à partir des informations disponibles avant le résultat, en conservant les incertitudes sur les ranges.

## Utiliser le temps et le comportement avec prudence

Le temps de décision, le chat ou l'émotion apparente ne donnent pas un accès direct à la force de main. Les délais peuvent venir de plusieurs tables, d'une connexion ou d'une décision standard. Ils peuvent être notés comme indices faibles s'ils se répètent dans des circonstances comparables, sans justifier seuls un gros changement de range.

Une élimination récente ou un gros pot perdu peut changer le comportement, mais le terme tilt ne doit pas remplacer des observations. Chercher les actions qui ont réellement changé : plus d'opens, calls plus larges, tailles excessives, abandon de value. L'adaptation se fonde sur ces actions et doit être revue quand elles cessent.

## Format de preuve pour une recommandation

Écrire ce qui est connu : « sur huit occasions de défense BB contre BTN à 20 à 30 BB, sept folds ont été observés ». Puis ce qui est interprété : « cela suggère une défense serrée mais l'échantillon reste faible ». Enfin l'action : « élargir modérément les petits opens avec des mains jouables, sans passer à any two ». Ces nombres sont un exemple de présentation, pas des statistiques attribuées à un joueur réel.

La référence théorique reste le point de retour. Si les données sont insuffisantes, elle protège contre les déviations fondées sur une impression. Une exploitation forte demande davantage de confiance et doit préciser comment la décision changerait si la tendance était fausse.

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

# Mains commentées et comparaison des décisions

## Lire les études

La première étude est une main historique publiée par l'organisateur. Les autres sont des situations pédagogiques construites pour isoler des décisions. Elles ne sont pas présentées comme des historiques réels ni comme des sorties de solveur. Les équités données dans les exercices sont des hypothèses, sauf lorsqu'une formule suffit à les établir.

## Étude historique Malec contre Reichenstein

Source primaire : PokerStars EPT 20 et qualités des champions (https://www.pokerstars.com/poker/learn/news/ept-20-key-qualities-of-ept-champions/), consultée le 29 octobre 2026, récit de l'EPT Barcelone 2016. La source rapporte le duel final entre Sebastian Malec et Uri Reichenstein. Malec possède As de cœur et 3 de cœur ; Reichenstein 10 de cœur et 9 de trèfle. Le board est Valet de pique, 6 de cœur, Dame de cœur, 8 de cœur, puis 8 de carreau. Malec met son adversaire à tapis river ; Reichenstein paie et perd contre la couleur. Les tailles complètes de chaque street ne sont pas données dans cette source et ne sont pas reconstituées ici.

Commentaire stratégique original : la quinte est une forte combinaison absolue, mais la troisième carte de cœur ouvre des couleurs et la doublette river permet aussi certains fulls. La décision de call doit donc comparer la quinte à la range qui shove, pas aux mains moyennes du duel. Le 10 de cœur retire quelques couleurs possibles, mais ne bloque pas la couleur max détenue ici. Ce bloqueur ne suffit pas à prouver un call.

Le comportement théâtral rapporté par la source ne prouve pas une règle universelle de tell. Le résultat de la main ne suffit pas non plus à qualifier le call de mathématiquement mauvais. Sans tailles, ranges et arbre complet, ce manuel ne donne ni fréquence optimale ni EV exacte. L'enseignement est de distinguer force absolue, bloqueurs et range de mise.

## Cas 1 Ouvrir à 12 BB au bouton

Héros BTN 12 BB, SB 20 BB, BB 18 BB, pot non ouvert, ante total 1 BB, pas de prime, loin d'un gros palier identifié. Héros possède A9s. Candidats : shove, open petit avec plan, fold. Le fold renonce à une main ayant domination, bloqueur et potentiel assorti ; il demande donc une raison particulière. Le shove prend la FE immédiatement et évite une décision de reshove.

Un open à 2 BB conserve les mains dominées et peut profiter d'une défense passive ; il doit savoir comment répondre aux shoves de chaque blinde. Sans leurs ranges ni une solution exacte, le conseil ne chiffre pas la meilleure branche. Une recommandation pratique peut privilégier une ligne agressive et préciser que la réaction des blindes décide du choix entre petite ouverture et shove. L'erreur serait « 12 BB donc push/fold obligatoire ».

## Cas 2 Reshove à 18 BB

CO ouvre à 2 BB, héros SB 18 BB avec 77, BB 35 BB. CO est observé ouvrant beaucoup en fin de parole, mais aucune fréquence fiable de call de shove n'est fournie. Le shove est candidat parce qu'il attaque une range large et réalise l'équité de la paire. Le call hors position crée un pot où les overcards et la BB peuvent compliquer la réalisation.

Le conseil doit néanmoins intégrer la BB : elle peut posséder une forte main, payer ou reshove selon l'arbre. Si CO n'ouvre réellement que des mains fortes dans cette phase ICM, l'argument du shove s'affaiblit. Ne pas attribuer arbitrairement 50 % d'équité à 77 ; elle dépend de la range qui paie, pas de la range qui ouvre.

## Cas 3 Le bouton à 27 BB

Héros BTN 27 BB avec KJs, SB 14 BB et BB 40 BB, pot non ouvert, ante présent. Open petit permet de jouer en position contre BB tout en préparant la réponse au short. Un shove de 27 BB risque beaucoup pour le pot initial ; il peut exister dans certaines incitations particulières mais n'est pas le choix par défaut simplement parce que la main est moyenne.

Le plan doit distinguer shove SB et 3 bet BB. KJs peut dominer certaines mains de défense et réaliser correctement en position ; contre une range de reshove très serrée, son apparence jouable ne suffit pas à call. Une prime sur SB accessible au héros peut modifier cette branche, sans changer automatiquement la confrontation contre BB.

## Cas 4 Value et contrôle à 45 BB

Héros CO ouvre à 2,2 BB avec AQ, BTN call, blindes fold. Flop Q83 rainbow, héros bet petit, BTN call. Turn 6 sans tirage couleur. Une deuxième mise de value peut viser Q moins bons, paires et quelques tirages ; sa taille doit conserver suffisamment de calls dominés.

Si BTN est un joueur passif qui ne relance turn qu'avec très fort d'après observations répétées, bet/fold peut être un plan cohérent. Face à un régulier capable de relancer des tirages et de float, une autre répartition est nécessaire. L'important est de prévoir la réaction à la relance et les rivers à value avant de mettre une grosse partie du stack.

## Cas 5 Top paire à 120 BB

Héros BTN ouvre avec KQ, BB call. Flop KJ8 avec deux cœurs, bet et call. Turn 9 non cœur, BB check raise après une mise du héros. Le héros ne doit pas raisonner comme à SPR faible : les quintes, doubles paires, brelans et semi bluffs plausibles peuvent créer plusieurs grosses décisions.

Sans les couleurs de KQ, les tailles et le profil, aucune recommandation finale fiable n'est possible. Un K de cœur ou une Dame de cœur peut modifier les combinaisons et l'équité de continuation ; la taille de la relance modifie le prix. Le conseil doit demander ces données et éviter de garantir un call ou un fold en se fondant uniquement sur top paire.

## Cas 6 Chip EV positive mais ICM négative

Reprendre les stacks 50, 30 et 20 et les prix 50, 30 et 20 du chapitre ICM. Le héros de 30 peut refuser un pari ou jouer 30 contre 30 du leader avec une probabilité de gain fournie de 55 %. Refuser conserve une valeur ICM de 32,75 ; jouer donne 31,55. Le fold ou refus est meilleur dans ce modèle bien que les jetons attendus augmentent de 30 à 33.

Ce cas ne prouve pas que toute main à 55 % doit être foldée en table finale. Il prouve que le seuil est propre aux branches de ce pari. Modifier les blindes, les paiements ou le troisième stack modifie la réponse. La bonne explication annonce l'objectif et les hypothèses avant le nombre.

## Cas 7 Une prime change le seuil

Héros couvre le joueur all in. Les valeurs de tournoi fournies sont Ufold 30, Uwin 40, Ulose 10 ; une prime de 5 est immédiatement gagnée uniquement dans la branche gagnante. Avec une équité hypothétique de 60 %, le call vaut 0,60 × 45 + 0,40 × 10 = 31, contre 30 pour fold. Sans la prime, il vaut 28 et perdrait 2.

La recommandation est call dans ce modèle. Elle doit préciser que l'adversaire peut être éliminé, que la prime est effectivement disponible et que les valeurs n'incluent pas déjà cette prime. Si le héros ne couvre pas, le bonus disparaît et la conclusion change. L'erreur importante est de compter une prime inaccessible ou de l'ajouter deux fois.

## Cas 8 Bulle de satellite

Cinq joueurs pour quatre tickets identiques. Héros 35 BB, leader 70 BB, autres 12, 4 et 2 BB. Le leader shove devant le héros avec une action et des positions encore à préciser ; héros QQ. Le fold mérite une forte considération parce que la qualification après fold semble élevée et que les petits stacks restent vulnérables.

L'IA ne doit pas donner de seuil exact ni de ticket garanti. Elle doit demander ordre de parole, ante, rotation et range, puis comparer les probabilités de qualification. Si le héros n'a plus que 3 BB et poste avant les autres, sa nécessité de prendre un risque peut inverser le raisonnement. Le mot satellite ne remplace pas les données.

## Cas 9 Bluff catch river

Pot de 100 avant la mise, adversaire bet 75, héros possède un pur bluff catcher. Le seuil chip EV est 30 %. Si une donnée fiable fournit exactement 35 % de bluffs dans la range de mise et que le héros gagne toujours contre eux, perd toujours contre la value et ne subit aucun effet ICM, le call a une EV de 0,35 × 175 - 0,65 × 75 = 12,5 par rapport à fold.

Sans cette information de range, le calcul de cote ne suffit pas. Le conseil doit identifier les tirages ratés plausibles, les value bets et les effets des bloqueurs. En forte ICM, la même cote en jetons peut exiger davantage d'équité monétaire. Le cas sépare ainsi une formule vérifiable d'une observation qu'il serait interdit d'inventer.

## Cas 10 Exploit réversible

Exemple de données construites : sur huit occasions comparables à 20 à 30 BB, BB a fold sept fois aux opens BTN de 2 BB ; aucun showdown de défense n'est connu. Cette tendance autorise un élargissement mesuré des petits opens avec des mains jouables, mais pas la certitude d'un fold sur la prochaine main ni une politique any two.

Si BB commence à reshove et montre une main faible, l'hypothèse change. Le héros doit réduire les opens qui ne supportent pas la réaction, intégrer plus de value et revenir vers une référence cohérente. L'exploitation est une mise à jour conditionnelle, pas une étiquette permanente collée à l'adversaire.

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

# Sources et portée des connaissances

Consultations du 29 octobre 2026. Les sources suivantes servent à documenter des concepts, des règles particulières et une main historique. Elles ne constituent pas un jeu complet de solutions préflop ou postflop. Les tableaux de catégories, exercices et analyses de la bibliothèque sont une synthèse pédagogique originale ; aucune fréquence ni EV de solveur n'est attribuée à ces sources.

| **Source primaire** | **Usage précis** | **Limite** |
| --- | --- | --- |
| MIT OpenCourseWare Will Ma Lecture 6 Independent Chip Model (https://ocw.mit.edu/courses/15-s50-how-to-win-at-texas-holdem-poker-january-iap-2016/resources/mit15\_s50iap16\_l6/) | Cadre du modèle ICM et conversion des stacks en valeur de prix | Modèle statique, cours de 2016, pas un chart moderne de tournoi |
| GTO Wizard Risk Premium (https://lp.gtowizard.com/glossary/risk-premium/) | Définition de l'écart entre seuil monétaire et seuil chip EV | Valeur propre à une confrontation, pas un supplément fixe |
| PokerStars Knockout et Progressive Knockout (https://www.pokerstars.com/help/articles/trn-knockout/) | Mécanique KO et partage standard de prime PKO présenté par l'opérateur | Proportions et exceptions à vérifier pour chaque événement |
| PokerStars Live Mystery Bounty (https://www.pokerstarslive.com/help/articles/mystery-bounty/) | Deux phases, activation après bulle et primes dans le format décrit | Ne démontre pas que toute compétition Mystery suit cette activation |
| PokerStars EPT 20 et qualités des champions (https://www.pokerstars.com/poker/learn/news/ept-20-key-qualities-of-ept-champions/) | Faits disponibles de Malec contre Reichenstein à Barcelone 2016 | Récit publié en 2024, tailles de mises incomplètes ; pas de preuve d'optimalité |

Le calcul ICM du manuel est entièrement explicité, avec des nombres construits : il peut être contrôlé indépendamment et ne dépend pas d'un accès au logiciel de l'éditeur.

## Ce qui est établi et ce qui reste une heuristique

Les identités de pot odds, de bluff sans équité et les calculs de probabilités ICM sont mathématiques sous leurs hypothèses. La qualité d'une action dépend encore de ranges plausibles, des états réellement possibles et du modèle de valeur choisi. Les tailles indicatives et noyaux de ranges ne sont pas des frontières GTO résolues. Les recommandations exploitantes restent conditionnées par les observations données ; aucune statistique de population réelle n'a été inventée.

Les descriptions de freezeout, re-entry, rebuy, add-on, shootout et multi-day servent à identifier les incitations stratégiques. Les conditions précises de réinscription, qualification, transferts de stacks, prix, retards ou remboursement restent celles du règlement de l'événement étudié. Le corpus n'affirme pas leur uniformité entre opérateurs.

Les exercices sont construits et les équités introduites comme données ne sont pas des équités mesurées. Une seule étude historique est reliée à une source primaire ; elle ne fournit pas tous les éléments d'un historique complet. Une victoire observée ne prouve pas qu'une ligne maximise l'EV.