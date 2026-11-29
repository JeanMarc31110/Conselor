Cash Game 6 max exploitant à toutes les profondeurs

Édition française du 29 octobre 2026

Ce manuel développe un raisonnement par format, profondeur, position et information adverse. Chaque recommandation doit conserver ses hypothèses et distinguer un résultat mathématique démontré, une référence théorique et une heuristique de jeu.

Version enrichie du Manuel Professionnel Poker 6max Exploitant 100BB. Le document original est conservé. Hypothèse stratégique de cet ouvrage : rake nul. Les baselines historiques ne sont pas présentées comme une solution GTO recalculée.

# Parcours de lecture

1. Fondamentaux décisionnels

2. Préflop professionnel

3. Ranges pratiques et frontières conditionnelles

4. Stratégie selon douze profondeurs

5. Flop et construction des ranges

6. Turn et révision de la stratégie

7. River et décisions terminales

8. Choisir les montants

9. Profils adverses et adaptations étayées

10. Multiway et pots relancés

11. Exemples commentés et exercices

12. Sources et niveaux de preuve

# Fondamentaux décisionnels

## Modèle économique

Le cash game sans rake convertit les jetons en valeur monétaire linéaire à valeur de jeton fixe. Il n'y a ni palier de gains ni prime d'élimination dans ce modèle. La gestion du risque personnel peut conduire à quitter une limite mais ne transforme pas un call négatif en jetons en call positif. Le rake, des frais particuliers ou un jackpot demandent un modèle explicitement différent.

Le manuel source enseigne une référence puis une exploitation ; il ne fournit pas une preuve de résolution générale du NLHE. Cette bibliothèque prolonge sa démarche sous l'hypothèse rake nul. Une identité de probabilité est exacte sous ses hypothèses. Un principe théorique décrit une relation générale. Une heuristique propose une ligne praticable sans preuve d'optimalité. Un exploit ajoute une hypothèse étayée sur le comportement adverse. Ne pas transformer ces trois derniers niveaux en fréquences résolues.

## Reconstituer l'état

Noter les blindes, positions actives, tapis initiaux et restants. À six joueurs l'ordre préflop est UTG, HJ, CO, BTN, SB, BB. Postflop le premier joueur actif à gauche du bouton agit d'abord. Une relance « à 9 BB » est un montant total ; « plus 9 BB » peut signifier un supplément. Demander le sens lorsque cela change le prix ou la légalité.

L'effectif contre un adversaire est le plus petit tapis mobilisable des deux. Si Hero a 180 BB, BTN 40 et BB 160, il n'existe pas un effectif unique de 40 BB pour toutes les confrontations : pot principal et pot secondaire engagent des ranges différentes. Le SPR utilise le tapis restant sur la street actuelle. Un tapis initial de 100 BB peut produire un SPR de 1 après des relances.

Vérifier l'unicité des cartes, les investissements et le tour d'action. Un check face à une mise est impossible. Un all in inférieur à une relance complète ne rouvre pas nécessairement l'action ; les règles de la partie doivent être connues. Suspendre un conseil précis si le récit est impossible au lieu de réparer silencieusement la main.

## Calculs de décision

P désigne le pot avant la mise adverse B. Pour un call de B sans investissement antérieur sur cette street, le pot final est P+2B. L'équité requise pour un call terminal vaut B/(P+2B). Son EV est e(P+B)-(1-e)B, soit e(P+2B)-B. Le fold vaut zéro au nœud courant ; les investissements antérieurs sont irrécupérables.

Pour un bluff terminal sans équité misant B dans P, sans relance possible, EV = fP-(1-f)B. Son seuil de fold vaut B/(P+B). Une mise 75 dans 100 exige 42,86 % de folds ; le call contre cette mise exige 30 % d'équité. Ces seuils répondent à des questions différentes. Si le bluff conserve de l'équité, sa branche payée change ; le seuil zéro équité ne suffit pas à évaluer un semi bluff avec mises futures.

| **Mise dans P** | **Équité du call terminal** | **Folds au bluff sans équité** |
| --- | --- | --- |
| 25 % | 16,67 % | 20,00 % |
| 50 % | 25,00 % | 33,33 % |
| 75 % | 30,00 % | 42,86 % |
| 100 % | 33,33 % | 50,00 % |
| 150 % | 37,50 % | 60,00 % |
| 200 % | 40,00 % | 66,67 % |

Ces égalités supposent absence de rake, branche terminale et équité contre la range qui mise, pas contre des cartes aléatoires. Au flop une équité brute de 30 % ne garantit pas de réaliser 30 % du pot : les mises futures forcent des folds et certaines améliorations restent dominées. Le meilleur choix peut aussi être une relance plutôt qu'un call.

## MDF et combinatoire

P/(P+B) est le complément du seuil de bluff sans équité. C'est une défense collective dans un modèle simplifié, pas une obligation personnelle de payer cette fraction de mains. Une défense inclut calls et raises. Avantages de range, position et futures streets empêchent sa transposition automatique. En multiway, ne pas répartir mécaniquement ce chiffre entre joueurs. Contre une range démontrée presque exclusivement en value, folder davantage peut augmenter l'EV.

Avant blockers, une paire précise possède six combos, une main suited quatre et une main offsuit douze. Un As en main réduit les AA adverses à trois combos. Cela ne signifie pas que chaque combo suit la ligne étudiée. Compter les mains qui arrivent effectivement après les mises et checks plutôt que tous les bluffs imaginables du board.

L'avantage de range concerne la distribution globale ; l'avantage de nuts concerne son extrémité forte. Posséder davantage de top pairs sur A72 ne signifie pas posséder chaque brelan. La stratégie doit faire cohabiter value, protection, checks et bluffs cohérents.

## Précisions utiles

Un sizing peut être conseillé sans pseudo mais pas sans savoir s'il reste 12 ou 120 BB. Un bluff catch dépend du montant, des couleurs et de la ligne complète. Demander les données qui changent la conclusion. À défaut, expliquer les branches : call plausible contre suffisamment de tirages ratés, fold contre une value serrée. Ne pas prétendre avoir comparé numériquement des équités inconnues. Terminer par la donnée qui ferait changer d'avis plutôt que par une certitude décorative.

# Préflop professionnel

## Construire plutôt que mémoriser hors contexte

Une range est conditionnée par le siège, l'effectif, le montant d'ouverture, les joueurs restant à parler, la politique de limp et les réponses adverses. Les tableaux pratiques 100 BB figurent dans ranges.md. Les extensions à d'autres tapis sont des heuristiques décrites dans profondeurs.md ; aucune grille de fréquences optimales toutes situations n'est revendiquée. Rake nul ne signifie pas que toute main devient profitable : le coût des blindes, la domination et les erreurs postflop demeurent.

Une ouverture doit gagner par ses folds, sa value contre les calls et les décisions futures. Prendre une main juste au bord d'une range serrée pour l'ouvrir plus gros peut dégrader ces trois composantes. À l'inverse un adversaire inélastique qui paie de nombreuses mains dominées peut permettre une ouverture plus grosse avec une range davantage orientée value. Ne pas changer le sizing uniquement selon la force de sa propre main contre un adversaire capable de le lire.

## Positions et ranges de départ

UTG affronte cinq joueurs encore actifs ; son cœur naturel comporte premiums, paires robustes, As forts et broadways suited. HJ retire un adversaire et peut admettre davantage de mains intermédiaires. CO profite de deux positions de plus avant les blindes et peut élargir les As, les broadways et les suited jouables. BTN possède la position postflop contre les blindes, ce qui améliore la réalisation d'équité de nombreuses mains. Cela ne supprime pas le coût d'un 3 bet fréquent.

SB est un cas distinct : elle agit avant BB préflop mais hors position postflop. Une stratégie raise ou fold simple et une stratégie comprenant des limps ne sont pas le même arbre. Le tableau pratique du manuel présente une large range d'ouverture SB ; ne pas l'associer à une stratégie de limp sans reconstruire les ranges. BB n'a pas de range RFI si tous ont fold jusqu'à elle : elle gagne déjà la main. Face à un limp SB, elle choisit check ou raise, pas « open comme BTN ».

Les ajustements doivent partir des joueurs derrière. Contre des blindes qui foldent trop selon des opportunités comparables, élargir le bas de range du bouton avec des sizings modérés peut gagner directement. Contre une BB qui call tout et joue passivement, retirer des offsuit dominés et augmenter la value réalise souvent mieux l'avantage. Contre de gros 3 betteurs, réduire les opens incapables de continuer et renforcer les réponses ; ne pas simplement open davantage « pour les piéger » avec toute la range.

## Répondre à un open

Le fold, le call et le 3 bet ont chacun une fonction. Le call IP conserve les mains dominées de l'ouvreur, protège une range de flat et évite parfois de s'isoler contre mieux. Il expose toutefois au squeeze des joueurs suivants. Le call BB bénéficie du prix et ferme souvent l'action ; le call SB ne possède pas ces avantages et doit affronter BB derrière. Copier une grille BB en SB crée une erreur structurelle.

À 100 BB, des mains comme 77-JJ, AJs-AQs et KQs constituent des candidats de continuation face à beaucoup d'opens, mais leur action dépend du siège adverse et du montant. AQo face à UTG n'est pas AQo face au bouton ; 99 face à 2 BB n'est pas 99 face à 5 BB. Décrire le cœur qui continue et les marges qui changent plutôt que d'annoncer un call universel. Les petits suited connectors IP préfèrent des prix bas, des tapis suffisants et peu de squeezes ; ils peuvent être folds à gros prix contre une range forte.

## 3 bet linéaire et polarisé

Une construction linéaire retient les meilleures mains globales et s'étend vers les suivantes. Elle est naturelle contre un joueur qui paie beaucoup les 3 bets : des mains comme AQ, AJ suited, KQ suited et des paires peuvent gagner en value selon les positions. Le mot value signifie que les continuations adverses contiennent suffisamment de mains moins bonnes ou que l'action possède une EV supérieure aux alternatives, pas seulement que Hero aime sa main.

Une construction polarisée sépare une extrémité forte de mains jouables autrement et ajoute des bluffs sélectionnés. A5s peut retirer des combos d'AA et d'AK et conserver des possibilités de couleur ou de quinte. Il n'est pas automatiquement un meilleur 3 bet que call dans chaque matchup. Les mains offsuit faibles avec un seul blocker subissent souvent un coût élevé lorsqu'elles sont payées. Le nombre de folds attendu, les 4 bets adverses et le plan postflop doivent soutenir le bluff.

Choisir le montant selon la position et le pot. Les repères 100 BB de 7 à 8 BB IP et 9 à 10 BB OOP contre une ouverture de 2 à 2,5 BB restent des points de départ du manuel source. Ajouter un caller change le pot et les incitations : un squeeze peut demander davantage. Annoncer toujours un total, par exemple « relance à 10 BB au total ». Un montant non all in doit respecter la relance minimale et conserver une réponse au 4 bet.

