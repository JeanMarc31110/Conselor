# Multiplicateurs paiements et ICM

## Avant et après le tirage

Avant le tirage, la rentabilité globale dépend de la distribution des multiplicateurs, du prix d'entrée, des frais, des adversaires et des performances à chaque structure. Après le tirage, sa probabilité passée ne change plus le pot de cette partie : il faut maximiser l'espérance selon les prix effectivement distribués et les règles en cours. Un gros jackpot n'autorise pas à jouer plus serré par émotion ; un petit multiplicateur n'autorise pas à jeter l'argent parce que le prix paraît décevant.

Si tous les prix sont multipliés par une constante positive et que rien d'autre ne change, toutes les EV monétaires sont multipliées par cette constante. Leur classement ne change donc pas. En revanche, passer de 100/0/0 à 80/12/8 change la structure de gains. Modifier les tapis initiaux ou la vitesse change aussi le jeu. C'est pourquoi le multiplicateur doit être décomposé en montant, répartition et structure.

## Winner takes all

Dans le modèle ICM standard winner takes all, la valeur d'un stack est proportionnelle à sa part des jetons. Le chip EV et l'EV monétaire y donnent le même ordre aux actions. Cette équivalence est une propriété du modèle : elle ne prétend pas que les chances réelles de victoire sont toujours exactement la proportion de jetons, car les différences de compétence, positions et blindes futures sont ignorées par l'ICM.

Une stratégie qui gagne des jetons dans ce cadre ne doit donc pas être rejetée au seul motif d'un « risk premium » inventé pour un prix unique. La variance personnelle et les contraintes de bankroll peuvent influencer les décisions d'inscription et de limites, mais ne sont pas une preuve que le fold a une meilleure EV dans une main donnée.

## Plusieurs places payées

L'ICM répartit les probabilités de classement à partir des stacks. Pour trois joueurs de stacks a,b,c et total T, la probabilité que A finisse premier est a/T. Sa probabilité de finir deuxième vaut (b/T)×a/(a+c)+(c/T)×a/(a+b). La probabilité de troisième est le complément. Sa valeur est ensuite P1×prix1+P2×prix2+P3×prix3. Le modèle ne tient compte ni de l'avantage de compétence ni des positions ni de toutes les futures hausses de blindes.

Le risk premium compare le seuil d'équité monétaire et celui de chip EV pour une confrontation précise. Ce n'est pas une pénalité fixe à ajouter à tous les calls. Il varie avec les stacks de tous les joueurs, les prix, les contributions déjà engagées et l'identité de celui qui couvre l'autre. Un joueur très court n'a pas la même incitation qu'un tapis moyen coincé entre un leader et un micro-stack.

## Exemple numérique de décision inversée

Situation construite abstraite, sans blindes ni jetons morts, destinée à isoler le modèle. Trois joueurs ont chacun 100 jetons ; les prix valent 80, 20 et 0 unités. A doit choisir entre conserver ses 100 jetons, ou prendre une confrontation contre B : il finirait à 200 si gagné et serait éliminé si perdu ; C reste à 100. Le fold vaut 100/3=33,333 unités, car les stacks égaux ont des probabilités égales de chaque place.

Après victoire, A a 200 contre C 100 en HU et possède une valeur ICM de (2/3)×80+(1/3)×20=60. Après défaite, il vaut 0. Si l'équité de la confrontation est e et si l'on néglige les égalités, EV monétaire de l'engagement vaut 60e. Il faut e>33,333/60=55,556 %. Le seuil chip EV, dans cette simplification symétrique, vaut 50 %. Avec une équité hypothétique de 53 %, l'engagement gagne 6 jetons d'espérance mais ne vaut que 31,8 unités, inférieur au fold de 33,333. Le fold est donc meilleur selon l'ICM de cet exemple.

Ce n'est pas une main de poker observée, ni un résultat de solveur, ni une range de call. Ajouter des blindes, changer les stacks ou utiliser 80/12/8 change les chiffres. L'exemple démontre le mécanisme ; il ne fournit pas une règle de fold universelle avec 53 % d'équité.

## Minimum garanti à tous

Lorsque chaque joueur a déjà le droit à un prix minimum, cette partie peut être soustraite de tous les prix pour analyser les différences restant à jouer. Par exemple, 80/12/8 devient 72/4/0 après retrait de 8 à chacun. Le prix de troisième place n'élimine pas toute pression ICM : première et deuxième restent différentes. Il réduit ou transforme certaines incitations selon les écarts de prix. Le montant déjà garanti ne doit pas être traité comme un jeton additionnel dans le pot.

En HU ordinaire, les deux joueurs ont un minimum assuré et se disputent seulement l'écart première-deuxième. Il n'y a plus de troisième joueur bénéficiaire d'un affrontement. La valeur résiduelle redevient linéaire dans le modèle ICM standard, mais cela ne justifie pas d'ignorer un déséquilibre de compétence ou une structure très particulière.

## Frais et rentabilité

Les frais d'inscription sont un coût de participation distinct des jetons de la main. Après inscription, ils sont déjà engagés : on ne doit pas soustraire un pourcentage de chaque pot comme en Cash Game raked. Pour comparer la rentabilité de formats, il faut utiliser l'espérance de gains totale moins les coûts d'entrée et frais réels, avec les promotions éventuellement acquises traitées séparément.

Une moyenne de cEV par partie ne se convertit pas en ROI universel sans connaître la structure et la relation entre cEV et probabilité de classement. Les gros multiplicateurs rares produisent une variance importante ; quelques résultats ne démontrent ni une compétence stable ni une stratégie gagnante. Aucune projection de gain n'est fournie dans ce corpus.
