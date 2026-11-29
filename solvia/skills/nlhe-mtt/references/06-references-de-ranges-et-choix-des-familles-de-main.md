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