## Iso et squeeze

L'iso raise vise une meilleure range, la position si possible et des calls dominés. Contre un limper, 4 à 5 BB IP ou 5 à 6 BB OOP sont des repères exploitants du manuel, pas une obligation théorique. Plusieurs limpers peuvent justifier un supplément, mais la taille n'est pas simplement « plus un » sans examiner qui reste derrière. À 20 BB, une iso à 7 BB crée un engagement radicalement différent de celui de 100 BB.

Un squeeze profite de l'argent déjà au pot et peut attaquer des calls capés. Le cold caller n'est toutefois pas nécessairement faible : certains joueurs trappent AA ou AK, et un short stack peut reshove. Contre open UTG serré et caller solide, ne pas raconter la même opportunité que contre open BTN large et caller loose passif. Des premiums soutiennent la range de squeeze ; des candidats à blockers ou jouabilité ne s'ajoutent que si les folds et les branches payées le permettent.

## Face au 3 bet

Comparer call, 4 bet et fold à partir du prix additionnel et des ranges. Face à un 3 bet rare documenté en early positions, surdéfendre pour respecter une statistique globale brûle de la valeur. Face à un 3 bet large mais peu de folds au 4 bet, les 4 bet bluffs perdent leur moteur ; renforcer la value ou conserver des calls IP est plus cohérent. Face à beaucoup de 3 bets suivis d'overfolds aux 4 bets dans le même matchup, ajouter certains blockers peut être justifié.

Le call d'un 3 bet avec petite paire uniquement pour brelan exige des gains futurs réalistes. La probabilité de flopper au moins un brelan avec une paire servie est d'environ 11,8 %, mais toucher ne garantit ni de gagner ni d'être payé. Le simple ratio tapis/coût n'est pas un contrat d'implied odds. Position, range adverse, texture et capacité de value déterminent le reste.

## 4 bet et all in

À 100 BB, un 4 bet IP autour de 18 à 22 BB ou OOP 21 à 25 BB peut être une architecture, à ajuster au 3 bet réel. Face à un 3 bet à 15 BB, copier 20 BB peut être illégal ou offrir un excellent prix ; vérifier la relance minimale et le sens des montants. Un 4 bet ne possède pas la même taille optimale si Hero envisage beaucoup de calls au 5 bet ou s'il n'existe presque aucun call adverse.

Le 5 bet shove n'est pas la réponse obligatoire de toutes les mains marquées « value ». UTG contre HJ serré et BTN contre SB agressive sont deux ranges différentes. Les tableaux source contiennent des recommandations pratiques comme QQ+ AK dans plusieurs branches ; elles ne démontrent pas que tous ces combos doivent systématiquement jouer le tapis sans rake. Si la range de shove adverse est inconnue, refuser une fréquence précise. Deep, la géométrie demande encore plus de prudence.

## Audit d'un plan préflop

Pour chaque catégorie, demander : que faire face au call, au petit 3 bet, au gros 3 bet et au shove ? Quelles cartes postflop favorisent la range ? Quelles mains dominées restent chez Villain ? Les folds espérés sont-ils observés ou seulement souhaités ? Une stratégie simple avec un montant stable par situation peut être préférable à une collection de micro mélanges inventés. Sa simplicité ne la rend pas GTO ; elle la rend plus explicable et contrôlable.

# Ranges pratiques et frontières conditionnelles

## Lire les notations

AKs signifie les quatre As Roi assortis, AKo les douze non assortis et AK l'ensemble des seize. 77+ signifie 77 à AA. ATo+ signifie ATo, AJo, AQo, AKo ; KTs+ signifie KTs, KJs, KQs, sans inclure automatiquement d'autres familles. Une range où une main apparaît dans plusieurs actions exprime des options selon le nœud, pas plusieurs actions simultanées ni une fréquence définie.

Le manuel original contient des tableaux explicites pages 7 et 22 à 25. Il explique page 26 que ce sont des baselines pratiques construites pour l'étude. Le classeur compagnon auquel il renvoie n'est pas inclus dans cette bibliothèque. Les lignes ci-dessous reprennent des repères du PDF accessible et ajoutent un mode de lecture ; elles ne prétendent ni reconstruire ce classeur ni recalculer une solution rake nul. Elles s'appliquent comme support heuristique à environ 100 BB, pot non ouvert, six joueurs, sans ante ni straddle.

## Repères d'open du manuel source

| **Position** | **Range pratique source** |
| --- | --- |
| UTG | 22+ A2s+ K9s+ Q9s+ J9s+ T9s 98s 87s ATo+ KJo+ QJo |
| HJ | 22+ A2s+ K8s+ Q9s+ J9s+ T8s+ 98s 87s 76s A9o+ KTo+ QTo+ JTo |
| CO | 22+ A2s+ K5s+ Q7s+ J8s+ T8s+ 97s+ 87s 76s 65s A8o+ KTo+ QTo+ JTo |
| BTN | 22+ A2s+ K2s+ Q4s+ J6s+ T6s+ 96s+ 86s+ 75s+ 65s 54s A2o+ K8o+ Q9o+ J9o+ T9o |
| SB en architecture raise ou fold | 22+ A2s+ K2s+ Q3s+ J5s+ T6s+ 96s+ 86s+ 75s+ 65s 54s A2o+ K7o+ Q8o+ J8o+ T8o+ 98o |

Ces ensembles ont des marges discutables selon le jeu réel. Les petites paires et les faibles As suited UTG, les broadways offsuit marginaux et la large range SB peuvent changer d'action selon les sizings et l'agressivité derrière. Sans référence calculée correspondante, ne pas les appeler limites théoriques exactes. Un joueur qui ne sait pas défendre correctement face aux 3 bets peut simplifier son bas de range ; cette simplification est pédagogique, pas une amélioration d'EV prouvée dans l'absolu.

## Cœurs et marges face à une ouverture

| **Situation 100 BB** | **Cœur de continuation raisonnable à étudier** | **Marges sensibles au contexte** |
| --- | --- | --- |
| HJ face à UTG | QQ+ AK comme candidats agressifs ; JJ-77 AQs-AJs KQs comme candidats de call | AQo, petites paires, A5s-A4s en 3 bet bluff ; squeezes et open sizing décisifs |
| BTN face à CO | TT+ AJs+ AQo+ KQs comme candidats de 3 bet ; paires intermédiaires et suited broadways comme calls possibles | As suited moyens, suited connectors et broadways offsuit ; profondeur et blindes derrière |
| SB face à BTN | Paires fortes, As forts et broadways suited comme base agressive | Flats de petites paires et suited moyens, dépendants de BB ; bluffs A5s-A2s soumis aux folds |
| BB face à UTG | Paires, As suited, suited broadways et AK comme familles de défense selon prix | Offsuit dominés et suited connectors bas ; gros open et range forte réduisent leur attrait |
| BB face à BTN | Plus d'As, broadways, paires et suited jouables que contre UTG | Mains basses offsuit et gaps ; leur prix favorable ne garantit pas leur réalisation |

Le tableau n'affirme pas que chaque candidat doit toujours continuer, ni que les calls et 3 bets sont disjoints. Pour une recommandation concrète, fixer l'open, la taille du 3 bet envisagé, les ranges qui poursuivent et les tapis. Un cœur permet d'enseigner la structure ; les marges demandent la plus grande honnêteté sur l'incertitude.

## Adapter avec le tapis

Entre 1 et 10 BB, les paires et la hauteur des cartes gagnent une importance relative, les implied odds s'effondrent et shove/call doivent être séparés : une main profitable à pousser ne l'est pas nécessairement à payer. Entre 10 et 20 BB, distinguer mains capables de raise call, marges de raise fold et candidats au shove selon position. Entre 20 et 40 BB, privilégier la réalisation et éviter les calls spéculatifs à gros prix ; les 4 bets engagent vite. Entre 40 et 100 BB, développer des ranges de call et de relance cohérentes avec le SPR futur. Au-delà de 100 BB, les mains à potentiel de nuts gagnent mais les offsuit dominés et draws non nuts peuvent perdre beaucoup.

L'absence de grille exhaustive par profondeur n'autorise pas l'invention de pourcentages. Donner par exemple « A5s est un candidat de 3 bet bluff si CO open large et abandonne trop à ce montant » est plus exact que « 3 bet A5s 63 % ». Si la décision dépend d'une frontière non résolue, le dire et expliquer les forces opposées.

## Répondre au 3 bet et au 4 bet

Les nœuds suivants sont séparés pour éviter l'ambiguïté des matrices agrégées. Ils constituent des catégories à examiner à environ 100 BB, sans fréquence prescrite. Aucun ensemble n'est garanti complet ou optimal ; les frontières requièrent le sizing et la range adverse.

| **Nœud après open de Hero** | **Candidats naturels à comparer** | **Marges et conditions** |
| --- | --- | --- |
| UTG face à 3 bet HJ serré | AA-KK et AKs dans le noyau fort ; QQ-JJ AQs AKo parmi les continues à comparer | 4 bet ou call selon prix et range ; A5s bluff exige des folds crédibles ; AQo et petites paires peuvent devenir folds |
| CO face à 3 bet BTN | QQ+ AK et certaines AQs comme value/continues fortes ; TT-JJ suited broadways comme calls possibles | A5s-A2s candidats bluff si overfold documenté ; ne pas ajouter tous les broadways à mauvais prix OOP |
| BTN face à 3 bet SB ou BB large | TT+ AQ+ et suited broadways solides dans les continuations à examiner | Paires inférieures et suited moyens gagnent avec prix et position ; 4 bet bluff perd si Villain shove trop |
| SB face à 3 bet BB | Fortes paires et As solides ; suited broadways selon prix | OOP réduit la réalisation ; ne pas copier le call BTN ; bluff à blocker seulement si la réponse le justifie |
| Hero a 3 bet et affronte 4 bet UTG/HJ serré | AA-KK et AK selon range comme noyau à comparer entre call et shove | QQ ou AQs ne sont pas des all in universels ; retirer les bluffs initialement sélectionnés ne garantit pas défendre assez ou trop |
| Hero a 3 bet contre BTN et affronte 4 bet large documenté | Premiums et certaines mains fortes supplémentaires selon prix et bluffs identifiés | 5 bet shove et call sont distincts ; les blockers n'autorisent pas un shove automatique sans fold equity |

Au delà de 150 BB, retirer l'idée que le dernier tableau décide de l'engagement total. Les ranges de call peuvent conserver davantage de premiums, le prix d'un shove augmente et les mains dominées peuvent perdre plus cher. En dessous de 40 BB, recalculer la géométrie : une 4 bet non all in peut déjà engager l'essentiel du tapis. À chaque profondeur, choisir le nœud exact avant la catégorie de main.

