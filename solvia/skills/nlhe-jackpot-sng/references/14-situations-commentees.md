# Situations commentées

Toutes les situations suivantes sont construites pour l'enseignement. Elles ne sont pas présentées comme des historiques de mains réelles ni comme des résultats de solveur. Les actions conseillées sont des calculs sous hypothèses ou des heuristiques explicites. Sauf mention contraire, absence d'ante et prix unique au vainqueur.

## Cas 1 Reconnaître le duel à 12 BB

Deux joueurs restent. Héros est bouton/SB avec Kc Qd, 12 BB avant blindes ; BB couvre. Aucun historique fiable. Héros doit agir préflop. Une petite relance à 2 BB est un candidat naturel avec une main qui domine une partie des calls et joue en position ; un limp peut aussi appartenir à une stratégie de référence protégée. Le conseil heuristique privilégie ici la petite relance dans une construction raise/limp cohérente, sans lui attribuer une fréquence optimale.

Si BB paie, pot 4 BB et 10 BB derrière : SPR 2,5. Un flop Qh 7s 2c donne une top paire solide ; une petite mise peut viser les paires inférieures et les hauteurs. Un shove immédiat n'est pas imposé par les 12 BB préflop. Si BB reshove préflop, il faut sa range pour évaluer le call : KQ peut être très bon contre des shoves larges et dominé contre une range très serrée. L'information manquante est signalée au lieu d'inventer une équité.

## Cas 2 Ne pas oublier le deuxième adversaire

Trois joueurs, bouton Héros A5s à 18 BB, SB 7 BB et BB 25 BB. Héros envisage open 2 BB. La main possède jouabilité et bloqueur, mais l'open doit prévoir le shove de SB puis l'action de BB. Si SB shove à 7 BB et BB reshove à 25 BB, Héros ne doit pas payer sur la seule cote contre SB : son engagement effectif contre BB serait 18 BB et un pot secondaire apparaîtrait.

Conseil : ouvrir peut être raisonnable comme heuristique de bouton, mais juger la continuation contre les deux ranges. Sans lectures, un engagement de 18 BB avec A5s contre shove puis reshove n'est pas justifié par le simple mot bloqueur. La réponse utile peut privilégier le fold sur cette branche tout en distinguant l'open initial. Ce conseil n'est pas une fréquence GTO calculée et dépend des ranges de shove.

## Cas 3 Le limp ne prouve pas la faiblesse

HU 16 BB effectifs, SB limp, Héros BB possède Jh Td. La SB a montré auparavant AA et AK dans ses limps ; aucune fréquence fiable n'est disponible. Checker garde un pot jouable sans gonfler la confrontation contre une range dont les premiums sont possibles. Une isolation petite peut être candidate dans une stratégie complète, mais iso-shove « parce qu'il limp » est mal justifié.

Si une série d'observations montrait au contraire des limps très faibles et des folds fréquents aux isolations, davantage de raises deviendraient plausibles. Le retour à la référence serait nécessaire dès que des limp-traps ou des calls solides réapparaissent. Cette adaptation utilise des observations identifiées ; elle ne décrète pas que toute SB qui limp est récréative.

## Cas 4 Faible SPR sans shove automatique

HU, minraise payé à 8 BB avant blindes. Pot 4 BB et 6 BB restants, SPR 1,5. Héros SB a As 8c sur Ah 7d 2s ; BB check. Une mise de 1 BB peut être raisonnable pour extraire de la value de paires et hauteurs tout en conservant des mains faibles. Un shove de 6 BB risque de faire coucher trop de mains dominées. Checker avec une partie des As peut protéger les checks.

La recommandation heuristique privilégie une petite mise contre un inconnu, avec un plan de continuation sur les turns. Face à un adversaire qui paie tout shove avec n'importe quelle paire, la grande mise gagne de l'attrait. À plusieurs places payées, réexaminer la valeur du risque si trois joueurs étaient encore présents ; cette situation est toutefois un duel, et il ne faut pas lui inventer une bulle à trois.

## Cas 5 Défendre un tirage contre le bon prix

HU turn, pot 8 BB. BB shove 4 BB, Héros couvre et doit payer 4. La cote simplifiée est 25 %. Supposons explicitement que l'équité de la main contre la range de shove soit 30 %, donnée pédagogique et non estimation cachée. EV du call vaut 0,8 BB par rapport au fold. En winner takes all avec modèle de valeur linéaire, le call est préférable dans ces hypothèses.

