# Audit des données du lecteur PokerStars Cocos

Dernière vérification champ par champ : 28 novembre 2026, table Feronia IX. Ce document
inventorie **les champs que le probe actuel lit et sauvegarde**. Il ne prétend
pas que ces champs représentent tout l’état interne du client Cocos.

Les écarts décrits ci-dessous concernent l’extraction et la normalisation de
Conselor, pas l’affichage de la table PokerStars. Le rendu visible par le joueur
reste la référence : un nœud brut, un code de transition ou une action inférée
ne doit pas être présenté comme une erreur de l’interface.

## Données brutes lues

Le snapshot conserve dans `cocos_raw` la réponse Cocos avant normalisation,
enrichie par `table_token` et les annotations de correspondance pixel calculées
par le lecteur ; `state` contient la table normalisée. Les champs bruts suivants
ont été observés dans la capture live :

| Groupe | Champs lus | Interprétation / statut |
| --- | --- | --- |
| Client et scène | `pid`, `time`, `timestamp`, `thread`, `scene`, `director`, `currentWindow`, `currentView`, `viewCount`, `windows` | PID et fenêtre repérés en direct. Les pointeurs Cocos sont volatils, utiles au diagnostic, pas des identifiants persistants. |
| Fenêtre | `hwnd`, `viewName`, `table_token` | Le titre réel donne la table, les blindes et le compte connecté. `table_token` retire les parties variables du titre. |
| Arbre de table | `table[].seats`, `table[].board`, `table[].buttons` | Sièges (numéro, nom, conteneurs de cartes et visibilité), board (visibilité/enfants) et boutons simples. Les nombres d’enfants décrivent la structure, pas le contenu du jeu. |
| Signaux de siège | `signals.hero`, `signals.seats`, `overlayCount` | Siège héros, nom/visibilité, coordonnées, visibilité du siège, conteneur de jetons et timers. Coordonnées relatives au layout Cocos. |
| Mises visuelles | `signals.bets`, `gaps.seatBets` | Libellés trouvés sous les overlays et libellés `bet`/stack par siège, avec texte, position et visibilité. Les textes sous overlays peuvent rester remplis ou masqués ; chaque ligne ne vaut pas mise active. |
| Boutons | `signals.buttons`, `signals.enabledExports`, `table[].buttons` | Texte, visibilité, opacité, luminosité et état activé quand l’export existe. Un texte visible dans un bouton masqué/désactivé n’est pas une action disponible. |
| Pot / session | `gaps.potTexts`, `gaps.sessionID`, `signals.sessionID` | Le pot est lu au chemin Cocos nommé du label. `sessionID` est lu, mais était vide sur la capture vérifiée : il ne fournit donc pas ici d’ID de main. |
| Sprites et textures | `cards`, `frameNames`, `textureNames`, `cardTextureCacheStatus`, compteurs et échantillons des hooks | Chemins de nœuds, pointeurs de frame/texture, `textureNameId`, rectangle, nom de ressource éventuel, visibilité et état des hooks. Les pointeurs et IDs GL ne sont pas stables entre exécutions. |
| Pixels de carte | `texture_pixels` puis `cardCode` et `cardPixelMatch` | La texture RGBA visible est comparée aux images du thème installé. La carte est décodée seulement si le meilleur match est assez net ; le buffer brut n’est pas sauvegardé. |

### Champs internes détaillés

- `signals.seats[]` : `seat`, `name`, `nameShown`, `pos`, `shown`, `chips[]`
  (`name`, type C++, visibilité, position, enfants) et `timers[]` (profondeur,
  nom, type, visibilité, position).
- `signals.bets[]` : index de l’overlay, position, visibilité, puis chaque
  libellé (`text`, `shown`, `pos`).
- `signals.buttons[]` : numéro, type C++, `shown`, opacité, `bright`, `enabled`,
  visibilité du bouton et du contrôle parent, et textes enfants.
- `gaps.seatBets[]` : siège, nom, position, liste `amounts[]` et texte de stack.
- `cards[]` : sous-arbres `board`, `hero` et `seats`, compte de nœuds visités,
  `truncated`, sprites trouvés et ressources. Un sprite peut porter `depth`,
  visibilité, nom, chemin, tag, frame, rectangle, texture, identifiant GL,
  noms de ressource, erreur de lecture et métriques de correspondance pixel.

## Décodage normalisé et confiance