## Erreurs de consultation

Ne pas lire une matrice agrégée O C 3 4 J du manuel comme un script attribuant toutes ces actions à un seul nœud. Ne pas déplacer une range BTN contre CO vers UTG contre HJ. Ne pas utiliser une range à rake élevé tout en la nommant rake nul. Ne pas prendre une inclusion dans la range d'open pour une autorisation de call un all in. Le chemin d'action détermine la range pertinente et retire progressivement de nombreux combos.

# Stratégie selon douze profondeurs

Les tranches servent à orienter le raisonnement et se recouvrent aux frontières. Il n'existe pas de basculement magique à 15 ou 40 BB. Les recommandations ci-dessous sont des heuristiques sans rake, sans ante ni straddle, hors information adverse. Aucun tableau de fréquences résolues toutes profondeurs n'est fourni. À tapis différents, raisonner séparément contre chaque adversaire ; un short stack peut enlever de la liberté aux deux gros tapis.

Le SPR ne se déduit pas de la seule profondeur initiale. Pour illustrer son évolution dans un pot heads up, supposons BTN open à 2,5 BB, SB fold et BB call, sans autre argent mort. Le pot est 5,5 BB et les joueurs ont chacun investi 2,5 BB. Le SPR au flop vaut (tapis initial-2,5)/5,5. À 12 BB il vaut environ 1,73 ; à 18 BB, 2,82 ; à 27 BB, 4,45 ; à 45 BB, 7,73 ; à 120 BB, 21,36. Ce calcul exact n'affirme pas que l'open 2,5 convient à toutes ces profondeurs.

## 1 à 5 BB

La fraction du tapis déjà forcée en blindes domine la décision. À 1 BB en BB, Hero peut déjà être all in : ne pas recommander une relance impossible. À 3 ou 4 BB, open shove, fold, parfois completion SB ou option en BB structurent l'arbre. Les relances non all in immobilisent souvent une part énorme du tapis et laissent peu de fold equity contre un reshove ; vérifier malgré tout si un limp ou minraise a un objectif cohérent plutôt que décréter un push fold universel.

La sélection des mains dépend fortement du nombre de joueurs restant à parler. Une main comme K7o gagne une valeur de showdown en duel de blindes qu'elle n'a pas UTG face à cinq joueurs. Paires, As et cartes hautes connectées prennent une valeur relative élevée parce que les implied odds de 54s deviennent minuscules. Cela ne justifie pas de call n'importe quel shove avec n'importe quel As : l'équité contre la range adverse et le prix restent déterminants.

Le postflop, s'il existe, est souvent à SPR inférieur à 1. Une paire ou un draw robuste peut suffire à engager le reste dans certaines ranges, mais une paire basse sur un board qui domine la range adverse peut rester un fold. La fold equity ne vient pas de la petite profondeur elle-même : un adversaire payé à un prix minuscule peut très peu folder. Éviter les récits de « menace du tapis » lorsque cette menace n'existe plus.

## 5 à 10 BB

Open shove et reshove deviennent des options centrales. SB peut toutefois construire des limps si l'adversaire ne les isole pas efficacement ; BTN peut parfois minraise un sous ensemble cohérent. En cash sans ante, ne pas importer des ranges MTT boostées par l'argent mort d'antes. Le gain initial n'est que les blindes dans un pot non ouvert et la range d'open shove ne se résume pas à une table de tournoi trouvée ailleurs.

Privilégier des mains qui se défendent bien all in : paires et cartes hautes. Les suited connectors souffrent lorsque leur seule manière de gagner est d'être payés avec une équité dominée. Face à une ouverture, le reshove doit battre le fold en combinant folds, prix et équité contre les calls. Une petite paire peut aimer faire folder deux overcards mais souffrir contre une range d'ouverture très forte ; ce n'est pas un shove automatique à huit blindes.

Un minraise à 2 BB payé par BB laisse 6 BB effectifs sur un pot de 4,5 BB à huit blindes initiales, soit SPR 1,33. Il reste donc un vrai choix flop. Les petits bets peuvent valoriser des mains moyennes ou provoquer une erreur ; le shove avec un draw n'est pas toujours supérieur au check. Si l'action laisse Hero sans fold raisonnable contre un tapis, l'expliquer dès la décision préflop.

## 10 à 15 BB

À 12 BB, il existe davantage d'espace pour minraise fold, minraise call, limp et shove que ne le suggère une règle push fold absolue. Leur proportion dépend des positions et de la défense adverse. Les mains fortes capables de supporter un reshove soutiennent la range d'ouverture ; les offsuit faibles qui perdent contre une défense large doivent être sélectionnés avec prudence. Les petites paires et certains As suited peuvent être candidats au shove selon le prix, sans chart universel.

Les petits 3 bets non all in peuvent devenir artificiellement engageants. Avant d'en proposer un, écrire le tapis restant, le pot si payé et le plan face au shove. Contre un minraise avec 12 BB effectifs, un 3 bet à 6 BB investit déjà la moitié du tapis ; il n'a pas la fonction d'un 3 bet à 9 BB sur 100. Les bluffs sans équité réalisable sont particulièrement coûteux si les adversaires paient trop.

Le postflop demeure riche en décisions de faible SPR : value de top pair, protection de paires vulnérables, draws qui peuvent combiner équité et folds. Sur un flop très connecté touchant le défenseur, l'initiative ne suffit pas. Préparer une ou deux streets et éviter de miser petit par habitude pour ensuite abandonner une quantité disproportionnée d'équité face à un shove.

## 15 à 20 BB

À 18 BB, l'open non all in est souvent plus naturel pour préserver une range large et des options postflop. Le shove demeure possible avec certaines catégories mais son coût par rapport aux seules blindes augmente. Les As faibles suited conservent des blockers et une jouabilité ; cela ne fait pas d'eux des shoves automatiques contre une ouverture early. L'effet de domination des broadways offsuit devient décisif face aux ranges serrées.

La défense BB peut inclure des calls à prix intéressant sans chercher uniquement la confrontation all in. La SB joue hors position et ne doit pas copier la défense BB puisqu'elle ne ferme pas l'action contre un open. Les 3 bets non all in restent possibles mais engagent suffisamment pour exiger une architecture claire. Les petites paires ne peuvent pas payer une grosse relance uniquement « pour toucher brelan » : le gain potentiel plafonne avec l'effectif.

À SPR autour de 3 en pot ouvert standard, une stratégie de deux mises peut engager le tapis. Les overpairs et top pairs solides gagnent une valeur relative, mais le board et la range qui continue restent déterminants. Le check peut protéger une range et obtenir une street d'information ; il ne signifie pas que l'on a renoncé. Un joueur qui bluffe trop après check permet de transférer une partie de la value vers check call.

## 20 à 30 BB

À 27 BB, la plupart des situations non ouvertes disposent d'un postflop assez profond pour que position et réalisation d'équité pèsent fortement. Les ranges d'open ne doivent pas être recopiées depuis 100 BB ni compressées en push fold. Les broadways solides et les suited Ax restent polyvalents ; les faibles connecteurs ont moins d'implied odds que deep, surtout face à un gros sizing hors position.

Les 3 bets de value doivent identifier ce qui paie de moins bon. Une stratégie plus linéaire convient quand les calls adverses sont fréquents ; une partie polarisée peut profiter à un adversaire qui open fold trop. Les 4 bets deviennent souvent des shoves par la géométrie, mais il faut comparer le tapis au montant du 3 bet. À 27 BB face à un petit 3 bet, un call IP peut conserver une option que le shove détruirait.

Le SPR d'environ 4,5 dans l'exemple 2,5 BB rend naturelle une planification sur deux ou trois streets. Une grosse mise flop peut réduire la river à une formalité ; elle a donc un coût stratégique même avec une bonne main. Réserver les gros montants aux mains et textures qui les justifient. Les bluffs doivent conserver assez d'équité ou de levier pour ne pas simplement payer la curiosité adverse.

## 30 à 40 BB

La profondeur permet davantage de calls IP contre les relances, mais ne rend pas toutes les mains spéculatives rentables. Les suited broadways supportent mieux de nombreuses turns que les petites cartes offsuit. Les petites paires se défendent parfois pour leur showdown et leurs branches agressives, pas uniquement pour toucher un set. Face à des squeezers derrière, réévaluer chaque cold call.

Un 3 bet à 8 ou 9 BB laisse un pot déjà gros relativement aux 35 BB initiaux. Le 4 bet bluff non all in qui voudrait fold ensuite peut offrir un prix trop favorable au shove. Montrer les nombres avant de prescrire un montant ; les repères 100 BB du manuel initial ne doivent pas être transférés ici. Un call de 3 bet IP peut être préférable à un 4 bet automatique lorsqu'il conserve des mains dominées dans la range adverse.

Postflop, certaines overpairs peuvent construire une ligne d'engagement en deux streets ; d'autres demandent contrôle selon la texture. Une main comme QQ sur A K x a changé de rôle malgré le tapis intermédiaire. Les bets de protection conservent une utilité, mais une grosse mise qui ne fait continuer que mieux a peu de sens sans folds compensatoires. La fold equity augmente lorsque le montant menace une part significative du tapis sans être offert à un prix de call dérisoire.

## 40 à 60 BB

À 45 BB, l'arbre commence à ressembler à celui du cash classique mais ses engagements diffèrent. Les 3 bets OOP peuvent produire un SPR nettement inférieur à celui d'un pot ouvert à 100 BB. Les 4 bets non all in nécessitent une taille plus basse que les 21 à 25 BB habituels à 100 ; les mains censées 4 bet fold doivent pouvoir le faire rationnellement.

La position renforce les suited connectors et les broadways pouvant supporter plusieurs streets, sans abolir la domination. Les petites paires peuvent call certaines ouvertures mais perdent de la valeur contre gros 3 bet et ranges qui ne donnent pas leur tapis avec une paire. Construire une range de call contenant des mains solides évite qu'elle ne soit automatiquement capée.

Postflop, préparer deux ou trois mises selon le pot initial. Dans un pot 3 bet à faible SPR, une top pair forte peut être une main de value substantielle ; dans un single raised pot multiway, elle peut ne viser qu'une street. Séparer ces scénarios empêche le raccourci « 50 BB = toujours stack off top pair ». Les turns qui déplacent l'avantage de nuts demandent un changement de fréquence et de taille, pas seulement une continuation de l'agression initiale.

## 60 à 100 BB

C'est la zone la plus proche du manuel source. Les tableaux 100 BB servent de repères de formation, non de certificats GTO et non de solution recalibrée sans rake. L'open à 2,2 à 2,5 BB en position et 2,5 à 3 BB SB est une architecture possible. Conserver des calls et des 3 bets dont la composition dépend des positions, du sizing et de la présence d'adversaires derrière.

