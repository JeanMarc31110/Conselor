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