| Valeur normalisée | Source et règle de confiance |
| --- | --- |
| Table, sièges et noms | Titre de fenêtre et labels Cocos de `PlayerInfo/seat/Name`. |
| Stacks | Labels `Status` par siège ; si absents, `None`, jamais zéro inventé. |
| Cartes héros/board | Pixel matching des textures visibles ; le board complet est refusé si son scan est tronqué. Les cartes privées non visibles restent inconnues. |
| Cartes adverses | Le scan de leurs conteneurs est sauvegardé. Les cartes masquées/dos ne révèlent pas leurs faces et restent inconnues. |
| Pot affiché | Texte du label nommé `totalpot_cap/bkg_totalpot/label`, analysé en BB et gardé aussi en brut. Après le flop, les échantillons vérifiés affichent le pot net du rake ; `pots` normalisé représente le pot brut reconstruit. |
| Mises et historique | Les différences de snapshots peuvent reconstruire des montants/actions, mais sont `inferred`, jamais des actions natives confirmées. |
| Positions | Calculées sur les sièges `dealt_in` connus et la petite blind visible unique. Champ vide si le roster ou l’ancrage SB manque ; cache limité à la même main. Statut `inferred`, car la position elle-même n’est pas un champ natif décodé. |
| Boutons | `enabled` est booléen ou `None`; la visibilité seule ne prouve pas que le héros peut agir. |
| ID de main | `sessionID` Cocos était vide. L’ID natif peut être joint depuis `PokerStars.log.0` via le nom de table et les cartes visibles, avec refus si l’empreinte est absente ou ambiguë. Le champ normalisé indique sa source. |
| Joueur distribué (`dealt_in`) | État initial `View ... Players` du journal natif, rattaché à l’ID de main confirmé ; `No/Nu/Lo/Lu/Ln` signifie distribué, `Nn/Ne` non distribué ou siège vide. Le roster initial est conservé pendant que les statuts courants évoluent. |
| Fold courant | Sur un tour Hero confirmé par la barre d’action, dernière ligne native `View ... Players` de la même main au moment de la décision. Hors de ce point, la précision à la seconde est respectée et les transitions ambiguës restent inconnues. `Nn` après un état distribué donne `folded=true`; `No/Lo/Lu` donne `false`; `Nu`, les sièges non distribués et l’absence d’état daté restent inconnus. La rue exacte du fold n’est pas déduite du moment où le statut change. |

### Vérification du champ `dealt_in` (28 novembre 2026)

Le lecteur conserve le premier état natif où les deux cartes du héros sont
rendues, puis associe les six index du journal à l’ordre des sièges Cocos
6-max `[5, 7, 9, 10, 2, 4]`. Le raccordement est vérifié sur 38 mains
non ambiguës, soit 228 états de siège, sans désaccord entre l’état natif et
les joueurs marqués « ne joue pas ». Une main avec roster Cocos périmé et une
autre où `Ne` contredit un nom Cocos sont refusées par le raccordement. Sur la
main `262842482489`, le résultat classe
Marco130862, pops4973, Deay89, jjjjose126 et 247UNLOCKED comme distribués, et
gorka133 comme non distribué, conformément à l’HandHistory.

Ce contrôle valide la participation à la main et le mapping de sièges pour
cette table Cocos 6-max.

### Vérification des positions (28 novembre 2026)

La table Feronia IX relie les joueurs actifs à l’HandHistory et aux états natifs
`View ... Players`. Sur l’état Cocos de la main `262842294701`, la petite blind
visible est au siège Cocos 4 ; le roster natif exclut le siège 7 assis-dehors.
Le calcul donne Xavicn80 BTN, JanzOne SB, Marco130862 BB, AAloha88 UTG et
jjjjose126 CO, conformément au bouton et à l’ordre d’action de l’HandHistory.

Un audit de relecture a rapproché les cartes héros, la table, l’heure, les mises
par siège et les positions de l’HandHistory sur 71 états capturés : 31 états à
6 joueurs, 27 à 5 joueurs et 13 à 4 joueurs ; les 71 positions reconstruites
concordent. Dans ces captures historiques, les sièges actifs de référence sont
ceux de l’HandHistory ; l’état natif `dealt_in` est testé séparément et raccordé
directement à la capture de la main `262842294701`.

Le calcul a été corrigé pour exclure les sièges non distribués, traiter cinq
joueurs actifs comme BTN/SB/BB/UTG/CO, exiger une petite blind visible unique et
ne pas recopier de positions d’une autre main. Sans roster natif complet ou sans
ancrage SB, le lecteur laisse ce champ vide et l’admissibilité au conseil
échoue. Les tests d’adaptateur et d’identification de main passent (92 tests).
Cette validation porte sur les échantillons et la logique testée ; elle ne
valide pas encore les actions/folds, la fiabilité sur toutes les streets ni la
table complète.

### Vérification synchronisée d’un état de décision (28 novembre 2026)