UTG contre HJ reste structurellement plus fort que BTN contre SB. La même AQo ou 99 n'a donc pas une action fixe indépendante du matchup. Les 4 bets polarisés peuvent inclure des blockers, mais un blocker ne suffit pas à lui seul à rentabiliser le bluff. Les suited connectors possèdent une meilleure réalisation IP, surtout quand les adversaires permettent de voir des turns sans pression excessive.

Les pots ouverts laissent souvent plusieurs streets, les pots 3 bet et 4 bet beaucoup moins. La river exige une vraie sélection des bluff catchers et des bluffs selon leurs blockers. Une top pair n'est pas automatiquement un tapis et une overpair n'est pas automatiquement trois mises. Revenir aux ranges qui continuent et à la géométrie du pot.

## 100 à 150 BB

À 120 BB, conserver les principes 100 BB mais réévaluer le coût des branches all in. Un 5 bet shove de 120 BB n'est pas identique à celui de 100 : le prix du bluff et la valeur d'un call changent. Les mains suited pouvant faire les nuts gagnent une valeur relative et les offsuit dominés peuvent subir davantage de reverse implied odds.

La profondeur donne de la marge pour call IP des mains jouables sans chercher un pot énorme. Elle ne justifie pas tous les calls OOP : le joueur en position contrôle mieux les mises futures. Adapter les 3 bets OOP pour ne pas offrir une réalisation trop bon marché, mais ne pas gonfler aveuglément le pot avec une range incapable de supporter un 4 bet.

Dans l'exemple standard à 120 BB, SPR dépasse 21. Construire le tapis sur trois streets demande une vraie intention de polarisation ; des petits bets successifs ne suffisent pas. Les mains moyennes apprécient souvent un check sur une street. Les draws non nuts exigent une vigilance accrue car « toucher » peut faire perdre plus cher. La profondeur augmente la valeur de la position et du choix des runouts favorables, pas seulement la taille possible des bluffs.

## 150 à 200 BB

La séparation entre force absolue et force d'engagement devient plus visible. AA reste une excellente main préflop mais ne garantit pas que chaque ligne de cinq relances soit profitable contre toute range. Les ranges très fortes qui poursuivent de gros pots demandent une étude spécifique ; ne pas transformer la prudence deep en fold automatique de premiums.

Les stratégies préflop peuvent intégrer plus de calls IP et moins de gros shoves prématurés que le modèle 100 BB. Les 4 bets doivent préserver une géométrie compatible avec la range et la position. Les petites paires ont des implied odds potentielles plus hautes, compensées par le risque de set contre set et le refus adverse de payer trois streets. Une règle fixe « vingt fois le call derrière suffit » manque de ces conditions.

Postflop, distinguer nuts absolues, nuts actuelles vulnérables et mains simplement fortes. Deux paires sur une texture connectée ont une valeur différente d'un brelan sur un board sec. Les overbets peuvent exploiter un avantage de nuts réel ; elles deviennent coûteuses lorsque la line adverse conserve des slowplays. Les checks de mains fortes empêchent de déclarer trop vite une range adverse capée.

## 200 à 300 BB

Les cartes qui font des nuts stables gagnent en importance. Une couleur basse peut subir une couleur supérieure dans un pot énorme ; un petit straight peut se retrouver au mauvais bout d'un runout. Les suited Ax et les mains connectées hautes possèdent des propriétés précieuses mais ne doivent pas toutes être 3 bet ou call au même rythme. La jouabilité ne remplace pas les pot odds.

Préflop, une stratégie de relances gigantesques avec des mains moyennes retire la flexibilité offerte par la profondeur. Utiliser les sizings pour refuser une réalisation trop facile et créer de la value, avec un plan contre la relance suivante. Réévaluer les 5 bets non all in lorsqu'ils existent, sans inventer une range équilibrée exhaustive. Une absence de référence exacte impose d'annoncer que les frontières ne sont pas résolues.

Postflop, chaque street doit préserver suffisamment de mains fortes dans les checks. La pression maximale avec toute la range devient vulnérable aux raises. La fold equity dépend de la distribution adverse et de son aptitude à lâcher une grosse main, pas d'une intimidation abstraite. Contre un récréatif qui ne fold jamais une couleur, davantage de profondeur peut justifier de très grosses mises de value avec une couleur supérieure et beaucoup moins de bluffs.

## Plus de 300 BB

Cette zone n'a pas de plafond universel et ne peut être couverte par une seule stratégie à 350 BB. Nommer l'effectif précis, la position, la taille de chaque relance et l'expérience observée du joueur dans les gros pots. À 500 BB, une relance river qui vaut 200 BB dépasse l'engagement total d'une main standard 100 BB ; copier ses seuils est injustifié.

La priorité préflop est de conserver des ranges suffisamment solides et de comprendre qui bénéficiera de la position. Les faibles offsuit qui font une paire dominée peuvent devenir des erreurs coûteuses. Les suited connectors ne sont pas tous interchangeables : hauteur des couleurs, hauteur des quintes et couverture des boards comptent. Les bluffs à blockers restent soumis à une probabilité de fold crédible et au prix investi.

Postflop, planifier les grosses branches à partir de la river, conserver des protections dans les checks et réviser les engagements quand une carte déplace les nuts. Une top pair peut encore value bet petit ou moyen sans vouloir jouer 400 BB. Une main forte peut accepter une ligne de bet fold si les raises adverses sont documentés exclusivement très forts. Sans référence détaillée et sans données fiables, proposer une ligne robuste, expliciter les alternatives et refuser toute prétention à l'optimalité mathématique.

# Flop et construction des ranges

## Décrire les deux distributions

L'agresseur préflop possède souvent plus de premiums, mais la range qui le paie peut détenir davantage de petites paires, doubles paires ou quintes sur certains boards. Avant de c bet, classer hauteur, connectivité, couleurs, cartes appariées et nombre de joueurs. Comparer les ranges réelles du matchup : BB face à BTN conserve davantage de mains basses qu'un caller HJ contre UTG. Une texture seule ne dicte pas un montant.

Sur A72 rainbow après BTN open et BB call, BTN conserve de nombreux Ax forts et BB beaucoup de mains ayant raté. Un petit bet peut prendre de la value, nier de l'équité et faire folder pour peu de risque. Il n'en découle pas que chaque combo de BTN doit miser. Les Ax faibles peuvent parfois contrôler le pot ; des mains sans backdoor peuvent préférer abandonner ; des checks de mains fortes protègent l'ensemble.

Sur 987 avec deux cartes d'une couleur, BB possède souvent une meilleure couverture de deux paires et quintes qu'un ouvreur early. L'overpair conserve une bonne équité mais supporte mal toutes les branches de raise et de runout. Plus de checks et une range de bet mieux sélectionnée sont des heuristiques naturelles. Affirmer que BB a « toujours les nuts » serait toutefois faux si sa défense préflop était très serrée ou fortement relancée.

## Rôles des mains

Les mains très fortes veulent extraire de la value et construire le pot, parfois immédiatement sur une texture vulnérable. Les mains moyennes cherchent value/protection contre moins bien sans s'isoler contre mieux. Les draws robustes peuvent miser ou relancer grâce à leur équité et leur fold equity. Les mains faibles avec backdoors peuvent constituer des bluffs de petit prix ; celles qui ne bloquent rien d'utile et ne peuvent presque jamais poursuivre sont de bons abandons.

Cette classification est relative aux ranges. KQ sur K83 n'est pas la même value contre un call BB large que contre un cold call UTG très fort en pot 4 bet. Une paire moyenne peut encore bénéficier d'un bet si des overcards paient ou foldent assez ; elle peut préférer check si les calls sont tous supérieurs et les relances fréquentes. Ne pas justifier chaque bet par « protection » sans nommer les mains que l'on fait payer ou abandonner.

## Taille et fréquence sans fausse précision

Un petit sizing, par exemple quart à tiers du pot, se justifie quand beaucoup de mains veulent miser et que la range adverse supporte mal même ce prix. Une grosse mise, par exemple deux tiers à pot, demande davantage de value forte et de semi bluffs, ou une erreur adverse précise. Le choix reste conditionnel : les repères ne sont ni des frontières de GTO ni des fréquences exactes.

Contre un adversaire qui paie presque tous les petits bets avec une range faible mais fold tout sauf très fort à gros prix, un petit value bet peut gagner plus qu'un gros. Contre une calling station inélastique qui conserve beaucoup de moins bonnes mains à tout montant raisonnable, miser plus cher en value peut augmenter les gains et réduire les bluffs inutiles. Les observations doivent porter sur des textures et montants comparables.

## Checker avec une intention

Un check IP permet de réaliser gratuitement de l'équité et de protéger des mains incapables de supporter un raise. Il peut aussi abandonner une occasion de value ou laisser une carte favorable à l'adversaire ; le check n'est donc pas universellement prudent. Un check OOP exige un plan contre la mise : call, raise ou fold selon le combo et la taille. Checker toutes les mains faibles et miser toutes les fortes rend la range de check vulnérable.

Des overpairs sur 765 dans un pot 3 bet peuvent checker pour contrôler les branches et soutenir une défense, surtout lorsque le caller possède des mains très connectées. Cela ne veut pas dire que miser AA serait toujours mauvais ni qu'il faut check call n'importe quel montant. La couleur de l'As, les cartes du board et le ratio pot/tapis déterminent la suite.

## Face au c bet

Reconstituer la range de mise, le montant et les turns à supporter. Contre un quart pot, beaucoup de mains possèdent le prix brut mais ne réaliseront pas toute leur équité. Face à pot, la défense requiert en général davantage de robustesse, une bonne interaction avec les ranges ou une option de raise. Ne pas appliquer seulement la pot odds terminale à un flop où deux mises restent possibles.

Les check raises combinent value et bluffs qui profitent d'équité ou de blockers pertinents. Brelans, deux paires et draws forts peuvent être des candidats selon le board. Une paire faible sans amélioration robuste peut préférer call petit, fold gros ou occasionnellement devenir bluff si la range adverse est vulnérable ; aucune de ces actions ne doit être automatique. Contre un joueur qui ne fold presque jamais, retirer les check raise bluffs les plus faibles et renforcer la value.

## Monotones et boards pairés

Sur un board monotone, une petite mise peut extraire de la value ou dénier de l'équité, mais les cartes de couleur changent radicalement les blockers. Détenir l'As de la couleur ne fait pas déjà une couleur avec une seule carte assortie en main sur trois cartes communes : cela donne un tirage maximal si la main ne possède pas une seconde carte de cette couleur. Décrire exactement la main plutôt que parler vaguement de « nut flush ».

Sur un board pairé, les trips et fulls potentiels sont distribués selon les défenses préflop. Un petit bet fréquent peut être plausible si l'agresseur possède beaucoup d'overpairs et le défenseur beaucoup d'air, mais une paire basse au board peut aussi favoriser des défenses BB larges. Préserver les checks et regarder les turns qui modifient la hiérarchie. La réduction apparente du nombre de combos forts ne suffit pas à justifier trois barrels avec toute la range.

