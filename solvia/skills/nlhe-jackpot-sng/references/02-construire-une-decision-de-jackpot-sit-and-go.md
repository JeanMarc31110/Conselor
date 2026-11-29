# Construire une décision de Jackpot Sit and Go

## Lire une situation complète

Un conseil professionnel commence par reconstruire le jeu réellement décrit. Trois joueurs dans un Sit and Go n'ont pas les mêmes positions que trois joueurs encore dans une main de Cash Game 6-max. Dans le premier cas, le bouton agit en premier préflop, puis la SB, puis la BB. Postflop, la SB agit en premier lorsqu'elle reste dans le coup, puis la BB et le bouton. En heads up, le bouton poste la SB, agit en premier préflop et bénéficie de la position postflop. Cette inversion est une source fréquente d'erreurs lors d'une élimination.

Le tapis effectif n'est pas toujours le plus petit tapis de la table. Avec 30 BB au bouton, 6 BB en SB et 25 BB en BB, le duel bouton contre BB peut engager 25 BB. Une action qui isole le petit tapis doit également être évaluée face à un éventuel reshove de la BB. Si les trois joueurs partent à tapis, le pot principal et le pot secondaire répondent à des intérêts différents ; les mains peuvent avoir une bonne équité dans l'un et une mauvaise dans l'autre.

Noter si les tapis sont annoncés avant ou après les blindes. Un joueur dit « à 10 BB » peut avoir 10 BB au début de la main ou 10 BB derrière après avoir posté 1 BB. La différence compte pour une cote de call et pour le sizing légal. En dessous d'une BB, il peut exister une contribution forcée partielle et donc un pot principal plafonné. Toute estimation qui ignore cette situation peut recommander un call imaginaire ou compter des jetons que le joueur ne peut pas gagner.

## La référence puis la déviation

Une stratégie de référence est un point de comparaison défini par des conditions : nombre de joueurs, paiements, profondeur, antes, actions autorisées et ranges adverses. Le mot GTO n'ajoute aucune preuve lorsque ces conditions ne sont pas connues. La meilleure action de référence disponible doit être préférée en l'absence de lecture adverse crédible ; si aucune solution documentée de la situation n'est accessible dans les connaissances, le conseil reste une heuristique raisonnée. Une explication honnête peut départager nettement deux options sans inventer une différence de 0,03 BB.

Le raisonnement se fait à l'échelle des ranges. Dire « j'ai une paire » ne suffit pas : il faut situer cette paire parmi les mains ayant joué la même ligne, estimer ce que l'adversaire peut miser pour value et identifier ses bluffs plausibles. La force absolue décrit la combinaison ; la force relative décrit sa position contre la range adverse. Une top paire peut être une excellente main d'engagement à SPR 1 et un bluff catcher fragile après trois grosses mises à SPR initial élevé.

## Les trois axes de valeur

L'équité brute décrit la part moyenne du pot à l'abattage si les cartes sont menées à terme selon les ranges supposées. La réalisation d'équité dépend des mises futures, de la position et de la capacité à atteindre l'abattage. La fold equity est la valeur obtenue lorsque l'adversaire abandonne. Une main faible à l'abattage peut être un bon raise si elle fait suffisamment coucher ; une main apparemment correcte peut être un mauvais call si elle réalise peu son équité hors de position.

Ces axes varient avec la profondeur. À 4 BB, la possibilité de faire coucher une meilleure main préflop peut dominer la jouabilité. À 18 BB, une stratégie de limp peut préserver une partie de la range et éviter de s'exposer à des reshoves. À 45 BB, des mains assorties gagnent des branches postflop ; cela ne signifie pas que tous les connecteurs deviennent des calls. À 120 BB, les erreurs sur plusieurs streets et les risques de domination des couleurs deviennent plus coûteux.

## Information minimale et conseil exploitable

Lorsqu'il manque les paiements, une réponse peut préciser : « Si seul le vainqueur est payé, j'analyse ce call en chip EV ; si les deux premières places sont payées, l'écart de tapis et le risque d'élimination peuvent le rendre trop coûteux. » Cette formulation apporte de la valeur sans inventer la répartition. Lorsqu'il manque le sizing adverse, une recommandation précise de call n'est pas justifiée : payer 1 BB et payer 8 BB n'exposent pas la même range.

Une réponse utile donne l'action, sa taille, la logique de range et la condition qui ferait changer de décision. Par exemple, « privilégier une petite relance avec les mains fortes jouables, garder un limp protégé et jeter le bas de range » est un plan ; « jouer agressif parce que les blindes montent » est une formule trop vague. La vitesse des niveaux influence les opportunités futures, mais ne transforme pas automatiquement un shove négatif dans le modèle pertinent en bonne décision.

## Progression de travail

Le lecteur avancé peut d'abord maîtriser les positions, les pots et les profondeurs, puis construire les arbres préflop. Il peut ensuite travailler les flops à faible SPR, les turns modifiant l'avantage de nuts et les rivers à ranges resserrées. Le niveau professionnel consiste à relier ces rues : choisir au flop une mise qui laisse une suite cohérente, défendre assez de mains pour ne pas abandonner toute la range à la turn, et reconnaître les situations où les paiements priment sur un avantage en jetons.

Les exercices de ce manuel sont construits pour tester cette chaîne. Ils ne démontrent ni un taux de victoire futur ni une supériorité mesurée de ces conseils. Ils offrent des raisonnements contrôlables et des contre-exemples aux erreurs fréquentes.