La capture Cocos au timestamp `1795828354342` a été relue par le lecteur courant
et reliée au journal natif et à l’HandHistory `262842294701`. Les tapis affichés
après les actions préflop concordent : Xavicn80 163 BB, JanzOne 103 BB après la
SB de 0,5 BB, Marco130862 99 BB après la BB de 1 BB, AAloha88 63,5 BB après sa
relance à 3 BB et jjjjose126 156 BB. Les mises de siège sont 0,5 + 1 + 3 =
4,5 BB, comme le pot Cocos à cet instant. Les boutons affichent `Suivre 2 BB`
et `Relancer à 5 BB` ; le journal natif expose les bornes correspondantes et
l’HandHistory confirme la relance adverse à 3 BB. Cela valide ces valeurs sur
cet état précis.

Une seconde relecture synchronisée, main `262842476565`, confirme le pot sur
plusieurs étapes : 1,5 BB brut et affiché avant le flop ; 6 BB brut contre
5,5 BB affichés après le flop ; puis 10 BB brut contre 9,5 BB affichés après
une mise turn de 4 BB. L’HandHistory finale donne 6 BB avant rake et 0,5 BB de
rake ; la mise turn de 4 BB n’a pas été suivie. La différence d’affichage
correspond donc ici au rake, tandis que le pot brut du snapshot de décision
inclut correctement la mise encore à suivre. Sur la main `262842294701`, les
captures donnent de même 4,5 BB brut/affiché préflop, puis 20,5/19,5 et
30,5/29,5 après le flop, avec 1 BB de rake final. Le sens de ces champs est
validé sur ces séquences, pas sur toutes les transitions.

Sur la main `262842482489`, les tapis Cocos au flop (`247UNLOCKED` 97 BB,
`pops4973` 137 BB, `Deay89` 97 BB, les autres 100 BB) se réconcilient avec les
tapis de départ et les actions préflop de l’HandHistory. Au flop, le label brut
à 8,5 BB et le pot brut normalisé à 9 BB diffèrent de 0,5 BB, cohérent avec le
rake de ce palier. Dans un snapshot terminal, le label à 20,5 BB correspond au
pot net final (22 BB bruts moins 1,5 BB de rake), alors que le pot normalisé
reste à 42,5 BB : il inclut encore le pari river non suivi de 20,5 BB, remboursé
selon l’HandHistory. L’instant exact du remboursement n’est pas établi. La
liste `actions` manque le fold river de `247UNLOCKED` ; il faut donc valider la
synchronisation du retour de mise et l’historique d’actions avant le test de
table complète.

### Fold courant et historique d’actions

Le lecteur conserve maintenant les changements de statut de chaque ligne
native `View ... Players`. Sur un tour Hero confirmé par sa barre d’action,
il utilise le dernier état natif de la même main ; hors décision, les
transitions temporellement ambiguës restent inconnues. Le roster initial
continue de déterminer `dealt_in`.

Vérification directe sur la main `262842294701` : la ligne native de
`01:12:42Z` indique `Nn` aux indices 3, 4 et 5, et `No` à l’indice 2. La main
PokerStars confirme que jjjjose126, Xavicn80 et JanzOne ont fold et
qu’AAloha88 joue encore. Au snapshot Cocos `01:12:42.453Z`, la source
`pokerstars_client_log+cocos_visible_widget` confirme le tour Hero. Le
lecteur utilise alors le dernier état natif de cette main et marque les trois
sièges `Nn` comme couchés ; AAloha88 (`No`) reste actif. `Nu` est laissé
inconnu : AAloha88 est encore actif quand ce code apparaît plus tôt dans la
même main. Le statut natif établit qui est couché au moment de la décision,
pas la rue exacte où le fold a eu lieu.

Quand l’état natif courant établit qu’un siège est couché, le lecteur retire
les `CHECK` inférés pour ce siège et ne les recrée pas. Le faux `CHECK`
postflop attribué à JanzOne est retiré lorsque le tour Hero permet de lire son
statut courant `Nn`. Les autres `CALL`, `BET`, `RAISE` et `CHECK` restent reconstruits à
partir des variations de snapshots Cocos et sont toujours marqués `inferred`.
Les lignes `MSG_0020` et `Action Complete` du journal natif observées dans cet
échantillon concernent les choix ou actions du héros ; aucun flux complet des
actions adverses n’y a été décodé. L’historique complet par siège reste donc
`NON VÉRIFIÉ` et la table complète n’a pas été testée.

## Vérification directe sur Arosa VIII

### ID natif retrouvé dans le client (27 novembre 2026)

Le champ Cocos `sessionID` reste vide : l’ID ne vient donc pas de cette
propriété. Une source native complémentaire existe dans
`%LOCALAPPDATA%\PokerStars.FR\PokerStars.log.0` : le journal contient les
paires `Table { clé } Hand { id }`, les événements `Board After`, le board
rendu dans `View ... Board`, le `Dictionary` des cartes privées locales, les
boutons/actions disponibles et des événements `Action Complete`. La clé de
table du journal est locale au processus ; elle est associée au nom de table
par un historique PokerStars déjà écrit.