## Plan pour les turns

Avant de miser, identifier cartes améliorant sa main, cartes renforçant sa range, cartes qui améliorent plutôt l'adversaire et blanks. Une main avec backdoor couleur peut devenir un semi bluff fort sur certaines turns et un abandon sur d'autres. Une top pair peut prendre deux streets sur runout calme puis check si une carte connecte les draws. Préparer ces branches évite de décider ensuite seulement parce que l'on a déjà misé.

# Turn et révision de la stratégie

## Reconditionner après le flop

Une range ayant call flop est plus concentrée que la range préflop. Elle a perdu des mains qui foldent et parfois des mains très fortes qui auraient relancé. Il faut toutefois conserver les slowplays possibles. Le deuxième barrel ne rencontre donc pas le même mélange de mains que le premier. Un joueur qui fold souvent flop peut arriver turn très fort ; déduire « il fold beaucoup donc je continue tous les turns » serait une erreur.

Classer la carte nouvelle selon son effet sur les deux distributions. Une overcard peut améliorer les bluffs du relanceur et faire pression sur les paires adverses. Une petite carte connectant 987 peut déplacer les nuts vers le défenseur. Une carte de couleur peut compléter de nombreux draws mais aussi réduire les bluffs disponibles. Une doublette peut renforcer certains fulls tout en laissant des bluff catchers stables. Chaque catégorie doit être reliée à la range issue du flop.

## Continuer avec quelles mains

Les mains fortes capables d'être payées par moins bien restent des bets de value. Les mains moyennes peuvent préférer check pour protéger la range et limiter l'exposition à un raise. Les semi bluffs ayant gagné de l'équité, des blockers de value ou de bons runouts river peuvent continuer. Les mains qui bloquent surtout les folds et ne possèdent ni équité ni carte favorable à venir sont de bons abandons.

Exemple : après c bet sur K83 rainbow et call, une turn apportant une seconde carte d'une couleur peut transformer A5 suited correspondant à cette couleur en draw. Ce combo dispose d'une meilleure capacité à continuer qu'un A5 offsuit sans draw. Il ne faut pas en déduire que le draw doit toujours barrel : un adversaire qui check raise beaucoup ou une range de call très forte peut augmenter la valeur du check. Le semi bluff combine deux moteurs mais ne rend pas chacun positif isolément.

## Sizing et concentration des ranges

Une turn qui laisse au relanceur une forte densité de nuts et au défenseur beaucoup de bluff catchers peut permettre un sizing polarisé important. Un petit sizing conserve davantage de calls faibles et peut valoriser une range plus large. Choisir grand parce que la carte « fait peur » ne suffit pas : les mains censées payer de moins bonnes et les mains censées folder de meilleures doivent être identifiées.

Préparer le montant restant river. Une grosse mise turn peut laisser un shove petit qui offre un prix excellent aux bluff catchers ; une petite mise peut laisser un overbet final qui demande une range nettement plus forte. Si l'objectif est trois streets de value avec une main très forte, construire une géométrie cohérente. Avec une main de deux streets, conserver un check peut être plus naturel que réduire artificiellement chaque mise.

## Delayed c bet et probe

Après check flop de l'agresseur, la turn peut offrir un delayed c bet IP ou un probe OOP. Les ranges de check ne sont pas automatiquement faibles : certains adversaires y conservent top pairs et traps. Comparer les textures, les sizings et les showdowns observés. Un check back systématiquement faible documenté justifie plus de probes avec des mains qui peuvent faire folder mieux ou valoriser contre moins bien.

Si l'agresseur check back une main moyenne, il doit prévoir quelles mises turn et river il paiera. Un check destiné à contrôler le pot ne signifie pas call toutes les relances ensuite. Les cartes qui déplacent la hiérarchie exigent parfois un fold avec une main encore visuellement forte. Inversement, un adversaire qui attaque exagérément les checks peut rendre check call avec une main solide supérieur à un petit value bet, à condition que cette tendance soit réelle.

## Exploit du float puis fold

Une séquence répétée call flop puis fold turn peut ouvrir des seconds barrels, mais la preuve doit comparer mêmes positions, familles de boards et montants. Dix huit folds sur vingt cinq occasions ne prouvent pas à eux seuls une faiblesse : si les turns étaient toutes mauvaises pour sa range ou les mises énormes, ces folds peuvent être cohérents. L'adaptation commence par les combos qui gagnent de l'équité et ceux qui bloquent les continues ; elle ne devient pas une permission de barrel toute la range.

Définir le retour à la référence : davantage de raises turn, réduction des folds à montant comparable ou modification du profil observé. Les résultats de quelques gros pots ne suffisent pas pour conclure à un contre ajustement. Il faut observer le comportement plutôt que croire que Villain « en a marre ». La discipline de mesure évite qu'un exploit plausible se transforme en emballement.

## Défendre la turn

Réévaluer les outs propres et les reverse implied odds. Un tirage couleur non max peut toucher et rester perdant ; une quinte peut compléter une couleur ou une quinte supérieure. Les outs ne sont donc pas toujours des gains nets. Face à un all in, le calcul d'équité contre range et pot odds peut devenir terminal ; face à une mise laissant une river, la réalisation d'équité reste essentielle.

Les raises turn sont coûteux et rencontrent une range plus forte que les raises flop. Ils demandent une value cohérente et des bluffs bien sélectionnés. Contre une range très forte qui ne fold pas, un draw qui manque le prix du call ne devient pas automatiquement un raise rentable. Expliquer séparément l'équité quand payé et la fold equity nécessaire ; si les deux manquent, fold peut être la meilleure préférence pratique.

# River et décisions terminales

## Reconstruire avant de compter

À la river, le board est fixé ; les draws qui ratent ne possèdent plus d'équité contre une main qui les bat. Cette simplification rend les calculs plus directs mais n'élimine pas l'incertitude sur les ranges. Partir des mains ouvertes préflop puis retirer celles qui auraient fold, check ou raise autrement avec une probabilité raisonnable. Une main possible sur le board n'est pas forcément présente à ce nœud.

Compter les combos de value plausibles, les bluffs naturels et les candidats transformés en bluff. Ajuster par les cartes de Hero et du board. Des fréquences d'arrivée différentes exigent des pondérations : six combos possibles ne valent pas six combos joués ainsi à coup sûr. Sans données pour les pondérations, présenter une analyse de sensibilité plutôt qu'un nombre décoratif.

## Value et thin value

Un value bet cherche des calls qui produisent plus de gain que le check et les alternatives. Pour un bet simple payé par une range et sans raise, être devant plus de la moitié de cette range est une intuition utile pour la composante payée, mais le choix complet inclut les folds, les bluffs induits par check et les réactions de raise. Une main qui gagne souvent au showdown peut encore ne pas obtenir assez de calls moins bons pour miser cher.

Thin value signifie extraire une marge contre des calls légèrement inférieurs. Contre un joueur qui paie toutes ses deuxièmes paires mais relance rarement sans très fort, top pair peut parfois value bet puis fold à un gros raise. Il n'y a aucune contradiction : le bet et le raise adverse rencontrent deux distributions différentes. Ne pas « rester cohérent » en callant un raise qui détruit la rentabilité initiale.

Adapter le montant à l'élasticité. Si 30 % pot est payé par de nombreux bluff catchers et 100 % seulement par mieux, la petite mise peut gagner davantage. Si un joueur paie presque aussi souvent pot avec ses top pairs, une value forte profite du grand montant. Une observation à un autre board ou contre un autre joueur est un indice limité, pas une mesure de cette élasticité.

## Bluffs et blockers

Sélectionner des mains qui possèdent peu de showdown value, retirent des calls forts et laissent disponibles les folds adverses. Le blocker utile dépend du runout. Sur une couleur complétée, l'As de cette couleur peut retirer des nut flushes. Sur une couleur ratée, posséder sa carte peut au contraire retirer des draws que l'adversaire aurait abandonnés. Le même As n'est donc pas un argument uniforme.

Un bluff à gros montant suppose une histoire de value crédible dans la range de Hero et assez de folds adverses. L'adversaire n'est pas obligé de croire une représentation ; il paie avec une range. Si sa stratégie observée sous défend les gros montants, certains bluffs supplémentaires deviennent plausibles. S'il paie trop, diminuer les bluffs même s'ils possèdent d'excellents blockers. Le blocker améliore une candidature, il ne remplace pas le moteur de fold equity.

Dans un modèle river polarisé où les mains de value gagnent toujours, les bluffs perdent toujours quand payés et le défenseur possède des bluff catchers purs, l'indifférence du call exige une fraction de bluffs B/(P+2B) parmi les mises. Cela correspond au ratio bluffs/value B/(P+B). Avec une mise pot, la fraction est un tiers, le ratio un bluff pour deux value. Ne pas inverser fraction et ratio, ni appliquer ces identités à une range où des mises de thin value perdent contre certains calls ou où un raise reste stratégique.

## Bluff catch

La question n'est pas « ma main est elle belle ? » mais « gagne t elle assez souvent contre la range qui mise à ce prix ? ». Contre un pot bet dans 100, Hero paie 100 pour un pot final de 300 : il lui faut plus d'un tiers d'équité pour un call strictement positif. Si son bluff catcher bat tous les bluffs et perd contre toute la value, la proportion de bluffs dans la range adverse doit dépasser un tiers. Un nombre élevé de draws ratés ne prouve pas qu'ils sont misés.

Choisir les bluff catchers en retirant de la value et en laissant les bluffs. Deux mains de même paire peuvent différer par leur couleur ou kicker. Il faut toutefois comparer des combos présents dans la range de Hero et capables d'avoir suivi les actions ; ne pas sélectionner une main imaginaire que Hero aurait normalement fold avant la river.

Face à une line observée sous bluffée, fold plus peut augmenter l'EV. L'étiquette « passif » seule ne prouve pas zéro bluff. Plusieurs showdowns identiques renforcent un modèle mais les mains montrées ne sont pas un échantillon aléatoire de toutes les mises : les bluffs gagnants sans showdown restent invisibles. Pondérer cette sélection avant une adaptation extrême.

## Raises river

Un raise de value demande des calls moins bons ; relancer une bonne main « pour savoir » ne possède pas de justification économique. Un bluff raise doit faire folder assez de la range qui a déjà misé et tenir compte de la possibilité de re raise. Deep, son prix peut être immense. Les bloqueurs de nuts et l'image des ranges comptent, mais une range adverse inélastique peut rendre le bluff très coûteux.

