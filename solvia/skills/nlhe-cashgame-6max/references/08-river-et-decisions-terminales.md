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