Sur le snapshot Cocos de la session `20261127-143352-983-pokerstars`, le board
pixel-confirmé était `2S 9D QH 9H KC` et les cartes du héros étaient masquées.
Le journal du client relie ce board à la clé `6538878641` et à la main
`262836151921`. L’historique PokerStars confirme indépendamment l’ID, la table
`Arosa VIII`, l’heure `27/11/2026 14:52:18 CET` et le même board complet. La
fonction `live_client_hand_id` reproduit ce rapprochement sur les fichiers
locaux et renvoie `(262836151921, 6538878641)`.

Le journal avait déjà avancé vers des mains ultérieures lorsque le snapshot
Cocos a été lu. Le résolveur a donc été corrigé pour rechercher l’empreinte
parmi les 256 dernières mains de la même clé de table : une main n’est renvoyée
que si l’empreinte visible correspond à une candidate unique. Sans cartes
visibles, avec une discordance ou plusieurs candidates, il renvoie `None` et
le lecteur conserve son ID synthétique `ps-*`. La sonde passe maintenant ses
cartes héros/board décodées au résolveur ; le résultat normalisé porte
`hand_id_source=pokerstars_client_log` et la clé de table native.

Cette validation établit le mécanisme sur cette table et cette capture. Elle
ne signifie pas que le journal applicatif a été exhaustivement décodé ni que
toutes les données live du lecteur sont vérifiées.

### Vérification live après redémarrage (27 novembre 2026)

Après le redémarrage, une nouvelle session `20261127-150354-428-pokerstars`
est passée à `etat=en_cours` avec un nouveau PID lecteur. Sa capture
`session-20261127-150354-688844-pokerstars.jsonl` a produit le board
`8C KC 4H`, l’ID `262836216268`, la source `pokerstars_client_log` et la clé
`6538878641`. Le journal client contient la même paire table/main et les deux
représentations du board (`Board After` et `View ... Board`) concordent. La
main n’était pas encore dans le fichier HandHistory au moment du contrôle ;
pour cet échantillon en cours, la confirmation indépendante vient donc du
journal natif, tandis que l’exemple précédent fournit le recoupement avec
HandHistory.

Sur un échantillon Cocos ultérieur, le board était vide et les cartes visibles
du héros étaient `TS 9C`. Le journal le plus récent pour cette table ne
fournissait pas ces cartes et son board était différent ; plusieurs anciennes
mains de l’historique contiennent aussi `TS 9C`. Le résolveur a donc refusé
l’ID natif et conservé `ps-*`. C’est le comportement sûr tant qu’aucune
empreinte unique ne relie cette vue à une main réelle.

Une capture antérieure a repris après correction de l’erreur JavaScript du scan de
sièges. Elle a produit des snapshots avec `state` et `cocos_raw`. L’écran
observé et les données Cocos concordaient pour le board `3♥ 9♠ A♣`, le pot
`8,5 BB`, les stacks visibles (dont `23,5 BB`, `128,5 BB` et `107,5 BB`) et le
nom de la table. Les codes normalisés du board étaient `3H`, `9S`, `AC`.

Lors d’un snapshot où les deux cartes du héros étaient face visible, le
décodeur pixel a renvoyé `KC` et `TD` avec des écarts de match mesurés ; sur le
snapshot visuel ultérieur, les cartes du héros étaient masquées et sont
redevenues inconnues. Cette différence de statut est attendue et évite de
réutiliser une ancienne main.

Pour le snapshot du board vérifié, les boutons de mise étaient cachés et
désactivés ; leurs libellés résiduels (`Passer`, `Suivre`, `Relancer à`) ne sont
pas interprétés comme des actions disponibles. Le champ Cocos `sessionID` était
vide. Les mises et l’historique produits par différentiel restent inférés et ne
sont pas validés par cette comparaison visuelle.

## Limites restantes

- Cette sonde parcourt une scène et des sous-arbres bornés ; elle n’énumère pas
  toutes les classes, propriétés, caches ni messages internes du client Cocos.
- La lecture du pot et des stacks a concordé avec l’écran vérifié. Il faut
  encore faire des comparaisons synchronisées sur plusieurs transitions pour
  qualifier leur fiabilité générale.
- Les mises individuelles exactes et l’historique natif ne sont pas garantis
  par le probe actuel.
- `sessionID` Cocos ne donne pas l’ID réel. Le résolveur du journal client est
  vérifié sur un snapshot seulement ; sur une empreinte inconnue ou ambiguë,
  l’ID reste synthétique. Les cartes privées adverses masquées, folded/sit-out,
  et les pixels RGBA conservés ne sont pas disponibles dans le snapshot normalisé.
- Les pointeurs, tags et identifiants OpenGL peuvent changer après redémarrage,
  changement de table ou rechargement des textures ; aucune identité de carte
  n’est déduite d’eux seuls.