Pour calculer le call d'un raise, employer le coût additionnel réel, pas la taille totale du raise. Si le pot est 20, Hero mise 10, Villain relance à 40 au total, le pot avant décision Hero est 70. Hero a 30 à ajouter pour un pot final de 100 : le seuil est 30 %. Utiliser 40/(20+80) donnerait 40 % et confondrait les investissements. Cet exemple est terminal et sans rake ; il ne présume pas la range de Villain.

## Choisir entre actions proches

Lorsque bet et check sont plausibles mais qu'aucune référence exacte ne départage leurs EV, expliquer le rôle de chacun. Par exemple check réalise la showdown value et induit certains bluffs, petit bet cherche des calls inférieurs et grand bet polarise. Donner une préférence conditionnelle selon les ranges et le profil, sans inventer un écart de 0,03 BB. Une analyse honnête des facteurs décisifs sert mieux la décision qu'une fréquence prétendument précise.

# Choisir les montants

## Le montant sert une range

Le sizing doit identifier ce qu'il accomplit : extraire des calls dominés, faire abandonner de l'équité, faire folder mieux, construire le tapis avec des mains fortes ou conserver un prix favorable à une range large. Une grosse mise n'est pas intrinsèquement plus agressive ou meilleure ; une petite mise n'est pas intrinsèquement faible. Comparer les réactions qu'elles provoquent.

L'élasticité mesure comment une range adverse change quand le prix change. Un joueur qui paie 30, 60 ou 90 avec pratiquement les mêmes mains peut être exploité en value par un prix supérieur, sous réserve de la fréquence des raises et de la range qui paie. Un joueur qui abandonne autant à 25 qu'à 75 peut offrir un bluff de moindre coût. Ces comparaisons nécessitent des situations réellement similaires ; un fold face à pot sur couleur complétée ne mesure pas sa réaction à petit bet sur board sec.

## Repères et engagements

| **Branche approximative 100 BB** | **Point de départ du manuel source** | **Contrôle à effectuer** |
| --- | --- | --- |
| Open hors SB | 2,2 à 2,5 BB | Joueurs derrière, défense attendue, absence de limp |
| Open SB | 2,5 à 3 BB | Jeu OOP, présence éventuelle de limps dans la stratégie |
| 3 bet IP vs 2 à 2,5 BB | 7 à 8 BB | Montant légal, réponse au 4 bet, range de call adverse |
| 3 bet OOP vs 2 à 2,5 BB | 9 à 10 BB | Réalisation IP adverse, profondeur et range poursuivante |
| 4 bet IP | 18 à 22 BB | Taille réelle du 3 bet et tapis restant |
| 4 bet OOP | 21 à 25 BB | Même contrôle, géométrie postflop, branches de shove |

Les repères ne sont pas universels, ni transposables à 12 ou 300 BB. Une ouverture à 5 BB demande une autre échelle. Un joueur short peut ne laisser aucun espace pour une relance non all in raisonnable. La taille minimale légale dépend de l'incrément de la dernière relance complète, pas seulement d'un multiple arbitraire du pot.

## Géométrie sur plusieurs streets

Si deux joueurs misent et paient une fraction x du pot sur chacune de n streets, sans rake ni relance, le pot est multiplié par (1+2x)^n. Pour jouer un tapis restant S à partir d'un pot P avec des fractions identiques, le pot final est P+2S ; donc x = ((1+2S/P)^(1/n)-1)/2. C'est une identité de construction et non une preuve que ces montants maximisent l'EV.

Exemple : P=10 BB et S=30 BB, soit SPR 3. Deux mises géométriques demandent x=(racine de 7-1)/2, environ 82,29 % pot. Une première mise de 8,23 fait passer le pot à 26,46 et laisse 21,77 ; la deuxième mise de 21,77 représente la même fraction et engage le tapis. Une main de value peut préférer une autre séquence si un petit bet flop attire davantage de calls ou si certaines turns changent fortement la range.

À l'inverse, trois mises de demi pot multiplient le pot par huit, mais l'investissement cumulé de chaque joueur n'est pas simplement 1,5 fois le pot initial. Avec P=10, les mises sont 5, 10 puis 20, soit 35 BB par joueur. Les décisions doivent suivre le pot actualisé. Cette discipline évite de laisser par surprise un shove river disproportionné.

## Petites mises et gros montants

Les petits sizings sont souvent compatibles avec une gamme large de mains sur boards où l'adversaire manque beaucoup de continues robustes. Ils peuvent protéger une main moyenne à coût modéré mais offrent aussi un prix intéressant aux draws. Un sizing moyen conserve un compromis entre value et déni. Les gros bets et overbets demandent des ranges plus polarisées, une asymétrie de nuts ou un exploit d'élasticité documenté.

Une range adverse dite capée peut contenir des traps ; il faut identifier ce qui les retire réellement de sa ligne. Si Villain check systématiquement ses nuts au flop, son check back n'autorise pas une overbet automatique sur chaque turn. De même, l'overbet avec un bluff sans équité doit dépasser son seuil de folds : 150 % pot exige 60 % de folds dans le modèle terminal. Si l'information disponible ne permet pas de l'estimer, la rentabilité n'est pas démontrée.

## Mains de deux streets et trois streets

Une main de trois streets peut chercher à construire tôt, mais certaines textures imposent des checks ou de petits montants. Une main de deux streets peut choisir bet flop check turn bet river ou check flop bet turn bet river selon les ranges. Miser petit sur chaque street n'est pas nécessairement mieux : cela peut laisser réaliser trop d'équité et manquer de la value contre des calls inélastiques.

Ne pas choisir un sizing selon la peur de perdre. Les mêmes règles de range valent après une mauvaise session. Si une mise plus grosse n'a aucun call inférieur crédible ni fold supérieur suffisant, elle a probablement un mauvais objectif. Si une mise plus petite sacrifie une grosse quantité de value à un adversaire qui paie volontiers, la prudence apparente peut coûter cher.

# Profils adverses et adaptations étayées

## Mesurer des opportunités pertinentes

VPIP mesure l'entrée volontaire, PFR les relances préflop et RFI les ouvertures quand personne n'est entré. Un VPIP global ne décrit pas une range UTG précise. Un 3 bet global mélange BB contre BTN et HJ contre UTG. Le fold au 3 bet dépend du sizing, des positions et de la range d'ouverture. Les stats c bet et fold au c bet dépendent des ranges arrivant à chaque street. WTSD et WSD subissent la sélection des chemins et des showdowns.

Compter le dénominateur. Une fréquence de 70 % sur dix opportunités peut provenir de sept folds ; elle est très incertaine. La même fréquence sur cent opportunités est plus informative, mais pas forcément comparable si le joueur a changé de limite ou de stratégie. Un intervalle binomial ne corrige pas un mélange de positions et de textures. Il n'existe pas un nombre magique de mains rendant tout read fiable.

La qualité qualitative importe : montrer un bluff dans une branche inhabituelle prouve que ce bluff existe, pas sa fréquence. Voir huit raises river de value n'établit pas que tous les raises river sont de value, car les bluffs non payés ne sont pas montrés. Une série de calls faibles à gros prix peut toutefois soutenir l'hypothèse d'inélasticité si les situations sont proches. Associer des observations de nature différente avec prudence.

## Les six éléments obligatoires de l'exploit

* Nommer la tendance précisément, par exemple « BB abandonne trop au 3 bet de SB après un open BTN dans ces montants », plutôt que « joueur faible ».
* Décrire les preuves : opportunités, montants, positions, showdowns et ancienneté. Si elles ne sont pas fournies, l'hypothèse reste une possibilité, pas un fait.
* Identifier la faiblesse stratégique : trop de folds immédiats, trop de calls dominés, range de raise insuffisamment bluffée ou check faible.
* Proposer l'adaptation avec les catégories de mains et les montants pertinents. Commencer par les meilleurs candidats plutôt que toute la range.
* Expliquer le mécanisme d'EV : gains directs plus fréquents, value supérieure contre les calls, pertes évitées ou bluffs induits. Sans calcul complet, annoncer une direction plausible et non un gain chiffré.
* Fixer la condition de retour à la référence : changement des folds, apparition de bluffs, nouvelle taille ou contexte non comparable. Réduire l'écart si la preuve se dégrade.

## Loose passif et calling station

Un grand écart VPIP/PFR, beaucoup de limps et des calls faibles observés peuvent indiquer un profil loose passif. La réponse naturelle consiste à isoler davantage en value, utiliser la position, éviter les bluffs sans équité et chercher plus de value lorsque des mains dominées paient. Un joueur passif préflop peut pourtant bluffer river ; la passivité n'est pas une preuve universelle d'absence de bluff.

Contre un joueur qui paie trop, les mains qui font top pair solide gagnent souvent par rapport aux offsuit dominés. Des montants plus gros peuvent être rentables si la range de call change peu. Ne pas croire que « mauvais » signifie capable de payer 200 BB avec toutes les paires. La profondeur modifie ce qu'il a réellement déjà montré. Revenir à une stratégie moins orientée value si ses folds augmentent ou si les raises deviennent plus agressifs et bluffés.

## Joueur serré et sous bluffeur

Une ouverture rare observée en early position renforce la range préflop attendue. Réduire les 3 bet bluffs qui dépendent de beaucoup de folds et éviter les calls dominés à mauvais prix peut être cohérent. Si ses blindes sont excessivement défendues ou si son comportement postflop est différent, ne pas étendre le read à toutes les branches. Un joueur serré peut très bien défendre correctement BB.

Face à une line river documentée très orientée value, sélectionner davantage de folds parmi les bluff catchers peut gagner. La MDF ne force pas les calls contre une stratégie sous bluffée. La condition d'arrêt est l'apparition répétée de bluffs pertinents ou un changement de range de value, pas la perte d'une main isolée après un fold. La direction de l'exploit reste robuste seulement tant que la preuve reste comparable.

## Joueur agressif et maniac

Des relances nombreuses avec mains faibles montrées, des bets excessifs sur plusieurs streets et des sizings incohérents peuvent soutenir un modèle agressif. Pour l'exploiter, conserver des mains fortes dans les checks, laisser certains bluffs continuer et réduire les bluffs qui ne feront rien folder. Élargir les bluff catches exige encore de battre une proportion suffisante de sa range au prix donné.

Un taux de c bet élevé ne prouve pas un taux de bluff river élevé : l'adversaire peut miser flop très large puis abandonner toutes ses mains faibles. Identifier où son excès se produit. Contre un 3 betteur large qui fold beaucoup au 4 bet, les blockers peuvent profiter. Contre un 3 betteur large qui shove sans retenue, davantage de 4 bet bluffs serait incohérent ; il faut resserrer les bluffs et revoir la value qui peut poursuivre.

## Régulier attentif et contre ajustement

