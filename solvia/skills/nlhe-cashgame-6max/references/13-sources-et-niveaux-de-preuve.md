# Sources et niveaux de preuve

## Manuel préservé

Source locale lue directement : **Manuel Professionnel Poker 6max Exploitant 100BB**, version 1.0, octobre 2026, 26 pages PDF. Fichier original identifié : Manuel\_Professionnel\_Poker\_6max\_Exploitant\_100BB.pdf. Empreinte SHA 256 relevée avant travail : 70712E97D1078F8D6AF6E4860A9440CDDA62F348565BE045BC19E72FCFA71D88. Le fichier source n'est pas un prérequis opérationnel du skill ; les connaissances nécessaires sont rédigées dans ses références. L'original doit rester intact, l'édition améliorée étant un autre livrable.

| **Pages du PDF source** | **Apport conservé** | **Précision de la nouvelle édition** |
| --- | --- | --- |
| 2 et 3 | Référence puis observation, exploitation et réévaluation ; priorité de l'information | Refus d'une optimalité non calculée et protocole en six éléments explicites |
| 4 et 5 | EV, pot odds, seuils de bluff, MDF et combinatoire | Définition de P et B, prix additionnel d'un raise, hypothèses terminales et différence ratio/fraction |
| 5 et 6 | Avantages de range/nuts, SPR, réalisation et blockers | Douze profondeurs ; SPR non automatique ; rake nul fixé par la mission |
| 6 et 7 | Statistiques et opportunités | Comparabilité positions/sizings/boards ; sélection des showdowns et limites d'un dénominateur brut |
| 7 et 8 | Opens, iso, constructions linéaires/polarisées, 3 bet/4 bet | Nœuds séparés, montants totaux, contexte des marges et contrôle des engagements |
| 9 à 12 | Flop, turn, river et sizings | Branches conditionnelles, géométrie explicite et absence de fréquence inventée |
| 12 à 15 | Profils, multiway, pots 3 bet/4 bet et méthode d'étude | Mécanismes stratégiques autonomes, sans dépendance aux outils d'étude mentionnés dans le PDF |
| 16 à 20 | Cas exploitants et progression d'entraînement | Nouveaux cas entièrement spécifiés ou manque volontaire signalé ; exercices corrigés |
| 22 à 25 | Ranges pratiques et matrices agrégées | Conservation de repères d'open, remplacement de la lecture agrégée par tables contextuelles |
| 26 | Statut pratique des ranges et références | Aucune requalification des tableaux en GTO ; distinction entre référence, heuristique et exploit |

Le classeur compagnon mentionné dans le PDF n'a pas été fourni dans ce skill. Les matrices présentes dans le PDF sont bien observées ; il ne faut pas confondre leur existence avec celle d'un classeur disponible ou avec une résolution exacte. L'édition améliorée ajoute une architecture pédagogique et des analyses originales de cas ; elle n'annonce pas une validation mathématique globale des ranges.

## Sources primaires consultées le 29 octobre 2026

* GTO Wizard Status and info about our solutions (https://blog.gtowizard.com/status-and-info-about-our-solutions/). Page de l'éditeur décrivant des familles de solutions conditionnées par profondeur, rake et sizings. Elle justifie de ne pas transférer une solution hors de son modèle ; elle n'apporte pas dans cette bibliothèque une table exacte de fréquences par main.
* GTO Wizard Introducing Nodelocking (https://blog.gtowizard.com/introducing-nodelocking/), publication du 11 octobre 2023. L'éditeur décrit l'étude des réponses à des stratégies adverses contraintes. La notion explique pourquoi une adaptation dépend du modèle adverse ; ce skill n'intègre ni appel ni dépendance à cette fonctionnalité.
* Upswing Poker Exploitative Poker (https://upswingpoker.com/learn-exploitative-poker/). Ressource de formation décrivant l'adaptation aux faiblesses et schémas adverses. Son usage ici se limite au principe général ; les cas et analyses de cette bibliothèque sont rédigés spécifiquement.

Les pages commerciales décrivent leurs produits et leur pédagogie ; leur existence ne certifie pas une recommandation particulière de cette bibliothèque. Les chiffres d'EV des exemples sont issus d'identités explicites dans des modèles fixés, sans simulation. Les passages deep et short stack sans solution exacte sont identifiés comme heuristiques. Aucun taux de gain, gain d'EV global ou résultat de joueur réel n'est revendiqué.
