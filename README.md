# Rami de Famille — jouer en ligne

Ce dossier contient :

- `game_engine.py` — ton moteur de jeu original, quasiment inchangé (voir la
  section "Ce que j'ai touché dans game_engine.py" plus bas).
- `server.py` — le serveur qui fait le lien entre plusieurs navigateurs :
  salons, tour par tour, diffusion de l'état de la partie. C'est la pièce qui
  manquait pour jouer à distance.
- `index.html`, `style.css`, `app.js` — l'interface (accueil, salon d'attente,
  table de jeu).
- `requirements.txt` — dépendances Python.

## 1. Lancer la partie chez toi (test rapide, ou jouer sur le même Wi-Fi)

```bash
pip install -r requirements.txt
python server.py
```

Ouvre ensuite `http://localhost:10000` dans ton navigateur. Si tes proches
sont sur le même réseau Wi-Fi que toi, ils peuvent utiliser ton adresse IP
locale (affichée dans le terminal, du style `http://192.168.1.x:10000`) au
lieu de `localhost`.

Ça ne suffit **pas** pour jouer avec quelqu'un chez lui, à distance : il faut
héberger le serveur quelque part d'accessible sur internet. C'est l'objet de
la partie suivante.

## 2. Héberger pour jouer avec ta grand-mère à distance

La façon la plus simple et gratuite : [Render](https://render.com).

1. Mets ce dossier dans un dépôt GitHub (public ou privé, peu importe).
2. Sur Render : **New +** → **Web Service**, connecte ton dépôt GitHub.
3. Renseigne :
   - **Build command** : `pip install -r requirements.txt`
   - **Start command** : `python server.py`
   - **Instance type** : Free
4. Render te donne une URL du style `https://ton-jeu.onrender.com` — c'est
   cette adresse que tu partages avec ta famille, où qu'ils soient.

Point d'attention avec l'offre gratuite de Render : le serveur se met en
veille après 15 minutes d'inactivité et met ~30-60 secondes à se relancer au
prochain appel. Pour une partie de rami en soirée, ce n'est pas gênant (le
premier qui ouvre la page attend juste un peu) ; si ça vous embête, les offres
payantes de Render (ou une alternative comme Railway) suppriment cette mise en
veille.

Alternative si tu préfères ne rien déployer sur internet : lancer le serveur
sur ton PC et utiliser un tunnel comme [ngrok](https://ngrok.com) ou
[Tailscale Funnel](https://tailscale.com/kb/1223/funnel) pour t'exposer
temporairement — pratique pour tester avant de choisir un hébergement
définitif.

## 3. Améliorations suite aux premières parties jouées

Après tes retours en conditions réelles :

- **Vrai bug corrigé (trouvé en jouant, pas en relisant le code) :** dans une
  suite, il restait possible de faire suivre deux jokers l'un derrière
  l'autre en les ajoutant "en trop" à une suite déjà complète (ex : 5,6,7 de
  cœur + 2 jokers pour tenter 8,9). La règle "deux jokers ne peuvent pas se
  suivre" n'était bien vérifiée que pour les trous *internes* à la suite, pas
  pour ce cas de bord. Un seul joker "en trop" est maintenant accepté, plus
  de deux à la suite n'importe où — voir `suite_valide` dans
  `game_engine.py` (recherche "CORRECTION").
- **Noms de cartes lisibles dans le journal** : "Roi de Cœur" au lieu de "13
  de Cœur" (idem Dame/Valet/As). Uniquement le journal — les cartes
  elles-mêmes gardent leurs lettres compactes (R/D/V/A) qui sont déjà
  standard sur une vraie carte.
- **Défausse inversée** : on sélectionne d'abord une carte (elle se lève),
  puis on confirme avec le bouton "Défausser" — au lieu de l'ancien
  "j'appuie sur Défausser puis je touche la carte".
- **Réordonner sa main** : toucher une carte la sélectionne et fait
  apparaître deux flèches ◀ ▶ pour l'échanger avec sa voisine. Ça marche à
  tout moment, même hors de ton tour, pour organiser tranquillement sa main.
  J'avais d'abord délibérément évité le glisser-déposer ici : la main défile
  horizontalement sur mobile, et le glisser serait rentré en conflit avec ce
  défilement au toucher. *(Mis à jour le 19 novembre : le glisser-déposer
  existe maintenant aussi, avec un appui long sur mobile pour justement
  ne pas gêner le défilement — voir section 12.)*
- **Glisser-déposer pour s'étaler** : dans la fenêtre "S'étaler", tu peux
  maintenant glisser une carte directement sur un groupe (en plus du clic en
  deux temps qui reste disponible). Cette fois pas de conflit de défilement
  possible : les cartes de cette fenêtre passent à la ligne plutôt que de
  défiler.
- **Fermeture automatique** de la fenêtre "S'étaler" une fois le contrat
  validé, plutôt que de laisser un bouton "Annuler" trompeur alors que
  l'étalement est déjà enregistré côté serveur.
- **Animation de fin de manche** : à la fin de chaque manche, un écran
  s'affiche brièvement (gagnant, points gagnés avec la mention du bonus x2 le
  cas échéant, classement complet, prochain contrat), puis se referme tout
  seul après quelques secondes — ou immédiatement si tu touches l'écran.