Un régulier peut remarquer des probes ou des 3 bets supplémentaires et défendre plus. Les premières déviations doivent conserver des mains capables de supporter cette réponse. Surveiller fréquences pertinentes et showdowns plutôt que supposer qu'il a « compris ». Si les folds diminuent à montant constant, retirer les bluffs les plus faibles et préserver une range de value adaptée. Si les raises augmentent avec des bluffs montrés, les traps et bluff catches peuvent gagner en valeur.

La référence reste utile car les informations sont incomplètes et les adversaires changent. Une adaptation extrême peut maximiser une meilleure réponse à un modèle précis tout en perdre beaucoup si le modèle est faux. La prudence stratégique consiste à proportionner la déviation à la preuve. Elle ne consiste ni à refuser toute exploitation ni à transformer une impression en certitude.

## Fiche mentale de décision

Une fiche exploitable tient en quelques phrases : « Dans ce matchup et à cette taille, le joueur a montré ce comportement sur ces opportunités. Cela laisse trop de telle catégorie ou abandonne trop de telle autre. J'ajoute/retire ces candidats et conserve ce montant. Je reviens à la référence si cette réaction change ou si le contexte s'éloigne. » Cette fiche sépare les données de la recommandation et rend les erreurs de modèle visibles.

# Multiway et pots relancés

## Multiway

À trois joueurs, une mise doit souvent traverser deux ranges avant de gagner sans showdown. Même si chacun fold parfois, la probabilité que tous foldent peut être nettement inférieure à celle d'un duel. Ne pas multiplier mécaniquement deux pourcentages si les décisions sont dépendantes ou si l'ordre d'action modifie les ranges. Le joueur derrière peut raise ; le premier défenseur ne ferme pas l'action.

La force nécessaire à value bet tend à augmenter car plusieurs distributions peuvent contenir une meilleure main. Une top pair peut encore value petit contre des calls faibles mais veut rarement gonfler toutes les branches. Sur Ts9s7d après HJ open et calls CO/BB, AKo sans pique ne possède ni paire ni draw couleur ; le check est une préférence heuristique robuste. Une tentative de représenter une overpair doit faire folder plusieurs ranges bien connectées et demande une preuve particulière.

Les draws aux nuts sont précieux parce qu'ils peuvent gagner de gros pots contre des mains inférieures. Les draws dominés, notamment petites couleurs, subissent davantage de reverse implied odds. Les pot odds immédiates sont parfois bonnes, mais un joueur derrière peut relancer et détruire le prix. Expliquer ce risque au lieu d'annoncer que « multiway = implied odds donc call ».

Les répartitions de défense ne s'obtiennent pas en appliquant MDF à chacun. Une bonne stratégie collective peut défendre différemment selon positions et ranges, et la mise peut avoir une équité résiduelle. Face à une grosse mise et un call, la range du caller apporte de l'information : Hero doit battre deux distributions ou disposer d'un projet robuste. Le prix additionnel n'efface pas la force qu'elles représentent.

## Pots 3 bet

Un pot 3 bet réduit le SPR et concentre les ranges, mais sa composition varie considérablement. SB 3 bet contre BTN peut contenir des mains plus larges que HJ 3 bet contre UTG. Le caller peut conserver AA ou AK selon sa stratégie ; ne pas le déclarer capé par principe. La position permet souvent au caller de mieux contrôler les rues futures.

Sur A72 rainbow, l'agresseur peut conserver un avantage de cartes hautes ; sur 765 deux tons, le caller peut posséder davantage de paires et connecteurs que sur un board sec. AA n'est donc pas un c bet automatique à gros montant. Un check peut protéger la range et contrôler les branches, tandis qu'un bet peut extraire value/protection. Le choix demande tapis restant, couleurs et construction des deux ranges.

Le faible SPR augmente la valeur relative de certaines top pairs et overpairs, sans imposer un stack off. Si la range adverse qui relance ne contient que très fort, la force absolue de Hero peut être insuffisante. À l'inverse un adversaire qui shove des draws et des paires dominées peut permettre de poursuivre plus large. Nommer la range qui continue avant de décider.

## Pots 4 bet

Les ranges sont plus fortes et le pot peut déjà représenter une grande part du tapis. Les petits sizings postflop sont fréquents comme outil de value et de pression à faible SPR, mais ils ne constituent pas une prescription sur chaque board. Un flop A K x ne favorise pas automatiquement QQ simplement parce que Hero a 4 bet. Un board bas très connecté peut exposer des overpairs à une range de call inhabituelle mais possible.

Ne pas transférer un seuil de 5 bet shove de 100 BB à 200 BB. Les calls préflop avec premiums, les petits 5 bets et les engagements profonds changent les ranges. Sans référence spécifique, décrire les branches et les mains plausibles plutôt que prétendre les résoudre. Le premier travail reste la cohérence du pot et du SPR.

## Tapis asymétriques et side pots

Quand un short est all in et deux gros tapis poursuivent, ils peuvent se battre pour un pot secondaire. Le gain du pot principal dépend de l'équité contre le short ; gagner le side pot ne garantit pas le principal. Une mise contre le gros tapis peut lui faire abandonner de l'équité sur le principal, mais le risque engagé doit rester rentable. Les bluffs purs dans un side pot vide ont une logique différente d'un bluff heads up ordinaire et ne doivent pas être proposés sans analyse de l'ensemble.

L'effectif à nommer est donc relationnel. Un joueur avec 300 BB qui affronte deux adversaires de 20 et 180 BB dispose de deux engagements possibles. Les catégories du chapitre profondeurs orientent chaque branche, sans réduire toute la main à 20 BB. Toute réponse qui ignore ces distinctions peut produire un sizing impossible ou une justification d'EV erronée.

# Exemples commentés et exercices

Toutes les mains suivantes sont des situations pédagogiques construites, sans prétention de représenter des mains historiques ni des résultats de solveur. Les chiffres de comportement sont des hypothèses explicitement données pour l'exercice. Les préférences stratégiques sont des heuristiques sauf lorsqu'un calcul terminal dans un modèle entièrement spécifié suffit à comparer les options.

## Cas 1 Un bluff river mesurable

Pot 20 BB, tapis restants au moins 10 BB, river fixée. Hero IP détient une main qui perd toujours au showdown. Après check de BB, Hero envisage bet 10 BB. Pour le modèle de l'exercice, BB fold 40 % et call 60 %, ne raise jamais, et le check de Hero vaut zéro.

Le bluff gagne 20 quand BB fold et perd 10 quand elle call. EV = 0,40 × 20 - 0,60 × 10 = +2 BB. Le seuil est 10/(20+10)=33,33 %. Dans ce modèle exact, bet est supérieur à check. La recommandation ne prouve pas qu'une vraie BB fold 40 %, ni que 10 est le meilleur sizing parmi tous les montants. Si son taux réel tombe à 25 %, l'EV devient 5-7,5=-2,5 BB et check devient supérieur à ce bluff.

L'adaptation exploitante peut être formulée en six éléments : trop de folds à ce nœud, fréquence donnée, abandon excessif du pot, ajout de bluffs sans showdown, gain direct, retour au check ou à la référence si les folds passent sous le seuil. La rentabilité d'un modèle ne dispense pas de vérifier sa donnée centrale.

## Cas 2 Le bon prix ne prouve pas la bonne range

River, pot avant mise adverse 30 BB. Villain mise 15 ; Hero possède un bluff catcher qui gagne contre tous ses bluffs et perd contre toute sa value. Si sa range contient exactement huit combos de value et deux de bluff de poids égaux, Hero gagne 20 % du temps. Le seuil est 15/(30+30)=25 %. EV(call)=0,20×60-15=-3 BB, fold vaut zéro.

La décision est fold dans cette range spécifiée, malgré une mise de seulement demi pot. Si les mêmes huit value sont accompagnées de quatre bluffs, la fraction devient un tiers et l'EV du call est +5 BB. Les cartes bloquantes et les fréquences d'arrivée peuvent encore modifier ces comptes. L'erreur à corriger est de prendre « petit prix » pour « obligation de call » sans range.

## Cas 3 BB contre BTN et bas board

100 BB initiaux sans rake. BTN open à 2,5, SB fold, Hero BB call avec 8c8d. Pot flop 5,5, tapis restants 97,5. Flop 7s6s5h, Hero check, BTN mise 1,8 BB. Hero possède une overpair et un tirage quinte par les deux bouts : un 4 ou un 9 peut compléter une quinte, mais certains runouts de couleur compliquent la réalisation.

Call et check raise sont des options plausibles. Le call conserve des bluffs et évite de concentrer immédiatement la range adverse ; le raise peut tirer de la value/protection de paires et de draws, mais sa réponse aux 3 bets doit être prévue. Sans référence exacte ni profil, aucune fréquence d'EV n'est inventée. Une préférence pratique pour call à ce petit prix peut être expliquée par la réalisation et la conservation des bluffs, avec raise comme alternative selon range et stratégie globale.

Ce cas ne transpose pas la « prudence sur bas board » en fold de toute overpair. La main interagit fortement avec la texture. Le conseil doit reconnaître son draw au lieu de classer toutes les overpairs de la même manière.

## Cas 4 Multiway sans équité robuste

100 BB effectifs entre les joueurs. HJ open à 2,5 avec AcKd, CO call, BTN et SB fold, BB call. Pot 8 BB. Flop Ts9s7d. BB check ; HJ doit agir avec deux overcards, sans pique. La range CO et la défense BB peuvent contenir paires, doubles paires, brelans, quintes et draws solides.

Check est la préférence heuristique. HJ ne possède pas un semi bluff robuste et doit traverser deux ranges connectées. Une mise de « protection de l'initiative » ne nomme aucune source claire de gain. Des outs vers un As ou un Roi peuvent donner une paire encore battue ; les overcards ne sont donc pas six outs propres garantis. Si les deux adversaires sont documentés en overfold massif dans ce spot, l'hypothèse peut changer, mais ce read ne doit pas être inventé.

## Cas 5 Même open douze ou cent vingt blindes

BTN open à 2,5, SB fold et BB call. Pot 5,5. À 12 BB initiaux, il reste 9,5 BB, SPR 1,73. À 120 BB, il reste 117,5, SPR 21,36. Supposons Hero BTN avec AsKh sur Kc8d3h après check de BB.

Dans le premier scénario, top pair top kicker possède une valeur d'engagement relative importante ; une ou deux mises peuvent suffire à jouer le tapis selon la range adverse. Dans le second, jouer automatiquement 117,5 BB supplémentaires avec une paire contre une forte résistance n'a aucune justification générique. Un petit value bet peut être plausible dans les deux cas mais la planification des turns, des raises et du tapis est différente. Ne pas annoncer un stack off inconditionnel même à 12 BB : la range et l'action adverse comptent encore.

L'exercice montre pourquoi la profondeur effective doit précéder les recommandations de streets. Il ne prouve pas que l'ouverture de 2,5 BB soit le meilleur montant à 12 BB ; c'est un modèle de pot fixé pour isoler l'effet du tapis.