Si trois joueurs restaient avec deux prix payés, le seuil monétaire pourrait être supérieur ; il faudrait les stacks et paiements complets. Si les outs étaient dominés, les 30 % ne seraient plus valables. Le conseil différencie donc un calcul exact sous hypothèses et une incertitude sur les entrées, au lieu de dire « tout tirage paie ».

## Cas 6 Choisir le bon bluff river

HU river, pot 6 BB. Héros en position possède 8c 6c sur Ah Jd 7c 4c 2s après checks flop, mise turn 2 BB payée et check river adverse. Une mise de 3 BB avec cette main sans paire doit obtenir plus de 33,33 % de folds si elle perd toujours lorsqu'elle est payée. Les trèfles de Héros peuvent bloquer certains tirages manqués adverses qui auraient passé ; le bluff n'est donc pas automatiquement bon parce que son propre tirage a raté.

Sans preuve d'overfold et sans référence départageant les candidats, recommander un give-up est une heuristique prudente possible. Si l'adversaire a montré des folds répétés de paires moyennes dans cette ligne, le bluff gagne une justification exploitante. Indiquer que la fréquence de folds n'a pas été mesurée suffit ; ne pas inventer 60 % pour donner l'apparence d'un calcul.

## Cas 7 Les paiements peuvent inverser une décision

Trois stacks égaux de 100 unités, prix 80/20/0 et confrontation symétrique sans blindes telle que décrite au chapitre ICM. Une équité supposée de 53 % gagne des jetons mais perd de la valeur monétaire par rapport au refus de confrontation : 31,8 contre 33,333 unités. Le fold est meilleur dans ce modèle.

La conclusion ne s'applique pas telle quelle à une main où le joueur a déjà posté sa BB et reçoit des cotes différentes. Pour transposer le raisonnement, construire les états fold, victoire et défaite avec les stacks exacts. L'intérêt pédagogique est de reconnaître la non-linéarité des prix, pas de mémoriser 55,556 % comme seuil de tous les Spins.

## Cas 8 Le même multiplicateur ne donne pas la même stratégie

Partie A : un seul prix de 100 unités. Partie B : un seul prix de 1 000 unités, mêmes stacks, blindes et adversaires. Multiplier les gains par dix ne change pas le classement des actions dans le modèle. Partie C : prix 800/120/80 avec trois joueurs. Cette répartition ajoute un raisonnement monétaire différent ; le conseil de A ne peut pas être transféré sans examen.

Conseil : ne pas se crisper seulement parce que la somme augmente, mais adapter si la structure ou les paiements changent. Les contraintes personnelles de bankroll sont traitées lors du choix des limites et des inscriptions ; elles ne constituent pas une preuve d'EV supérieure d'un fold dans le modèle de la main.

## Cas 9 À six joueurs une position précoce reste précoce

Six joueurs à 25 BB, Héros UTG a Kd 8c. Les prix ne sont pas fournis et aucun adversaire n'a de lecture. Ouvrir sous prétexte que « les Spins sont agressifs » ignore cinq joueurs derrière et la domination. Le fold est une recommandation heuristique cohérente. Au bouton avec seulement les deux blindes derrière, la même main peut être envisagée dans une construction d'open plus large selon défenses et tapis.

L'information indispensable à une décision marginale plus précise serait la distribution des prix et les stacks individuels. Une forte pression ICM peut resserrer l'ouverture ou créer des steals spécifiques ; elle n'est pas supposée à partir du seul format 6-max.

## Cas 10 Une top paire à 120 BB

HU 120 BB avant blindes, SB open 2,5 BB avec As Jc, BB call. Flop Jh 8h 7d, pot 5 BB. BB check, SB bet 3 BB, BB raise à 12 BB. SB ne doit pas engager mécaniquement les 120 BB : la texture favorise de nombreuses deux paires, sets et tirages forts chez la BB. Le call peut garder certains bluffs et protéger la position ; un fold peut devenir pertinent contre un profil qui ne relance que très fort. Aucun choix exact n'est certifié sans range adverse.

La différence avec un spot à SPR 1 est matérielle. Le tapis profond expose plusieurs futures grosses mises et les runouts de cœur, 6, 9 ou T peuvent changer les nuts. La recommandation doit annoncer le plan de turn, pas seulement « top paire top kicker donc all-in ». L'As de pique ne bloque aucune couleur cœur, et le dire évite un faux argument de bloqueur.