Une astuce CSS au passage, pour toi si tu retouches un jour le style :
un attribut `hidden` a le même poids qu'une classe pour le navigateur, donc
si une classe fixe `display: flex` sur un élément, ça peut discrètement
annuler le `hidden` posé par le Javascript. C'est exactement ce qui m'est
arrivé avec la barre des flèches de réordonnancement, qui restait visible à
tort — corrigé en ajoutant une règle `.barre-reordonner[hidden]{display:none}`
un cran plus spécifique.

## 4. Mise à jour des règles ("Rami à 11")

Suite à tes précisions détaillées sur les règles exactes, j'ai comparé chaque
point à ce qui était codé. Bonne nouvelle : la plupart des mécaniques
correspondaient déjà très exactement à ta description, sans rien à changer :

- Les 2 comme jokers, les brelans utilisables avec des cartes du même rang (exception depuis le 17 décembre : un brelan de 2 seuls est valide, voir section 13)
  venant des 2 paquets différents (ex : 5 pique + 5 pique + 5 cœur), les
  suites qui doivent être d'une seule couleur, le choix pioche/défausse à
  chaque tour, le barème de points (têtes/10, 2/20, joker/50) : déjà corrects,
  vérifiés avec tes exemples précis.
- "Deux jokers ne peuvent pas se suivre dans une suite" : contrairement à ce
  que j'avais noté comme une limitation dans ma première relecture, c'est en
  fait exactement la règle que tu voulais, et le code la respectait déjà
  (j'ai vérifié avec tes deux exemples "qui marche" / "qui marche pas").
- "Un joueur ne peut pas faire de contrat en plus" : déjà garanti par la
  structure du code, un étalement doit correspondre EXACTEMENT au nombre de
  groupes du contrat, et les rajouts ne peuvent qu'agrandir un groupe déjà
  posé, jamais en créer un nouveau.

Deux choses manquaient en revanche, et je les ai ajoutées :

**A. La distribution ne retournait pas de carte pour démarrer la défausse.**
J'ai ajouté `entamer_manche()` dans `game_engine.py` : à chaque nouvelle
manche (au tout début de la partie, et à chaque nouveau contrat), on
distribue 11 cartes à chacun, on retourne une carte de la pioche pour
démarrer la défausse, et c'est au joueur suivant le distributeur de jouer en
premier (il peut prendre cette carte ou piocher, comme à n'importe quel
tour). Le rôle de distributeur tourne d'un joueur à chaque manche.

**B. "Finir sec" (terminer sans jamais s'étaler) n'était pas possible.**
*(Remplacé le 19 novembre : le bouton "Terminer (main cachée)" n'existe plus,
il est remplacé par la règle "d'un coup" — voir section 12.)*
C'est le scénario que tu décris avec les 4 et les 7 : un joueur qui garde
tout caché en main, accumule uniquement les cartes de ses futurs groupes, et
qui — une fois que sa main entière (après avoir pioché) se répartit
exactement selon le contrat, sans aucune carte qui dépasse — peut tout
révéler d'un coup et terminer la manche, sans jamais être passé par
l'étalement classique. J'ai ajouté une nouvelle action `action_finir_sec()`
(bouton "Terminer (main cachée)" dans l'interface) qui vérifie s'il existe
une façon de répartir la main *en entier* selon le contrat ; si oui, la
manche se termine et — comme le joueur n'a jamais posé quoi que ce soit
avant — le bonus x2 s'applique normalement sur les points de l'adversaire.

En creusant ce point, j'ai aussi trouvé et corrigé un vrai manque : ton code
original ne vérifiait la fin de manche que dans `action_defausser`. Or un
joueur peut aussi vider sa main via `action_etaler` (s'il pose tout son jeu
d'un coup) ou `action_rajouter` (sa toute dernière carte rejoint un groupe
sur la table) — ces deux cas ne déclenchaient jamais la fin de manche
auparavant, ce qui aurait bloqué la partie. C'est corrigé.

La recherche utilisée par "finir sec" essaie toutes les façons de répartir
la main entre les groupes du contrat (jusqu'à 3 groupes, 12 cartes au pire) ;
je l'ai testée sur les pires cas et elle répond en moins d'une demi-seconde,
donc aucun souci de lenteur à prévoir.

## 5. Corrections suite à ta deuxième relecture des règles

Ce sont les plus profondes depuis le début du projet — plusieurs vrais bugs
de logique, trouvés en jouant pour de vrai. Tout est testé (moteur, serveur
ET navigateur, avec tes exemples précis rejoués un par un).

- **Le "2" a maintenant une double nature.** Avant, un "2" était TOUJOURS
  considéré comme joker, jamais comme une vraie carte de valeur 2. Ton
  exemple (As, 2 utilisé normalement, 2 utilisé comme joker) l'a révélé : le
  moteur essaie maintenant les deux interprétations pour chaque "2" présent
  et retient celle qui rend le groupe valide. C'est le changement le plus
  important de cette série — voir `suite_valide` dans `game_engine.py`.
- **L'As peut être une carte haute** : Valet, Dame, Roi (via un joker), As
  est maintenant reconnu comme suite valide, en plus de son usage classique
  en carte basse.
- **Un joker "occupé" ne peut plus être doublé.** Dans une suite du style
  7,8,[joker représentant le 9],10, il était possible de rajouter un VRAI 9
  par-dessus, ce qui n'avait pas de sens (le joker ne se pousse pas). C'est
  bloqué avant même de tester la validité générale du groupe.
- **Score inversé.** C'était faux depuis le début et personne ne l'avait
  remarqué avant que tu joues vraiment plusieurs manches : le gagnant d'une
  mène marque désormais 0 point, et chaque perdant marque SES PROPRES points
  (doublés si le gagnant a fini sec). C'est le score total le plus BAS qui
  remporte la partie à la fin des 11 contrats (comme au golf).
- **Brelans : jokers non-consécutifs aussi.** Un brelan de 3 sept avec 2
  cartes réelles peut avoir au plus 3 jokers intercalés (un "emplacement"
  avant/entre/après chaque carte réelle) — un 4ᵉ forcerait forcément deux
  jokers à se toucher, donc c'est refusé. Ça corrige au passage un très
  vieux cas limite : un groupe 100% jokers n'est plus jamais valide.
- **Choix de la position pour un joker rajouté.** Quand tu rajoutes un
  joker/2 pour prolonger une suite existante (ex : sur 4-5-6), une petite
  fenêtre te demande maintenant si tu veux l'ajouter avant la première carte
  ou après la dernière, plutôt que de le mettre systématiquement à la fin.
- **Cohérence visuelle.** Les cartes s'affichent maintenant dans le même
  ordre dans "S'étaler" que dans ta main normale (avant, elles étaient
  réordonnées et ça perdait le rangement que tu avais fait). Les brelans
  affichent leurs jokers entrelacés avec les cartes réelles (jamais deux
  côte à côte), pour que la règle se voie d'un coup d'œil.
- **Rajout plus rapide.** Si tu avais déjà sélectionné une carte dans ta main
  avant de cliquer "Rajouter sur la table", elle est directement prête —
  plus besoin de la retoucher dans la fenêtre qui s'ouvre.

## 6. Troisième relecture — bugs trouvés grâce à tes captures d'écran

Ceux-là étaient plus subtils : plusieurs venaient du fait que rajouter une
carte à un groupe DÉJÀ posé (donc déjà valide) n'a en réalité qu'une seule
possibilité — prolonger une extrémité, jamais glisser une carte au milieu.
Le code ne s'appuyait pas encore sur cette logique, d'où plusieurs trous.

- **Rajout d'une carte réelle : la position se déduit automatiquement.**
  Sur une suite 10-V-D-R-As, rajouter un 9 le place maintenant avant le 10
  sans poser de question (la position d'une carte réelle est déterminée par
  sa valeur, aucune ambiguïté) — avant, il atterrissait bêtement à la fin.
- **Deux jokers à des extrémités opposées, c'est permis.** Sur
  Joker-V-D-R, rajouter un second joker "après la dernière carte" est
  désormais accepté (les deux jokers ne se touchent pas, un de chaque
  côté d'une série de cartes réelles) — avant, un plafond trop prudent
  bloquait ce cas pourtant valide, et il n'y avait nulle part où le poser.
- **Un joker "en bout" bloque aussi sa valeur.** Sur 5-6-7-[joker pour 8],
  rajouter un vrai 8 est refusé (le joker occupe déjà cette place tout au
  bout, pas seulement pour les trous internes comme avant).
- **Affichage suite vs brelan corrigé.** Le "2" étant toujours marqué comme
  "joker" au niveau de la carte elle-même (même quand il sert de vraie
  carte dans une suite), l'affichage confondait à tort une suite comme
  As-2-3 avec un brelan et la réordonnait n'importe comment. La détection
  se base maintenant sur les cartes sans ambiguïté (ni Joker ni "2") :
  si elles ont des valeurs différentes, c'est forcément une suite.
- **La "carte morte" est maintenant obligatoire.** Il est désormais
  impossible de s'étaler ou de rajouter sa toute dernière carte : il faut
  toujours en garder au moins une pour la défausser normalement, ce qui
  signe la fin de la manche. Quand il ne te reste qu'une carte, l'interface
  te le dit clairement et grise les boutons qui n'ont plus lieu d'être
  (seule la défausse reste possible). Ça ne s'applique volontairement pas à
  "Terminer (main cachée)", qui reste un cas à part : tu révèles tout d'un
  coup en une seule déclaration, ce n'est pas une carte qu'on pose petit à
  petit. Dis-moi si tu préfères que j'harmonise ce point aussi.
- **Flèches qui bouclent.** Déplacer la dernière carte vers la droite
  l'amène maintenant en première position, et inversement pour la première
  carte vers la gauche.
- **Annuler un rajout ne bloque plus la défausse.** Sélectionner une carte,
  ouvrir "Rajouter sur la table" puis se raviser laisse maintenant la carte
  sélectionnée dans la main : plus besoin de cliquer ailleurs puis de
  revenir pour pouvoir enfin la défausser.

## 7. Comment j'ai organisé le multijoueur (pour que tu comprennes le code)

- Un salon = un code à 4 caractères + une instance de `Partie`. Tout vit en
  mémoire dans `server.py` (dictionnaire `rooms`) : si le serveur redémarre,
  les parties en cours sont perdues. Pour une partie de famille occasionnelle
  c'est un choix raisonnable ; on pourrait sauvegarder l'état dans un fichier
  ou une base si un jour vous voulez de la persistance.
- Chaque carte a maintenant un `id` unique (`Carte.__init__`). C'est ce qui
  permet au navigateur de dire "je veux défausser *cette* carte précise" sans
  ambiguïté, même quand deux cartes identiques existent (2 jeux de 52 +
  jokers).
- Chaque joueur ne reçoit que ce qu'il a le droit de voir : sa main en détail,
  mais seulement le *nombre* de cartes des autres (`etat_pour` dans
  `server.py`).
- J'ai ajouté un contrôle qui manquait complètement dans le moteur original :
  vérifier que c'est bien le tour de la personne qui envoie une action. Plus
  de détails ci-dessous.

## 8. Mes retours sur `game_engine.py` original

Tu m'as dit d'être franc si j'avais des remarques, donc les voici — rien de
grave, mais des points utiles à connaître :

**1. Le moteur fait confiance à l'appelant, sans vérifier qui joue.**
Toutes tes méthodes (`action_piocher`, `action_etaler`, `action_rajouter`,
`action_defausser`) agissent sur `self.joueurs[self.joueur_actif]`, peu
importe qui les appelle. En local (un seul script, un seul humain au clavier)
ce n'est pas un problème. Mais en ligne, n'importe quel navigateur peut
envoyer un événement à n'importe quel moment : sans vérification, Mamie
pourrait techniquement piocher à la place de Léo si les deux clics arrivent
au mauvais moment. J'ai ajouté ce contrôle côté serveur (`_contexte_action`
dans `server.py`), pas dans `game_engine.py`, pour ne pas mélanger "règles du
jeu" et "qui a le droit de faire quoi" — mais c'est le genre de choses à
garder en tête si vous réutilisez ce moteur ailleurs.

**2. Comparaison de cartes par identité d'objet.**
Dans `action_etaler`, `if carte in joueur_actuel.main` fonctionne parce que
Python compare par identité d'objet (pas de `__eq__` défini). Ça marche tant
qu'on manipule les mêmes objets Python en mémoire. Le piège : si on
sérialise une carte en JSON pour l'envoyer au navigateur puis qu'on la
reconstruit côté serveur à la réception, ce n'est plus le même objet, et la
comparaison échoue silencieusement (pire : avec 2 jeux de cartes, il peut y
avoir de vrais doublons en valeur+couleur, donc comparer par égalité de
valeurs ne serait pas correct non plus). J'ai contourné ça en ajoutant un
`id` unique par carte, et le serveur retrouve toujours l'objet réel dans
`main` via cet id avant d'appeler `action_etaler` — donc ton `carte in main`
d'origine continue de fonctionner tel quel.

**3. `brelan_valide` accepte un groupe composé uniquement de jokers/2.**
Si `cartes_normales` est vide (tout le groupe n'est que des cartes wild), la
fonction renvoie `True` sans autre vérification. Concrètement, un joueur qui
aurait 3 jokers pourrait valider un "brelan de 3" sans aucune carte réelle.
Je n'ai pas touché à cette logique (je préfère ne pas changer les règles du
jeu sans te demander), mais à toi de voir si c'est le comportement voulu ou
si tu préfères exiger au moins une carte "normale" par groupe.

**4. Petit oubli côté "pioche vide".**
Ton code laissait un commentaire `# Évolution future : retourner la
défausse` — je l'ai implémenté dans `action_piocher` : quand la pioche est
vide, on remélange la défausse dedans (en gardant sa carte du dessus). Sans
ça, une partie qui traîne un peu finirait par se bloquer. *(Remplacé le 19
novembre : la défausse n'est plus mélangée, elle est retournée dans l'ordre
— voir section 12.)*

Aucun de ces points n'empêchait ton code de fonctionner pour l'usage que tu
en faisais (un script Python que tu pilotais toi-même) — ce sont des choses
qui ne deviennent des problèmes qu'au moment où plusieurs personnes non
"de confiance" interagissent avec le moteur en même temps, ce qui est
précisément le changement qu'on vient de faire.

## 9. Limites connues de cette version

- Pas de reconnexion automatique si quelqu'un ferme l'onglet par erreur en
  pleine partie : la personne doit rouvrir la page et rejoindre avec le
  **même code de salon et le même prénom** pour reprendre sa main (le serveur
  la reconnaît). Pense à prévenir la famille de bien noter le code.
  Il n'y a par contre pas de mot de passe : toute personne qui connaît le
  code à 4 caractères peut rejoindre le salon avant que la partie démarre.
- Le serveur garde tout en mémoire (pas de base de données) : un redémarrage
  du serveur efface les parties en cours.
- Testé jusqu'à 6 joueurs par salon (`MAX_JOUEURS` dans `server.py`,
  modifiable).

## 10. Corrections du 1er novembre (4e passe de bugs remontés en jouant)

**1. Affichage en "quinconce" d'un brelan : les jokers en trop se collaient
entre eux.**
L'algorithme qui alterne cartes réelles/jokers à l'affichage (pour qu'on ne
voie jamais deux jokers côte à côte) marchait tant qu'il y avait autant de
jokers que de cartes réelles. Dès qu'il y en avait plus (cas autorisé par
les règles, jusqu'à "nombre de réelles + 1"), les jokers en excédent étaient
simplement empilés à la fin, donc collés les uns aux autres — visuellement
trompeur puisque la règle l'interdit justement. Remplacé par un algorithme
qui répartit un seul joker par "emplacement" possible (avant la 1ère carte,
entre chaque paire, après la dernière), ce qui garantit qu'ils ne se touchent
jamais, quel que soit leur nombre.

**2. "Rajouter sur la table" : un essai refusé obligeait à resélectionner la
carte dans la main.**
En cause : dès l'envoi de la demande au serveur, l'appli effaçait la carte
"en attente" en supposant que ça allait réussir. Si le serveur refusait
(mauvais groupe), il fallait resélectionner la carte en main pour pouvoir
retenter sur un autre groupe — et en plus, l'ancienne carte restait visible
en surbrillance par pur hasard d'affichage non rafraîchi, ce qui donnait
l'impression d'un bug de synchronisation. La carte reste maintenant "en
attente" jusqu'à ce que le serveur confirme vraiment le rajout (elle a
disparu de la main) : un essai refusé sur un groupe permet de retenter
directement sur un autre, sans rien resélectionner.

**3. Zoom par double-tap sur mobile/tablette.**
Ajout de `touch-action: manipulation` en CSS (qui désactive spécifiquement
le double-tap-pour-zoomer tout en laissant le défilement et le tap simple
intacts) et de `user-scalable=no` dans la balise meta viewport, en
complément de la limite `maximum-scale=1` déjà présente.

**4. Le tapis ne montrait pas qui avait étalé quoi.**
`self.tapis` ne retenait jusqu'ici que les cartes de chaque groupe, pas qui
l'avait posé. Chaque groupe mémorise maintenant son propriétaire
(`{"proprietaire": ..., "cartes": [...]}`), et la table affiche désormais une
"zone" distincte par joueur étalé ("Ton étalage", "Étalage de Mamie", etc.)
au lieu d'une rangée indifférenciée de groupes. Pour rappel, n'importe quel
joueur étalé peut toujours rajouter une carte sur le groupe de n'importe qui
d'autre (c'est le principe du jeu) — seul l'affichage change, pas les
règles.

**5. Une carte réelle ne pouvait pas prolonger une suite si le bord était
déjà un joker.**
Celui-ci touchait directement au moteur. Exemple concret qui le déclenchait :
un groupe `2♠(joker), 3♦, Joker, 5♦, Joker` posé sur la table (donc
représentant 2-3-4-5-6 de Carreau) refusait l'As de Carreau en tête, alors
que c'est parfaitement valide (1 avant le 2). La fonction qui vérifie les
prolongations avait une règle trop large : "aucune carte ne peut prolonger
un bord déjà occupé par un joker", alors que la vraie règle est "un JOKER ne
peut pas se retrouver à côté d'un AUTRE joker" — une carte réelle, elle, n'a
aucun problème à se poser juste à côté d'un joker. J'ai aussi dû revoir le
calcul de "quelle valeur la carte suivante doit avoir" : il ne regardait que
les cartes réelles du groupe et ignorait où se trouvaient les jokers, ce qui
donnait la mauvaise valeur attendue dès qu'un joker se trouvait plus à
l'extérieur qu'une carte réelle (exactement le cas de l'exemple ci-dessus).

Comme pour les passes précédentes, j'ai rejoué tous les cas déjà corrigés
avant (9 avant Valet-Dame-Roi-As, 2e joker après Joker-Valet-Dame-Roi, 8
bloqué après 5-6-7-joker, brelans avec jokers, etc.) pour m'assurer qu'aucun
d'eux n'a été cassé par cette correction.

## 11. Corrections du 1er novembre (5e passe — messages d'erreur et affichage)

**1. Dans la fenêtre "S'étaler", les zones s'appelaient juste "Groupe 1" /
"Groupe 2" sans dire ce qu'elles attendaient.**
Chaque zone affiche maintenant le type de combinaison attendu à cet
endroit-là, tiré directement de la structure du contrat en cours : "Suite (0
/ 4 cartes)", "Brelan (0 / 3 cartes)", etc. Le compteur avance au fur et à
mesure que tu glisses des cartes dedans, donc tu vois tout de suite combien
il en manque.

**2. Un étalement refusé ne disait pas pourquoi — exemple du groupe de 5
cartes contre un contrat "suite de 4".**
Le jeu se contentait de refuser sans explication, ce qui forçait à deviner
par essais-erreurs (comme tu l'as fait en retirant une carte). Il y a
maintenant une fonction de diagnostic qui rejoue la même vérification que le
moteur mais, au lieu de répondre juste "oui/non", explique précisément ce qui
cloche : la bonne taille attendue, la bonne couleur attendue, la valeur de
brelan qui ne correspond pas, trop de jokers, etc. Message concret dans ce
cas précis : *"Groupe 2 (brelan attendu) : il faut exactement 3 cartes pour
ce brelan (tu en as 2)."*

**3. Demande générale : un message clair pour CHAQUE refus possible, à
l'étalement comme au rajout.**
C'est le plus gros morceau de cette passe. J'ai repris une par une toutes les
raisons pour lesquelles le jeu peut refuser une action et écrit un message
dédié pour chacune — déjà étalé, pas assez de cartes restantes en main,
mauvaise couleur, mauvaise valeur de brelan, trop de jokers dans un brelan,
joker collé à un autre joker, carte hors de la plage 1-14, sélection
invalide, carte "morte" (déjà jouée), étalement incomplet par rapport au
contrat, etc. Ces messages s'affichent maintenant directement dans
l'interface (fenêtres "S'étaler" et "Rajouter") au lieu du message générique
d'avant. Comme tu l'as demandé, ça doit aussi t'aider à comprendre les règles
en jouant, pas seulement à voir qu'une action a échoué.

**4 et 6. Impossible d'ajouter l'As de Carreau à un groupe 2(réel)-2(joker)
avant le 2, alors que ça devrait marcher.**
Vérifié à nouveau précisément sur ce cas (2 réel + 2 joker ensemble, puis
ajout de l'As avant) : c'est bien déjà réglé par la correction du moteur de
la passe précédente (celle sur les prolongations de suite). Rejoué avec un
test automatisé qui reproduit exactement ta configuration (As + 2 réel + 2
joker + Joker) : l'ajout fonctionne. Si ça coince encore chez toi sur une
configuration précise, dis-moi exactement quelles cartes sont dans le groupe
et laquelle tu essaies d'ajouter, avec le nouveau message d'erreur affiché —
il devrait maintenant dire précisément pourquoi si ça refuse encore.

**5. Rajouter un joker : le jeu demandait toujours "avant ou après ?" même
quand une seule réponse (ou aucune) était possible.**
Avant, cette question s'affichait systématiquement dès qu'on essayait
d'ajouter un joker sur une suite, même quand un seul côté — ou carrément
aucun des deux — pouvait réellement accueillir la carte. Le jeu vérifie
maintenant les deux positions avant d'afficher quoi que ce soit : si aucune
des deux n'est possible, le message d'erreur s'affiche directement (plus de
question inutile) ; si une seule est possible, le joker est ajouté
automatiquement à cet endroit sans rien demander ; la question "avant ou
après ?" ne s'affiche plus que dans le seul cas où les deux côtés
fonctionnent réellement et où il faut donc vraiment choisir.

**7. En réorganisant sa main avec les flèches, déplacer une carte "trop
vite" (bouclage en bout de main) l'échangeait avec la carte à l'autre bout
au lieu de la glisser normalement à côté de sa voisine.**
Le code déplaçait la carte en l'échangeant directement avec celle occupant
la position de destination — correct pour un déplacement d'un cran classique,
mais faux dès qu'il fallait "boucler" d'un bout de la main à l'autre : au
lieu de glisser toute la main d'un cran (comme une rotation), ça faisait un
simple échange des deux cartes aux extrémités. Remplacé par un vrai
déplacement : la carte est retirée de sa position puis réinsérée à la
position d'arrivée, ce qui décale naturellement toutes les cartes entre les
deux d'un cran — exactement le comportement "elle se replace derrière sa
voisine" que tu décrivais.

**8. À propos de "Mamie" / noms des joueurs dans les zones d'étalage.**
Vérification faite : ce n'était pas un bug, et il n'y avait rien à changer
dans le code. "Mamie" n'apparaît nulle part en dur dans `app.js` — c'était
seulement un exemple que j'utilisais dans mes explications. Le jeu affiche
déjà le vrai pseudo de chaque joueur dans le titre de sa zone ("Étalage de
Mamie" si elle s'appelle Mamie, "Étalage de Macron" si le joueur 1 s'appelle
Macron, etc.) — testé pour confirmer avec un joueur fictif nommé "Macron" :
la zone s'est bien appelée "Étalage de Macron".

Toutes les corrections ci-dessus ont été vérifiées avec des tests
automatisés (moteur de jeu + simulation complète dans un navigateur), et les
anciens scénarios de bugs des passes précédentes ont été rejoués pour
confirmer qu'aucun n'a été cassé par ces changements.

## 12. Corrections du 19 novembre (6e passe)

**1. Suite refusée alors qu'elle était bonne : "5-6-7-8-9" avec le 5, le 7 et
le 9 en jokers (et le même problème pour 7-8-9-10-11 avec un 2 à chaque bout).**
Ce n'était pas la taille du groupe, contrairement à ce que le message
laissait croire. Le moteur n'acceptait qu'UN SEUL joker "en trop" (au-delà de
ceux qui comblent un trou) dans une suite, par peur que deux jokers se
touchent. Or la vraie règle est : un joker au plus à CHAQUE bout (un avant la
première carte, un après la dernière), et jamais deux d'affilée. J'ai
réécrit ce calcul (`_placements_sequence`) : il accepte maintenant jusqu'à un
joker en trop de chaque côté, en tenant compte des limites (pas de place
avant l'As bas ni après l'As haut). Je l'ai vérifié contre une vérification
indépendante écrite à part sur 6 000 mains aléatoires : zéro divergence.

**2. Le message d'erreur disait "il faut exactement 3 cartes" alors que les
groupes plus grands que le minimum sont autorisés.**
Les nombres du contrat ("suite de 3", "brelan de 3"...) sont des MINIMUMS :
le moteur les a toujours traités ainsi (c'est pour ça que ton étalement à 4
cartes est passé sans problème sur ton téléphone), mais le texte d'erreur
disait "exactement" et masquait le vrai motif (les jokers, point 1). Le message
dit maintenant "au moins N cartes — tu peux en mettre plus, mais pas moins", et
n'apparaît plus que si le groupe est réellement trop petit. Les zones de la
fenêtre "S'étaler" affichent "Suite — 5 cartes (minimum 3)". C'est ce qui
expliquait aussi ta différence PC / téléphone : sur le PC ton groupe de 5
contenait 2 jokers en trop selon l'ancienne règle, sur le téléphone ton groupe
de 4 n'en avait pas.

**3. Un 2 posé à sa place normale est une vraie carte, pas un joker.**
Dans ta capture du téléphone (2♦ 3♦ 4♦ 5♦ puis un 2♣), le moteur prenait le
2♦ du bord pour un joker et refusait d'ajouter un joker juste avant. Il
analyse maintenant le RÔLE de chaque carte (`_analyser_groupe_suite`) : un 2
est une vraie carte si la valeur de sa place est 2 ET qu'il est de la couleur
de la suite (comme tu l'as décrit : un 3 de la même couleur à côté). Ici le
2♦ est donc une vraie carte, le 2♣ en fin de suite reste un joker, et le
joker ne peut aller qu'au début : le jeu le place tout seul, sans poser de
question. Au passage, les cartes d'une suite sont maintenant REMISES DANS
L'ORDRE à l'étalement (peu importe l'ordre où tu les as posées dans la
fenêtre) : tout le reste du moteur en dépend.

**4. Message d'erreur quand tu ajoutes un 2 à un brelan de 7 déjà plein de
jokers.**
Il disait que le 2 "ne peut pas s'y ajouter" comme si c'était à cause de sa
valeur ; le vrai motif est que le brelan a déjà le maximum de jokers (un de
plus que de cartes réelles). Le message l'explique maintenant. Quand un joker
ne peut aller ni au début ni à la fin d'une suite, un seul message clair
remplace les deux phrases accolées d'avant.

**5. "Terminer (main cachée)" supprimé, remplacé par la règle "d'un coup".**
Le bouton exigeait que toute la main se répartisse exactement selon le
contrat (et subissait le même défaut de règle que le point 1, d'où ton
refus). Il n'existe plus. À la place : si tu t'étales avec le bouton normal
"S'étaler" pour la première fois pendant un tour, puis que tu défausses ta
dernière carte dans CE MÊME tour, c'est "d'un coup" : les points de
l'adversaire sont doublés s'il ne s'était pas étalé (un adversaire déjà
étalé ne double pas). Les rajouts entre l'étalement et la dernière défausse
comptent aussi. Si tu t'étais étalé à un tour précédent, pas de bonus.
**Règle du doublement (confirmée par toi le 19 novembre)** : les points d'un
adversaire J1 ne sont doublés que si un autre joueur finit "d'un coup", ET que
J1 ne s'est pas étalé ET qu'il a encore toutes ses cartes en main (aucune
carte à lui posée sur la table). Chaque adversaire est évalué séparément.

**6. Pioche épuisée.**
Avant : la défausse était remélangée au hasard en gardant sa carte du dessus.
Maintenant : toutes les cartes qui ne sont ni en main ni étalées (donc la
défausse) forment la nouvelle pioche, retournée SANS mélange comme un vrai
tas : la dernière carte défaussée se retrouve tout en bas, la toute première
défaussée est la première piochée. Ça se déclenche au moment où quelqu'un
pioche dans la pioche vide (tu peux toujours reprendre la carte du dessus de
la défausse à la place). L'interface prévient dans ce cas. Si la pioche ET
la défausse sont vides (quasi impossible), un message l'explique.

**7. Glisser-déposer dans la main.**
À la souris : attrape une carte et glisse-la ; un trait doré montre où elle
s'insère. Sur téléphone : APPUI LONG sur la carte puis glisse (un balayage
rapide continue de faire défiler la main normalement). La main défile toute
seule quand tu approches d'un bord. Les flèches ◀ ▶ restent disponibles.

Tests : moteur (cas de tes captures + 6 000 mains aléatoires contre une
vérification indépendante), puis navigateur (étalements, rajouts, messages,
pioche retournée, règle "d'un coup", glisser-déposer à la souris ET au doigt
simulé), et rejeu des scénarios des passes précédentes.


## 13. Corrections du 17 décembre (7e passe)

**1. Brelan de 2 seuls : maintenant valide (capture 16:35, "2 brelans de 4").**
Le moteur comptait TOUS les 2 comme des jokers dans un brelan, donc 2♠ 2♠ 2♣ 2♦
ressemblait à "4 jokers sans carte réelle" et était refusé. La règle que tu as
donnée : un brelan de 2 est un brelan de vraies cartes (ce sont les mêmes
cartes, elles ont le droit de se toucher). Dans `brelan_valide`, s'il n'y a AUCUNE
carte normale dans le groupe, les 2 sont des vraies cartes et seuls les Jokers
restent des jokers. Un groupe fait UNIQUEMENT de Jokers reste refusé, avec un
message dédié ("un brelan ne peut pas être fait uniquement de jokers").
Exemples : 2-2-2 valide ; 2-2-Joker valide ; 2-Joker-Joker valide (Joker 2
Joker) ; Joker-Joker-Joker refusé ; 2-2-2-5 refusé (le 5 est la seule vraie
carte, les 2 y sont des jokers : 3 jokers pour 1 carte réelle). Sur la table,
les 2 d'un brelan de 2 n'ont plus l'étoile "joker" puisque ce sont de vraies
cartes. Rajouts sur un brelan de 2 : un autre 2 passe toujours ; un Joker passe
tant qu'il n'y a pas plus de jokers que de vraies cartes + 1 ; un 5 est refusé
avec le message "ce groupe est un brelan de 2".

**2. Le bug des captures 16:02 / 16:03 : Joker 9♣ Joker Joker sur la table.**
Le groupe 9♣ + 2 jokers est un BRELAN valide (2 jokers pour 1 carte réelle). Mais
le moteur ne gardait pas le type des groupes posés et le devinait à partir des
cartes : avec une seule carte réelle, 9♣ Joker Joker était pris pour une SUITE,
où le moteur ne regardait que la carte du bord (le 9♣, une vraie carte) pour
accepter un 3e joker, sans vérifier que le groupe entier restait valide. Il
suffisait donc d'ajouter un joker pour obtenir 3 jokers pour 1 carte réelle, donc
forcément deux jokers côte à côte.
Correction de fond : chaque groupe posé mémorise désormais son TYPE (brelan ou
suite), connu au moment de l'étalement grâce au contrat. Le rajout applique
uniquement les règles de ce type, sans jamais deviner. Au passage, ça corrige un
défaut voisin : on ne peut plus ajouter un 9♥ à une suite en trèfle en le prenant
pour un brelan.
Ta règle ("il n'y a qu'une règle sur les jokers : jamais deux à côté, et par joker
j'entends les 2 et les Jokers") est donc appliquée partout : dans un brelan avec
R cartes réelles, au plus R+1 jokers/2 (jokers du brelan de 2 exceptés, voir
point 1) ; dans une suite, un seul joker par bout et un seul par trou.
Pour la capture 16:05 (2♥ ajouté au groupe Joker 9 Joker) : le refus était bon
(un 2 est un joker) ; il l'est toujours, avec le message du bon type de groupe
("ce brelan de 9 contient déjà 2 joker(s)..." ou, pour une suite, "un joker à
chaque bout").

**3. Jokers de part et d'autre du 9, rangés à l'étalement (capture 16:02).**
Comme pour les suites (point 3 de la section 12), les brelans sont maintenant
RANGÉS à l'étalement : peu importe l'ordre où tu as posé 9♣, Joker, Joker dans la
fenêtre "S'étaler", le groupe apparaît sur la table sous la forme Joker 9♣ Joker
(les jokers intercalés autour des cartes réelles : d'abord les deux bouts, puis
l'intérieur). Si l'ordre que tu as posé convient déjà, il est conservé. Le même
rangement est refait après chaque rajout sur un brelan. L'affichage utilise le
type envoyé par le serveur, avec un filet de sécurité côté navigateur si jamais
deux jokers se retrouvaient côte à côte.
Une suite 9♣ + 2 jokers (contrat de suites) est, elle, rangée Joker 9♣ Joker
(8-9-10), la seule disposition valide.

**4. Question : "quand la pioche est vide, tu remets comment la nouvelle pioche ?"**
(inchangé depuis la section 12, point 6, rappelé ici). Au moment où quelqu'un
clique sur la pioche alors qu'elle est vide, TOUTE la défausse est retournée
sans être mélangée pour former la nouvelle pioche : la carte défaussée en
premier est piochée en premier, la dernière défaussée est tout en bas. La
défausse est alors vide jusqu'à la prochaine défausse.

Tests : moteur (tes captures, 20 000 mains aléatoires contre une définition
indépendante du brelan : zéro divergence ; 3 000 rajouts aléatoires : jamais de
groupe invalide ni de jokers voisins), navigateur avec de vrais clics (étalement
de la capture 16:35, brelan 9♣ + 2 jokers rangé, 3e joker et 2♥ refusés sans
question avant/après, vrai 9 accepté, brelan de 2), et rejeu de tous les
scénarios des passes précédentes. J'ai aussi remis à jour trois attentes de mes
anciens tests qui dataient d'avant la section 12.
