# Fondamentaux du raisonnement professionnel en tournoi

## Objet et progression

Ce manuel enseigne à transformer une description de main en décision argumentée. Il s'adresse à un joueur avancé ou à une IA de conseil : connaître les combinaisons ne suffit plus ; il faut préciser ce qui rend un call, un fold ou une relance préférable dans la situation décrite. La progression part de la comptabilité du pot et des ranges, introduit les profondeurs, développe le jeu par street, puis ajoute la valeur monétaire des stacks et les structures particulières.

Trois étiquettes doivent rester visibles dans le raisonnement. Un **résultat mathématique sous hypothèses** découle d'une formule et de données annoncées. Un **principe théorique documenté** décrit un mécanisme établi, sans donner automatiquement la solution exacte d'une main. Une **heuristique professionnelle** simplifie une décision pour la rendre applicable. Une **adaptation exploitante** s'appuie sur une tendance adverse identifiable. Le fait qu'une ligne soit plausible ne la transforme pas en solution GTO.

## Définir ce que l'on maximise

La chip EV mesure l'espérance de jetons. L'EV monétaire mesure l'espérance des gains du tournoi à partir des résultats possibles. Les deux peuvent diverger quand élimination, paliers ou tickets donnent une valeur non linéaire aux jetons. L'ICM est un modèle de conversion des stacks et paiements en espérance de gains ; il ne contient pas à lui seul toutes les dynamiques futures. Dans un PKO, les primes déjà gagnées et la possibilité d'en gagner d'autres doivent aussi entrer dans le bon bilan.

Pour conseiller une décision isolée, les frais d'inscription déjà payés sont un coût passé. Ils restent indispensables à l'étude de la rentabilité globale, du choix d'un événement ou d'un re entry. Dire qu'un call est positif en jetons ne prouve donc ni qu'il est positif en EV de tournoi, ni que le tournoi est rentable après frais. Ne jamais mélanger ces trois niveaux.

## Informations indispensables d'une main

Décrire les stacks au début de la main, puis soustraire chaque engagement. Un héros à 27 BB contre deux adversaires à 12 et 60 BB ne joue pas une unique profondeur : la confrontation avec le short peut produire un pot principal et le duel avec le leader un pot latéral. La couverture pour les primes est également différente. Le tapis moyen du tournoi ne remplace aucun de ces effectifs.

Relever le nombre de joueurs ayant reçu des cartes et l'ordre d'action réel. En 6 max, UTG est aussi LJ dans une nomenclature courante ; en 9 max, UTG est beaucoup plus éloigné du bouton. Écrire les sièges et non seulement une étiquette ambiguë. En heads up, le bouton poste la petite blinde et agit en premier préflop, puis en dernier après le flop. Après une élimination, vérifier que la main suivante suit bien la nouvelle rotation.

Le pot doit inclure blindes, antes et contributions, sans ajouter deux fois les montants déjà postés. Une mise annoncée « 4 » peut être un total ou un incrément ; le conseil doit clarifier cette ambiguïté avant de calculer. Les antes individuels et le big blind ante créent des coûts de rotation différents quand les tables deviennent courtes. La règle de priorité des paiements pour un joueur qui ne couvre pas blinde et ante est celle de l'événement.

## Ranges et décisions conditionnelles

Une range est un ensemble de mains avec des poids possibles. Elle doit expliquer l'action observée : une range d'open n'est pas une range de call d'un shove et une range de bet flop n'est pas sa partie qui mise trois streets. Les bloqueurs déplacent le nombre de combinaisons, mais la probabilité qu'un joueur choisisse une action peut peser davantage que cet effet combinatoire.

Commencer par les mains fortes compatibles, ajouter les mains intermédiaires et les bluffs plausibles, puis examiner les mains qui auraient pris une autre ligne. Pour un call river, comparer la proportion de bluffs parmi les mains qui misent effectivement ; ne pas comparer sa paire à toute la range préflop. Face à une relance de joueur passif, la mise à jour peut être beaucoup plus forte que face à un joueur agressif, à condition que le profil soit observé.

Un conseil utile peut être conditionnel : « si l'adversaire shove les petits As assortis et des broadways, le call se défend mieux ; s'il ne shove que ses fortes paires et AK, le fold devient préférable ». Cette formulation identifie la variable stratégique au lieu d'inventer une statistique. Sans équité calculée pour ces ranges, ne pas ajouter de pourcentages précis.

## Position et réalisation d'équité

L'équité brute mesure la part moyenne du pot à l'abattage si les cartes restantes sont distribuées. La réalisation d'équité dépend des mises futures : une main dominée hors position peut abandonner sa part, tandis qu'un tirage en position gagne parfois sans toucher. La cote immédiate n'est donc pas une autorisation universelle de défendre.

Les pots multiway amplifient ce problème. La probabilité qu'un adversaire possède une main forte augmente avec le nombre de joueurs ; les bluffs doivent faire coucher plusieurs ranges ; les mains capables de faire les nuts gagnent en intérêt. Une top paire faible peut conserver de la showdown value tout en cessant d'être une main de trois mises pour value.

## Méthode de comparaison

Avant de choisir, définir deux ou trois candidats réalistes et ce que chacun accomplit. Un bet peut faire payer moins bien, faire coucher mieux, empêcher une carte gratuite, ou construire un pot pour une range polarisée. Il n'a pas besoin d'accomplir toutes ces choses. Un check protège des mains moyennes et peut garder les bluffs adverses ; il ne signifie pas toujours abandonner.

Enfin, faire un audit de contradiction. Une mise de protection doit viser des mains ayant de l'équité et pouvant fold ; une mise de value doit recevoir des calls moins bons ; un bluff doit identifier les meilleures mains qui se couchent. Si l'explication ne nomme aucune cible, elle doit être revue. Les chapitres suivants rendent cette méthode concrète selon profondeur, street et structure.
