# Maîtriser le heads up

## Le changement de positions

En duel, le bouton poste la SB. Il parle d'abord préflop et joue en position à partir du flop. La BB ferme l'action préflop contre un limp ou un raise, puis agit en premier postflop. Cette structure rend le faible coût du limp SB particulièrement important. Un lecteur qui conserve les positions du 3-handed recommande une stratégie inversée, même si ses ranges de mains semblent raisonnables.

La transition après élimination exige aussi de recalculer les tapis. Une confrontation gagnée peut laisser 35 BB contre 10 BB : le duel joue 10 BB effectifs, pas la profondeur moyenne de 22,5 BB. Si un prix de deuxième place est garanti, il est déjà acquis aux deux joueurs ; seule la différence entre première et deuxième place reste disputée. Dans un modèle standard à deux joueurs, cette différence agit comme un prix winner takes all sur la suite, ce qui supprime la pression ICM liée à un troisième joueur. Cela ne supprime pas les effets des blindes et de l'avantage de jeu.

## Construire une range de limp

Le limp SB à une BB permet d'entrer pour un supplément de 0,5 BB. Sa valeur vient du prix et de la position, mais il ne fonctionne durablement que si la BB ne peut pas isoler sans résistance. Répartir certaines mains fortes dans les limps empêche d'assimiler limp à faiblesse. Garder aussi des mains moyennes capables de payer une petite isolation et des mains qui peuvent abandonner sans que toute la range ne soit détruite.

Une BB très passive permet de réaliser l'équité d'une range large en petits pots. Une BB qui isole trop avec des mains médiocres peut être punie par davantage de limp-call solide et de limp-raise ou limp-shove selon profondeur. Une BB qui n'isole que ses premiums ne doit pas être payée par habitude : le prix n'est pas bon si la range adverse est trop dominante. Ces adaptations partent de tendances spécifiques, pas du seul VPIP global.

La théorie documentée sur les isolations HU à faible profondeur souligne que la réponse dépend fortement des tapis et de la protection du limp. Si l'adversaire supprime ses raises et place ses premiums dans sa range de limp, cette range devient plus forte ; isoler plus parce qu'il limp plus serait une erreur. Cette idée est illustrée par l'étude primaire GTO Wizard mentionnée en sources. Les recommandations détaillées du présent manuel restent conditionnelles et ne recopient pas une solution exacte.

## Raise et shove depuis la SB

Le minraise construit un pot avec les mains qui dominent les calls et peut provoquer des reshoves dominés. Les bluffs de relance ont besoin de suffisamment de folds ou de jouabilité après call. Une range qui relance les premiums et limp toutes les mains faibles est lisible ; elle peut néanmoins rester rentable contre un joueur qui ne s'adapte pas, à condition de présenter ce choix comme exploitation.

Le shove gagne la valeur immédiate des blindes et évite les erreurs postflop, mais renonce à l'avantage de position et risque le tapis. Il devient plus raisonnable sur certaines catégories à mesure que le tapis baisse, sans seuil unique valable pour toutes les mains. Les petites paires et certains As apprécient parfois ce compromis ; les premiums peuvent préférer conserver les mains faibles adverses par un limp ou une petite relance. Aucun tableau de ce corpus ne certifie une range Nash exhaustive de push/fold.

## Big blind face au limp

Checker une main moyenne n'est pas de la passivité fautive : le pot est petit, la SB reste en position et sa range peut être protégée. Isoler les mains de value vise à être payé par moins bien. Isoler en bluff demande un adversaire qui abandonne assez ou une main jouable lorsque le call arrive. Les petits sizings gardent des ranges larges et un SPR plus haut ; les iso-shoves concentrent l'action sur la fold equity et l'équité de call.

À 20 BB contre un limp, une isolation totale à 3 BB après laquelle la SB paie laisse 17 BB derrière pour 6 BB au pot, soit SPR environ 2,83 sans ante. À 8 BB, le même total de 3 BB ne laisse que 5 BB pour 6, soit SPR 0,83. Employer le même sizing aux deux profondeurs crée donc deux jeux très différents. À 8 BB, il faut penser à la range qui s'engagera sur le flop dès l'isolation.

## Big blind face au raise

Le call ferme l'action et reçoit un bon prix. Une défense trop serrée offre un profit mécanique aux opens. Mais la BB est hors de position et réalise moins bien certaines mains, notamment les petites mains non assorties déconnectées. Les 3-bets de value veulent être payés par moins bien ; les bluffs apprécient bloqueurs, équité et capacité à faire coucher. Les shoves deviennent une réponse de plus en plus pertinente à mesure que le tapis se réduit, mais leur range doit être construite contre l'open réel.

Face à un adversaire qui ouvre très serré, réduire les bluffs de 3-bet et les calls dominés est plus cohérent que répliquer avec une range de duel supposée « obligatoire ». Face à une range très large qui fold trop au 3-bet, élargir l'attaque peut être bon. Le sizing initial compte : défendre contre 2 BB ne signifie pas défendre de la même façon contre 4 BB.

## Postflop en duel

Les ranges larges produisent beaucoup de mains faibles. Une paire même modeste a davantage de valeur relative qu'en pot multiway, surtout à faible SPR. Cependant, la faiblesse moyenne ne justifie pas d'ignorer une ligne très forte : un joueur passif qui check-raise puis shove peut avoir une range bien plus serrée que sa range préflop.

Sur les flops bas et connectés, la BB qui a checké un limp peut détenir beaucoup de deux paires et de quintes. Sur certains boards As hauts, la SB raiser possède plus de gros As. Éviter de miser automatiquement tous les flops avec « l'initiative ». La position permet aussi de checker derrière des mains moyennes, de prendre une carte gratuite et de maintenir une range de check capable de payer plus tard.

La bonne agression HU combine value relativement fine, bluffs ciblés et défense robuste. Jouer toutes les mains comme des bluffs parce que « l'autre n'a souvent rien » crée trop de mises sans équité. Attendre exclusivement les premiums abandonne trop de pots. Le travail consiste à repérer quelles catégories adverses continuent à chaque sizing et quels runouts permettent de représenter une value crédible.