## Cas 6 Sélection de bluff catcher et tirage raté

Hero BB a défendu face à BTN. River sur Kh9h4c2s7d après deux mises payées, BTN mise encore. Comparer des bluff catchers KcQc et KcQh s'ils sont tous deux présents dans la range de Hero. Ils battent les bluffs et perdent contre les mêmes grosses mains de value du modèle simplifié.

Qh peut retirer certains tirages cœur ratés que BTN aurait bluffés, alors que Qc les laisse disponibles. Sans autre effet de blocker compensatoire, KcQc est donc un candidat de call plus intéressant. Cela reste conditionnel aux bluffs réels de BTN : s'il ne bluffe jamais ses cœurs ratés, retirer ces combos n'a pas l'effet annoncé. Le raisonnement doit identifier les mains retirées, pas invoquer « bon blocker » sans objet.

Le sizing est indispensable pour décider call ou fold ; il manque volontairement ici. Le skill doit demander ce montant ou limiter sa réponse à la comparaison relative des deux combos. Il ne doit pas donner un call précis sans le prix.

## Cas 7 Value puis fold à un raise

River, pot 20 BB. Hero possède AhQd sur AcTs7h4d2c après une ligne où Villain peut encore avoir des As moins bons. Pour l'exercice, le profil documenté paie volontiers une mise de 10 avec A9-AJ mais ne raise à 40 qu'avec deux paires ou mieux, sans bluff dans le modèle. Hero bet 10, Villain raise à 40.

Il faut ajouter 30 dans un pot qui serait 100 après call, soit 30 % d'équité nécessaire. Si AQ perd contre toute la range de raise, fold est supérieur au call. Le value bet initial peut rester rentable grâce aux calls moins bons. L'hypothèse « aucun bluff » est donnée pour le calcul ; dans une main réelle, elle demanderait des preuves nettement plus fortes que le seul mot passif.

La limite de l'exploit est claire : si Villain commence à raise des As inférieurs ou des bluffs pertinents, la range et l'équité changent. Le même pot odds peut alors conduire à un autre choix. Ne pas rattacher irréversiblement un adversaire à une étiquette.

## Cas 8 Une stat mal conditionnée

Hero envisage un deuxième barrel avec QcJc sur As8d3c après un petit bet flop payé, turn Tc. Le HUD indique 18 folds turn sur 25 occasions, mais mélange pots heads up et multiway, grosses et petites mises, positions et boards. Hero possède maintenant un tirage couleur et un gutshot vers le Roi.

La main constitue un candidat naturel au semi bluff ou au check selon ranges ; la stat brute ne prouve pas qu'il faut miser. Rechercher les opportunités comparables, le montant envisagé et les réactions de raise. La direction exploitante peut être plus de barrels si l'overfold pertinent est confirmé. Sans cela, choisir selon la valeur de l'équité, la fold equity plausible et le plan river, en étiquetant la recommandation heuristique. Ne pas présenter 72 % de folds comme la vraie probabilité de cette main.

## Cas 9 Profond et couleur dominée

250 BB effectifs. Hero BTN a call une ouverture CO avec 8s7s. Flop KsJs3s : Hero possède une couleur. CO mise, Hero call. Turn 2d, CO mise gros et Hero doit décider. Sa main est forte mais n'est pas une couleur max ; plusieurs couleurs supérieures existent dans une range CO.

Call, raise de value ou contrôle dépendent des ranges, montants et mains moins bonnes susceptibles de continuer. Une relance pour jouer 250 BB ne peut se justifier seulement par « j'ai floppé couleur ». Les brelans peuvent se transformer en full sur une doublette river et les couleurs supérieures dominent déjà Hero. Sans montants, le conseil doit demander les tailles et limiter la conclusion à cette distinction de force relative. Fold automatique serait aussi injustifié : la range adverse peut contenir bien moins bon et des bluffs à l'As de pique seul.

## Cas 10 Récit impossible

Le récit fourni dit : Hero AsKd, board As7h2c4d9s, river Villain mise 20 et Hero check. Deux défauts apparaissent : As est attribué à la main et au board, et check n'est pas une action légale face à une mise. Le bon conseil demande correction des cartes et de l'action. Il ne transforme pas silencieusement As en Ah puis n'analyse une autre main. Reconnaître une impossibilité est un résultat stratégique utile.

## Exercices avec réponses

### Exercice A Ratio et fraction de bluffs

Un joueur mise pot avec une range parfaitement polarisée du modèle simplifié. Quelle fraction de bluffs rend indifférent le bluff catcher ? Réponse : un tiers des mises sont des bluffs et deux tiers de value. Le ratio bluffs/value est un demi, soit un pour deux. Dire « 50 % des mises sont des bluffs » confond ratio et fraction et rendrait le call trop rentable.

### Exercice B Géométrie de deux streets

Pot 10 BB, tapis effectif restant 30 BB. Deux mises égales en fraction de pot doivent engager le tapis si payées. Réponse : environ 82,29 % pot sur chacune. Première mise 8,23, pot 26,46, reste 21,77 ; deuxième mise 21,77. C'est une construction exacte arrondie, pas une prescription d'EV.

### Exercice C Call d'un raise

Pot 20, Hero bet 10, Villain raise à 40. Quel prix ? Réponse : le pot avant call est 70 et Hero doit ajouter 30, donc 30/(70+30)=30 %. Le montant total déjà misé par Hero ne doit pas être payé une seconde fois. Une équité non connue ne peut être inventée pour conclure call.

### Exercice D Push et call

Une main possède une EV positive en shove à huit BB grâce aux folds. Peut on en déduire qu'elle doit payer un shove à huit BB ? Réponse : non. Le call ne possède plus la branche où l'adversaire fold et affronte la range qui pousse. Il faut son propre prix et sa propre équité. Cette distinction empêche de copier une range d'open shove en range de call.

### Exercice E Portée d'un read

Un adversaire fold 75 % aux petits c bets sur boards secs après avoir défendu BB contre BTN. Peut on bluffer pot river dans un pot 4 bet parce qu'il « overfold » ? Réponse : la preuve concerne un autre nœud. Elle ne décrit ni sa range river, ni ses réactions aux gros sizings, ni les pots 4 bet. Revenir à la référence et aux informations de la main actuelle.

### Exercice F Structure de range

Un code de matrice marque A5s O34J. Quelle action faut il choisir ? Réponse : impossible sans le nœud. Le code agrège ouverture, 3 bet, 4 bet et engagement all in selon plusieurs situations. Choisir d'abord position, action précédente, tapis et montant, puis la table contextuelle. L'agrégation sert de résumé de familles de rôles, pas de règle d'action unique.

# Sources et niveaux de preuve

## Manuel préservé

Source locale lue directement : **Manuel Professionnel Poker 6max Exploitant 100BB**, version 1.0, octobre 2026, 26 pages PDF. Fichier original identifié : Manuel\_Professionnel\_Poker\_6max\_Exploitant\_100BB.pdf. Empreinte SHA 256 relevée avant travail : 70712E97D1078F8D6AF6E4860A9440CDDA62F348565BE045BC19E72FCFA71D88. Le fichier source n'est pas un prérequis opérationnel du skill ; les connaissances nécessaires sont rédigées dans ses références. L'original doit rester intact, l'édition améliorée étant un autre livrable.

| **Pages du PDF source** | **Apport conservé** | **Précision de la nouvelle édition** |
| --- | --- | --- |
| 2 et 3 | Référence puis observation, exploitation et réévaluation ; priorité de l'information | Refus d'une optimalité non calculée et protocole en six éléments explicites |
| 4 et 5 | EV, pot odds, seuils de bluff, MDF et combinatoire | Définition de P et B, prix additionnel d'un raise, hypothèses terminales et différence ratio/fraction |
| 5 et 6 | Avantages de range/nuts, SPR, réalisation et blockers | Douze profondeurs ; SPR non automatique ; rake nul fixé par la mission |
| 6 et 7 | Statistiques et opportunités | Comparabilité positions/sizings/boards ; sélection des showdowns et limites d'un dénominateur brut |
| 7 et 8 | Opens, iso, constructions linéaires/polarisées, 3 bet/4 bet | Nœuds séparés, montants totaux, contexte des marges et contrôle des engagements |
| 9 à 12 | Flop, turn, river et sizings | Branches conditionnelles, géométrie explicite et absence de fréquence inventée |
| 12 à 15 | Profils, multiway, pots 3 bet/4 bet et méthode d'étude | Mécanismes stratégiques autonomes, sans dépendance aux outils d'étude mentionnés dans le PDF |
| 16 à 20 | Cas exploitants et progression d'entraînement | Nouveaux cas entièrement spécifiés ou manque volontaire signalé ; exercices corrigés |
| 22 à 25 | Ranges pratiques et matrices agrégées | Conservation de repères d'open, remplacement de la lecture agrégée par tables contextuelles |
| 26 | Statut pratique des ranges et références | Aucune requalification des tableaux en GTO ; distinction entre référence, heuristique et exploit |

Le classeur compagnon mentionné dans le PDF n'a pas été fourni dans ce skill. Les matrices présentes dans le PDF sont bien observées ; il ne faut pas confondre leur existence avec celle d'un classeur disponible ou avec une résolution exacte. L'édition améliorée ajoute une architecture pédagogique et des analyses originales de cas ; elle n'annonce pas une validation mathématique globale des ranges.

## Sources primaires consultées le 29 octobre 2026

* GTO Wizard Status and info about our solutions (https://blog.gtowizard.com/status-and-info-about-our-solutions/). Page de l'éditeur décrivant des familles de solutions conditionnées par profondeur, rake et sizings. Elle justifie de ne pas transférer une solution hors de son modèle ; elle n'apporte pas dans cette bibliothèque une table exacte de fréquences par main.
* GTO Wizard Introducing Nodelocking (https://blog.gtowizard.com/introducing-nodelocking/), publication du 11 octobre 2023. L'éditeur décrit l'étude des réponses à des stratégies adverses contraintes. La notion explique pourquoi une adaptation dépend du modèle adverse ; ce skill n'intègre ni appel ni dépendance à cette fonctionnalité.
* Upswing Poker Exploitative Poker (https://upswingpoker.com/learn-exploitative-poker/). Ressource de formation décrivant l'adaptation aux faiblesses et schémas adverses. Son usage ici se limite au principe général ; les cas et analyses de cette bibliothèque sont rédigés spécifiquement.

Les pages commerciales décrivent leurs produits et leur pédagogie ; leur existence ne certifie pas une recommandation particulière de cette bibliothèque. Les chiffres d'EV des exemples sont issus d'identités explicites dans des modèles fixés, sans simulation. Les passages deep et short stack sans solution exacte sont identifiés comme heuristiques. Aucun taux de gain, gain d'EV global ou résultat de joueur réel n'est revendiqué.