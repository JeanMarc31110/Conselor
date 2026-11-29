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
