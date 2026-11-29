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
