import random as rd
import uuid
import itertools

CONTRATS = {
    1: [("brelan", 3), ("brelan", 3)],
    2: [("suite", 3), ("suite", 3)],
    3: [("suite", 4), ("brelan", 3)],
    4: [("brelan", 4), ("brelan", 4)],
    5: [("suite", 5), ("brelan", 3)],
    6: [("brelan", 3), ("brelan", 3), ("brelan", 3)],
    7: [("suite", 7)],
    8: [("suite", 6), ("brelan", 3)],
    9: [("suite", 4), ("suite", 4)],
    10: [("brelan", 5), ("brelan", 5)],
    11: [("suite", 9)]
}

# AJOUT : description "humaine" de chaque contrat pour l'affichage dans l'interface.
DESCRIPTIONS_CONTRATS = {
    1: "2 brelans de 3 cartes",
    2: "2 suites de 3 cartes",
    3: "1 suite de 4 cartes + 1 brelan de 3 cartes",
    4: "2 brelans de 4 cartes",
    5: "1 suite de 5 cartes + 1 brelan de 3 cartes",
    6: "3 brelans de 3 cartes",
    7: "1 suite de 7 cartes",
    8: "1 suite de 6 cartes + 1 brelan de 3 cartes",
    9: "2 suites de 4 cartes",
    10: "2 brelans de 5 cartes",
    11: "1 suite de 9 cartes",
}

# AJOUT : pour que les messages du journal se lisent naturellement
# ("Léo a défaussé Roi de Coeur" plutôt que "13 de Coeur").
NOMS_VALEURS = {1: "As", 11: "Valet", 12: "Dame", 13: "Roi"}


def nom_valeur(valeur):
    return NOMS_VALEURS.get(valeur, str(valeur))


class Carte:
    def __init__(self, valeur, couleur):
        self.valeur = valeur
        self.couleur = couleur
        self.points = self.calculer_points()
        # AJOUT : identifiant unique. Indispensable en ligne : le paquet contient
        # 2 jeux de 52 cartes, donc deux "7 de Coeur" existent en même temps.
        # On ne peut pas désigner une carte précise juste avec valeur+couleur,
        # ni compter sur l'égalité d'objets Python une fois passé par du JSON
        # (voir mes remarques dans le README à ce sujet).
        self.id = uuid.uuid4().hex

    def calculer_points(self):
        if self.valeur == 0:
            return 50
        elif self.valeur == 2:
            return 20
        elif self.valeur == 1:
            return 11
        elif self.valeur >= 10:
            return 10
        else:
            return self.valeur

    def est_joker(self):
        # AJOUT : petit utilitaire pour que le frontend affiche un badge "wild"
        return self.valeur == 0 or self.valeur == 2

    def to_dict(self):
        # AJOUT : représentation JSON envoyée au navigateur
        return {
            "id": self.id,
            "valeur": self.valeur,
            "couleur": self.couleur,
            "points": self.points,
            "joker": self.est_joker(),
            "label": repr(self),
        }

    def __repr__(self):
        if self.valeur == 0:
            return "Joker"
        else:
            return f"{nom_valeur(self.valeur)} de {self.couleur}"


class joueur:
    def __init__(self, pseudo):
        self.nom = pseudo
        self.main = []
        self.score = 0
        self.est_etale = False

    def to_dict_public(self):
        # AJOUT : ce que les AUTRES joueurs ont le droit de voir (pas leur main !)
        return {
            "nom": self.nom,
            "nb_cartes": len(self.main),
            "score": self.score,
            "est_etale": self.est_etale,
        }


class Partie:
    def __init__(self, liste_joueurs):
        self.joueurs = [joueur(pseudo) for pseudo in liste_joueurs]
        self.pioche = []
        self.defausse = []
        self.tapis = []
        self.joueur_actif = 0
        self.niveau_actuel = 1
        # AJOUT : sert à interdire de se défausser avant d'avoir pioché,
        # et à interdire de piocher deux fois dans le même tour.
        self.a_pioche_ce_tour = False
        # AJOUT : vrai si le joueur actif s'est étalé PENDANT ce tour-ci (et
        # pas lors d'un tour précédent). Sert à la règle "d'un coup" : se
        # poser puis défausser sa dernière carte dans le même tour.
        self.etale_ce_tour = False
        self.journal = []  # AJOUT : petit fil d'activité pour l'interface
        # AJOUT : index de celui qui "distribue" cette manche. Sert à savoir
        # qui commence à jouer (toujours le joueur suivant le distributeur).
        self.index_distributeur = 0
        # AJOUT : instantané du résultat de la dernière mène terminée, lu une
        # seule fois par server.py pour déclencher l'animation de transition.
        self.dernier_resultat_mene = None

    def log(self, message):
        # AJOUT : historique des dernières actions, envoyé aux joueurs
        self.journal.append(message)
        self.journal = self.journal[-30:]

    def generer_paquet(self):
        couleurs = ["Coeur", "Pique", "Carreau", "Trefle"]
        for i in range(2):
            for couleur in couleurs:
                for valeur in range(1, 14):
                    carte = Carte(valeur, couleur)
                    self.pioche.append(carte)
            for j in range(2):
                carte = Carte(0, "Joker")
                self.pioche.append(carte)

    def melanger_paquet(self):
        rd.shuffle(self.pioche)

    def distribuer(self):
        for j in self.joueurs:
            for i in range(11):
                carte = self.pioche.pop()
                j.main.append(carte)

    def entamer_manche(self):
        # AJOUT : regroupe toute la mise en place d'une manche, telle que tu
        # l'as décrite : on distribue 11 cartes à chacun, PUIS on retourne une
        # carte de la pioche pour démarrer la défausse (cette carte ne compte
        # pour la main de personne), et c'est au joueur suivant le
        # distributeur de jouer en premier — il pourra choisir de prendre
        # cette carte retournée ou de piocher normalement, exactement comme un
        # tour normal.
        self.generer_paquet()
        self.melanger_paquet()
        self.distribuer()

        if self.pioche:
            carte_retournee = self.pioche.pop()
            self.defausse.append(carte_retournee)

        distributeur = self.joueurs[self.index_distributeur]
        self.joueur_actif = (self.index_distributeur + 1) % len(self.joueurs)
        self.a_pioche_ce_tour = False
        self.etale_ce_tour = False

        premier_joueur = self.joueurs[self.joueur_actif]
        if self.defausse:
            self.log(
                f"{distributeur.nom} distribue et retourne {self.defausse[-1]}. "
                f"À {premier_joueur.nom} de jouer."
            )
        else:
            self.log(f"{distributeur.nom} distribue. À {premier_joueur.nom} de jouer.")

    def trouver_carte(self, main, carte_id):
        # AJOUT : retrouve l'OBJET carte correspondant à un id dans une main.
        # C'est ce qui permet à action_etaler de fonctionner correctement :
        # comme on repasse le même objet (pas une copie reconstruite depuis le
        # JSON du client), le "if carte in joueur_actuel.main" plus bas continue
        # de fonctionner tel que tu l'avais écrit.
        for carte in main:
            if carte.id == carte_id:
                return carte
        return None

    def recycler_defausse_en_pioche(self):
        """AJOUT : quand la pioche est épuisée, TOUTES les cartes qui ne sont
        ni dans une main ni étalées sur la table (c'est-à-dire la défausse)
        forment une nouvelle pioche — retournée telle quelle, SANS mélanger,
        comme on le ferait avec un vrai tas : la carte défaussée en dernier
        se retrouve tout en bas de la nouvelle pioche, et la toute première
        carte défaussée sera la première piochée.

        (Avant : la défausse était remélangée au hasard en gardant sa carte du
        dessus — ce n'est plus le cas.) Renvoie True si une nouvelle pioche a
        été constituée."""
        if self.pioche or not self.defausse:
            return False
        # self.pioche.pop() prend la FIN de la liste : on inverse donc l'ordre
        # de la défausse (dernière défaussée -> fond de la pioche, première
        # défaussée -> dessus de la pioche).
        self.pioche = list(reversed(self.defausse))
        self.defausse = []
        self.log(
            f"La pioche est épuisée : la défausse ({len(self.pioche)} cartes) est retournée "
            f"sans être mélangée pour former une nouvelle pioche."
        )
        return True

    def action_piocher(self, source):
        # CORRECTION : renvoie (succes, message) comme les autres actions,
        # pour pouvoir expliquer précisément un refus.
        joueur_actuel = self.joueurs[self.joueur_actif]

        if self.a_pioche_ce_tour:
            print("Tu as déjà pioché ce tour-ci !")
            return False, "Tu as déjà pioché ce tour-ci : maintenant, joue ou défausse une carte."

        if source == "pioche":
            if len(self.pioche) == 0:
                if not self.recycler_defausse_en_pioche():
                    print("Plus aucune carte disponible, ni en pioche ni en défausse !")
                    return False, "Il n'y a plus aucune carte à piocher : la pioche et la défausse sont toutes les deux vides."

            carte = self.pioche.pop()
            joueur_actuel.main.append(carte)
            self.a_pioche_ce_tour = True
            self.log(f"{joueur_actuel.nom} a pioché une carte.")
            return True, None

        elif source == "defausse":
            if len(self.defausse) == 0:
                print("La défausse est vide !")
                return False, "La défausse est vide : il n'y a aucune carte à reprendre."
            carte = self.defausse.pop()
            joueur_actuel.main.append(carte)
            self.a_pioche_ce_tour = True
            self.log(f"{joueur_actuel.nom} a repris {carte} dans la défausse.")
            return True, None

        return False, "Source de pioche invalide."

    def action_etaler(self, groupes_proposes):
        # CORRECTION : renvoie désormais (succes, message) au lieu d'un
        # simple booléen, pour que le joueur sache PRÉCISÉMENT pourquoi un
        # étalement est refusé au lieu d'un message générique à chaque fois.
        joueur_actuel = self.joueurs[self.joueur_actif]

        if joueur_actuel.est_etale:
            print(f"{joueur_actuel.nom} est déjà étalé !")
            return False, "Tu es déjà étalé : impossible de le refaire une seconde fois dans la même manche."

        if verifier_contrat(self.niveau_actuel, groupes_proposes):
            # CORRECTION : il faut toujours garder au moins une carte "morte"
            # à défausser normalement pour signifier qu'on a fini — ce n'est
            # jamais l'étalement lui-même qui doit vider la main à 0.
            nb_cartes_utilisees = sum(len(groupe) for groupe in groupes_proposes)
            if nb_cartes_utilisees >= len(joueur_actuel.main):
                print(f"{joueur_actuel.nom} doit garder au moins une carte à défausser pour terminer.")
                return False, "Il faut garder au moins une carte en main pour pouvoir la défausser normalement : ton étalement utilise toute ta main."

            print(f"Félicitations {joueur_actuel.nom} ! Contrat validé.")
            joueur_actuel.est_etale = True
            self.etale_ce_tour = True

            # AJOUT : les cartes d'une suite sont rangées dans l'ordre réel de
            # la suite (le moteur en a besoin pour les rajouts ultérieurs et
            # pour distinguer un vrai "2" d'un joker) — peu importe l'ordre
            # dans lequel le joueur les avait déposées.
            # De même pour un brelan : les jokers sont intercalés autour des
            # cartes réelles (jamais deux de suite), ex. 9♣ + 2 jokers ->
            # Joker 9♣ Joker. Chaque groupe mémorise aussi son TYPE (brelan /
            # suite) : c'est lui, et non une devinette sur les cartes, qui
            # décide ensuite des règles de rajout (9♣ + 2 jokers est un brelan
            # ici, mais pourrait aussi être une suite dans un autre contrat).
            groupes_ranges = []
            for (type_voulu, _), groupe in zip(CONTRATS[self.niveau_actuel], groupes_proposes):
                if type_voulu == "suite":
                    cartes_rangees = normaliser_suite(groupe) or list(groupe)
                else:
                    cartes_rangees = normaliser_brelan(groupe)
                groupes_ranges.append((type_voulu, cartes_rangees))

            for _, groupe in groupes_ranges:
                for carte in groupe:
                    if carte in joueur_actuel.main:
                        joueur_actuel.main.remove(carte)

            # AJOUT : chaque groupe posé mémorise qui l'a étalé, pour que
            # l'affichage puisse regrouper le tapis par "zone" de joueur.
            for type_voulu, groupe in groupes_ranges:
                self.tapis.append({"proprietaire": joueur_actuel.nom, "cartes": groupe, "type": type_voulu})
            self.log(f"{joueur_actuel.nom} a validé son contrat et s'est étalé !")
            return True, None
        else:
            print(f"Échec ! Le contrat proposé par {joueur_actuel.nom} est invalide.")
            raison = diagnostiquer_etalement(self.niveau_actuel, groupes_proposes)
            return False, raison or "Cet étalement ne correspond pas au contrat demandé."

    def action_rajouter(self, index_carte_main, index_groupe_tapis, position="fin"):
        # CORRECTION : renvoie désormais (succes, message) au lieu d'un
        # simple booléen — message explique PRÉCISÉMENT pourquoi un rajout
        # échoue (couleur, valeur attendue, joker à côté d'un joker, etc.)
        # au lieu du générique "cette carte ne peut pas être ajoutée".
        joueur_actuel = self.joueurs[self.joueur_actif]

        if not joueur_actuel.est_etale:
            print(f"Action refusée : {joueur_actuel.nom} doit s'étaler avant de faire un rajout.")
            return False, "Tu dois d'abord t'étaler toi-même avant de pouvoir rajouter une carte sur la table."

        # AJOUT : garde-fous sur les index (le code original suppose des index
        # toujours valides ; en ligne, mieux vaut ne jamais faire confiance
        # aveuglément à ce qu'envoie un navigateur).
        if not (0 <= index_carte_main < len(joueur_actuel.main)):
            return False, "Cette carte n'est plus dans ta main."
        if not (0 <= index_groupe_tapis < len(self.tapis)):
            return False, "Ce groupe n'existe plus sur la table."

        # CORRECTION : même principe que pour action_etaler — il faut
        # toujours garder au moins une carte "morte" à défausser normalement.
        # Un rajout ne doit jamais être LA carte qui vide la main à 0.
        if len(joueur_actuel.main) <= 1:
            print(f"{joueur_actuel.nom} doit garder sa dernière carte pour la défausser.")
            return False, "Il faut garder au moins une carte en main pour la défausser normalement : impossible de rajouter ta toute dernière carte."

        carte = joueur_actuel.main[index_carte_main]
        groupe_cible = self.tapis[index_groupe_tapis]["cartes"]
        # CORRECTION (captures du 17/12) : on applique les règles du TYPE du
        # groupe (mémorisé à l'étalement), sans jamais tester "est-ce que ça
        # ferait aussi un brelan / une suite ?". Avant, un brelan 9♣ + 2 jokers
        # était pris pour une suite au rajout : on pouvait lui ajouter un
        # 3e joker (Joker 9♣ Joker Joker), avec deux jokers côte à côte.
        type_groupe = type_groupe_tapis(self.tapis[index_groupe_tapis])

        groupe_test = groupe_cible + [carte]
        nouvelle_taille = len(groupe_test)

        position_effective = "fin"
        valide = False

        if type_groupe == "brelan":
            valide = brelan_valide(groupe_test, nouvelle_taille)
        else:
            # CORRECTION : un groupe déjà posé est, par construction, déjà
            # une suite valide SANS trou interne ouvert (tous les trous ont
            # forcément déjà été comblés par un joker pour qu'il soit valide
            # au départ). La SEULE façon d'y ajouter une carte est donc de
            # prolonger l'une des deux extrémités — jamais de "glisser" une
            # carte au milieu. On vérifie ça précisément plutôt que de
            # rejouer suite_valide sur le tas complet (qui, ne sachant pas où
            # se trouve chaque carte, devait rester prudent sur le nombre de
            # jokers "en trop" tolérés).
            if carte.valeur not in (0, 2):
                # Carte réelle : sa place est déterminée par sa valeur, pas
                # besoin de demander — on essaie les deux côtés.
                if _extension_suite_ok(groupe_cible, carte, "debut"):
                    position_effective = "debut"
                    valide = True
                elif _extension_suite_ok(groupe_cible, carte, "fin"):
                    position_effective = "fin"
                    valide = True
            else:
                # Joker/2 : ambigu, on respecte le côté choisi par le joueur.
                if _extension_suite_ok(groupe_cible, carte, position):
                    position_effective = position
                    valide = True

        if valide:
            carte_jetee = joueur_actuel.main.pop(index_carte_main)
            if position_effective == "debut":
                self.tapis[index_groupe_tapis]["cartes"].insert(0, carte_jetee)
            else:
                self.tapis[index_groupe_tapis]["cartes"].append(carte_jetee)
            if type_groupe == "brelan":
                # Un brelan n'a pas de "bout" : on re-range les jokers pour
                # qu'aucun ne soit à côté d'un autre.
                self.tapis[index_groupe_tapis]["cartes"] = normaliser_brelan(self.tapis[index_groupe_tapis]["cartes"])
            print(f"Rajout réussi ! {carte} a été ajoutée.")
            self.log(f"{joueur_actuel.nom} a rajouté {carte_jetee} sur le tapis.")
            return True, None
        else:
            print("Rajout impossible : la carte ne rentre pas dans ce groupe.")
            if carte.valeur in (0, 2) and type_groupe != "brelan":
                raison = diagnostiquer_rajout_joker(groupe_cible, carte, position)
            else:
                raison = diagnostiquer_rajout_carte_reelle(groupe_cible, carte, type_groupe)
            return False, raison or "Cette carte ne peut pas être ajoutée à ce groupe."

    def positions_rajout_possibles(self, index_carte_main, index_groupe_tapis):
        # AJOUT : vérification "à blanc" (ne modifie rien) utilisée par le
        # client avant d'afficher le choix "avant / après" pour un joker sur
        # une suite — pour ne JAMAIS poser la question si aucune des deux
        # options ne peut de toute façon fonctionner (demande explicite :
        # "ne pas demander la question avant/après puisqu'il ne peut aller
        # nulle part, mettre le message d'erreur directement").
        joueur_actuel = self.joueurs[self.joueur_actif]
        if not (0 <= index_carte_main < len(joueur_actuel.main)):
            return {"debut": False, "fin": False}
        if not (0 <= index_groupe_tapis < len(self.tapis)):
            return {"debut": False, "fin": False}

        carte = joueur_actuel.main[index_carte_main]
        groupe_cible = self.tapis[index_groupe_tapis]["cartes"]
        if type_groupe_tapis(self.tapis[index_groupe_tapis]) == "brelan":
            # Un brelan n'a pas de côté : s'il accepte la carte, on ne propose
            # qu'une seule "position" pour ne jamais poser la question avant/après.
            ok = brelan_valide(groupe_cible + [carte], len(groupe_cible) + 1)
            return {"debut": False, "fin": ok}
        return {
            "debut": _extension_suite_ok(groupe_cible, carte, "debut"),
            "fin": _extension_suite_ok(groupe_cible, carte, "fin"),
        }

    def action_defausser(self, index_carte):
        joueur_actuel = self.joueurs[self.joueur_actif]

        if not (0 <= index_carte < len(joueur_actuel.main)):
            return False

        carte_defausse = joueur_actuel.main.pop(index_carte)
        self.defausse.append(carte_defausse)
        self.a_pioche_ce_tour = False  # AJOUT : le prochain joueur doit repiocher
        self.log(f"{joueur_actuel.nom} a défaussé {carte_defausse}.")

        # Vérification fin de mène
        if len(joueur_actuel.main) == 0:
            print(f"\n🎉 INCROYABLE ! {joueur_actuel.nom} a vidé sa main et remporte la mène !")
            self.fin_de_mene(joueur_actuel)
        else:
            self.joueur_actif = (self.joueur_actif + 1) % len(self.joueurs)
            self.etale_ce_tour = False

        return True

    def fin_de_mene(self, joueur_gagnant):
        # CORRECTION : c'est l'inverse de ce que j'avais codé — le gagnant de
        # la mène ne marque RIEN, ce sont les perdants qui encaissent CHACUN
        # les points de LEUR PROPRE main (pas un total reversé au gagnant).
        # Comme au golf : moins on a de points, mieux c'est, et c'est le
        # score total le plus BAS qui l'emporte à la fin de la partie (voir
        # gagnant_partie ci-dessous).
        # CORRECTION (remplace "Terminer main cachée") : il y a "d'un coup" quand
        # le gagnant s'est étalé pour la PREMIÈRE fois pendant CE MÊME tour —
        # puis a défaussé sa dernière carte. Dans ce cas, les points de chaque
        # adversaire qui ne s'était pas étalé sont DOUBLÉS. (Un joueur déjà
        # étalé lors d'un tour précédent ne bénéficie pas du bonus.)
        d_un_coup = not (joueur_gagnant.est_etale and not self.etale_ce_tour)
        details_perdants = []

        for j in self.joueurs:
            if j != joueur_gagnant:
                points_perdant = sum(carte.points for carte in j.main)
                # Règle exacte : un perdant n'est doublé que s'il ne s'est PAS
                # étalé et a encore TOUTES ses cartes en main (aucune carte à
                # lui posée sur la table).
                a_pose_des_cartes = any(g["proprietaire"] == j.nom for g in self.tapis)
                double = d_un_coup and not j.est_etale and not a_pose_des_cartes
                if double:
                    points_perdant *= 2
                    print(f"Bonus ! {joueur_gagnant.nom} a fini d'un coup : les points de {j.nom} sont doublés !")
                j.score += points_perdant
                details_perdants.append({"nom": j.nom, "points": points_perdant, "double": double})
                print(f"{j.nom} marque {points_perdant} points ce tour-ci (score total : {j.score}).")

        print(f"🏆 {joueur_gagnant.nom} remporte la mène et ne marque aucun point !\n")
        self.log(f"Fin de la mène : {joueur_gagnant.nom} gagne (0 point), les autres joueurs marquent les points de leur main.")

        niveau_termine = self.niveau_actuel
        self.niveau_actuel += 1

        # AJOUT : instantané du résultat de cette mène, lu par server.py juste
        # après l'appel qui a déclenché cette fin de mène, pour afficher une
        # animation de transition côté interface (qui a gagné, le classement,
        # le prochain contrat).
        resultat = {
            "gagnant": joueur_gagnant.nom,
            "bonus_d_un_coup": d_un_coup,
            "details_perdants": details_perdants,
            "niveau_termine": niveau_termine,
            "description_contrat_termine": DESCRIPTIONS_CONTRATS.get(niveau_termine, ""),
            # Classement du MEILLEUR au moins bon : score le plus bas d'abord.
            "classement": sorted(
                [{"nom": j.nom, "score": j.score} for j in self.joueurs],
                key=lambda x: x["score"],
            ),
        }

        if self.niveau_actuel > 11:
            print("========================================")
            print("🏁 FIN DE LA PARTIE GLOBALE !")
            print("========================================")
            gagnant_partie = self.gagnant_partie()
            print(f"Le grand vainqueur est {gagnant_partie.nom} avec le score le plus bas : {gagnant_partie.score} points !")
            self.log(f"Partie terminée ! Vainqueur : {gagnant_partie.nom} (score le plus bas : {gagnant_partie.score} points).")
            resultat["partie_terminee"] = True
            resultat["prochain_niveau"] = None
            resultat["prochain_contrat_description"] = None
            self.dernier_resultat_mene = resultat
            return

        print(f"--- TOUT LE MONDE PASSE AU CONTRAT {self.niveau_actuel} ! ---\n")

        self.pioche = []
        self.defausse = []
        self.tapis = []

        for j in self.joueurs:
            j.main = []
            j.est_etale = False

        # AJOUT : le distributeur tourne à chaque manche (sinon le même
        # joueur déciderait toujours en premier de prendre ou non la carte
        # retournée). entamer_manche() s'occupe de tout le reste : distribuer,
        # retourner une carte, et désigner qui commence.
        self.index_distributeur = (self.index_distributeur + 1) % len(self.joueurs)
        self.entamer_manche()

        resultat["partie_terminee"] = False
        resultat["prochain_niveau"] = self.niveau_actuel
        resultat["prochain_contrat_description"] = DESCRIPTIONS_CONTRATS.get(self.niveau_actuel, "")
        self.dernier_resultat_mene = resultat

    def est_terminee(self):
        # AJOUT
        return self.niveau_actuel > 11

    def gagnant_partie(self):
        # CORRECTION : le score le plus BAS gagne (les points sont une
        # pénalité, pas une récompense).
        return min(self.joueurs, key=lambda j: j.score)


# --- LES FONCTIONS DE VÉRIFICATION ---
#
# AJOUT (v2) : plusieurs corrections suite à des parties jouées en vrai :
#   - un "2" peut être utilisé soit comme un joker, soit comme une vraie
#     carte de valeur 2 à sa place naturelle (au choix, selon ce qui rend le
#     groupe valide) — auparavant il était TOUJOURS considéré comme joker,
#     ce qui empêchait par exemple "As, 2 (vraie carte), 2 (joker)".
#   - l'As peut aussi servir de carte haute, juste après le Roi
#     (Valet, Dame, Roi, As).
#   - dans un brelan, deux jokers ne doivent jamais se "suivre" non plus :
#     avec R cartes réelles, on ne peut pas avoir plus de R+1 jokers (il faut
#     pouvoir les intercaler entre/autour des cartes réelles).


def _placements_sequence(valeurs_triees, nb_jokers):
    """Cœur du calcul pour une suite : étant donné des valeurs réelles déjà
    triées (distinctes) et un nombre de jokers disponibles, renvoie la liste
    des façons VALIDES de répartir les jokers "en trop" aux deux bouts, sous
    forme de couples (nb_à_gauche, nb_à_droite). Liste vide = suite
    impossible.

    Règles :
    - un trou d'une seule carte entre deux cartes réelles se comble avec UN
      joker ; un trou plus large est impossible (il faudrait deux jokers
      d'affilée, interdit) ;
    - les jokers restants une fois les trous comblés vont aux extrémités, au
      plus UN à gauche (avant la 1ère carte, si ce n'est pas déjà l'As bas)
      et au plus UN à droite (après la dernière, si ce n'est pas déjà l'As
      haut) : deux jokers du même côté se toucheraient.

    CORRECTION (5-6-7-8-9 avec 5, 7 et 9 en jokers) : l'ancienne version
    n'autorisait qu'UN seul joker en trop au total, alors que la règle est
    "un par bout" — un joker à chaque extrémité est parfaitement valide."""
    trous = 0
    for i in range(len(valeurs_triees) - 1):
        ecart = valeurs_triees[i + 1] - valeurs_triees[i]
        if ecart == 0 or ecart >= 3:
            return []
        if ecart == 2:
            trous += 1

    surplus = nb_jokers - trous
    if surplus < 0:
        return []

    place_gauche = valeurs_triees[0] > 1
    place_droite = valeurs_triees[-1] < 14

    options = []
    for a_gauche in (0, 1):
        for a_droite in (0, 1):
            if a_gauche + a_droite != surplus:
                continue
            if a_gauche and not place_gauche:
                continue
            if a_droite and not place_droite:
                continue
            options.append((a_gauche, a_droite))
    return options


def _sequence_valide_depuis_valeurs(valeurs_triees, nb_jokers):
    return bool(_placements_sequence(valeurs_triees, nb_jokers))


def _analyser_brelan(cartes):
    """Lit un groupe comme un brelan. Renvoie (valeur, cartes_reelles,
    cartes_jokers) ou None si ce n'est pas un brelan valide.

    Règles :
    - les cartes "normales" (ni Joker ni "2") doivent toutes avoir la même
      valeur ; les Jokers et les "2" jouent alors le rôle de jokers ;
    - EXCEPTION (brelan de 2) : s'il n'y a AUCUNE carte normale, les "2" sont de
      vraies cartes (ce sont bien les mêmes cartes, donc elles peuvent se
      toucher) et seuls les Jokers restent des jokers. Un groupe fait
      UNIQUEMENT de Jokers n'est jamais un brelan ;
    - deux jokers ne doivent jamais se toucher : avec R cartes réelles il y a
      R+1 emplacements (avant, entre, après), donc au plus R+1 jokers."""
    normales = [c for c in cartes if c.valeur not in (0, 2)]
    if normales:
        valeur = normales[0].valeur
        if any(c.valeur != valeur for c in normales):
            return None
        reelles = normales
        jokers = [c for c in cartes if c.valeur in (0, 2)]
    else:
        deux = [c for c in cartes if c.valeur == 2]
        if not deux:
            return None  # que des jokers (ou rien) : pas de valeur de brelan
        valeur = 2
        reelles = deux
        jokers = [c for c in cartes if c.valeur == 0]

    if len(jokers) > len(reelles) + 1:
        return None
    return valeur, reelles, jokers


def brelan_valide(liste_cartes, taille_voulue):
    if len(liste_cartes) < taille_voulue:
        return False
    return _analyser_brelan(liste_cartes) is not None


def suite_valide(liste_cartes, taille_voulue):
    if len(liste_cartes) < taille_voulue:
        return False

    jokers_purs = [c for c in liste_cartes if c.valeur == 0]
    deux = [c for c in liste_cartes if c.valeur == 2]
    autres = [c for c in liste_cartes if c.valeur not in (0, 2)]

    if not autres and not deux:
        return False  # rien pour former une suite (que des jokers "purs")

    # On essaie toutes les combinaisons possibles : chaque "2" peut être
    # utilisé comme un joker, OU comme une vraie carte de valeur 2 (auquel
    # cas sa couleur doit correspondre à la suite, comme toute carte
    # normale). Le nombre de "2" dans un même groupe est toujours petit (au
    # pire 8 dans tout le jeu), donc essayer toutes les combinaisons reste
    # très rapide.
    for choix in itertools.product([False, True], repeat=len(deux)):
        cartes_normales = list(autres)
        nb_jokers = len(jokers_purs)

        for utilise_comme_carte_normale, carte in zip(choix, deux):
            if utilise_comme_carte_normale:
                cartes_normales.append(carte)
            else:
                nb_jokers += 1

        if not cartes_normales:
            continue  # aucune carte "normale" dans cette combinaison -> pas de couleur de référence

        couleur_suite = cartes_normales[0].couleur
        if any(c.couleur != couleur_suite for c in cartes_normales):
            continue

        valeurs = sorted(c.valeur for c in cartes_normales)
        if _sequence_valide_depuis_valeurs(valeurs, nb_jokers):
            return True

        # L'As peut aussi être une carte haute (Valet, Dame, Roi, As).
        if 1 in valeurs:
            valeurs_as_haut = sorted(14 if v == 1 else v for v in valeurs)
            if _sequence_valide_depuis_valeurs(valeurs_as_haut, nb_jokers):
                return True

    return False


def _valeurs_conceptuelles_groupe(groupe):
    """AJOUT (correction bug As-de-carreau) : reconstruit la valeur
    conceptuelle de CHAQUE position du groupe, joker/2 compris — pas
    seulement celle des cartes réelles comme le faisait l'ancienne
    _valeurs_effectives. C'est indispensable dès qu'un joker se trouve plus
    à l'extérieur que la carte réelle la plus extrême : ignorer sa position
    faisait croire que le "bord" du groupe était la carte réelle, alors que
    c'est le joker qui occupe réellement cette extrémité.

    Principe : dans une suite valide, la carte à l'index i a toujours la
    valeur (v_min + i) où v_min est la valeur conceptuelle de la toute
    première position. On calcule v_min à partir de n'importe quelle carte
    réelle (valeur_reelle - son_index), en essayant l'As bas (1) puis l'As
    haut (14) — l'interprétation qui donne le MÊME v_min pour toutes les
    cartes réelles du groupe est la bonne. Renvoie la liste des valeurs
    conceptuelles (une par position, longueur = len(groupe)), ou None si
    le groupe ne contient aucune carte réelle exploitable."""
    reels = [(i, c.valeur) for i, c in enumerate(groupe) if c.valeur not in (0, 2)]

    if not reels:
        # Cas rare : le groupe ne contient que des Jokers et des "2" (ex :
        # Joker, 2 de Carreau, Joker = 1-2-3 avec le 2 à sa vraie place). Le
        # seul point d'ancrage possible est alors un "2" utilisé comme vraie
        # carte de valeur 2 : on prend le premier qui laisse la suite
        # commencer à 1 ou plus.
        for i, c in enumerate(groupe):
            if c.valeur == 2 and 2 - i >= 1:
                return [(2 - i) + k for k in range(len(groupe))]
        return None

    for as_haut in (False, True):
        candidats = {(14 if (as_haut and v == 1) else v) - i for i, v in reels}
        if len(candidats) == 1:
            v_min = candidats.pop()
            return [v_min + i for i in range(len(groupe))]

    return None


def _analyser_groupe_suite(groupe):
    """AJOUT : pour un groupe de suite déjà posé (cartes DANS L'ORDRE de la
    suite), dit pour CHAQUE position quelle valeur elle représente et si la
    carte qui s'y trouve joue le rôle d'un JOKER ou d'une VRAIE carte.

    C'est ce qui permet de distinguer un "2 de Carreau" posé comme vraie carte
    à sa place naturelle (2-3-4-5 de Carreau) d'un "2" qui sert de joker : un
    2 est une vraie carte quand (a) la valeur de sa position est 2 et (b) il
    est de la couleur de la suite. Un Joker, lui, est toujours un joker.
    (Demande : "si c'est un 3 de la même couleur à côté du 2, alors ce 2 est
    à sa place normale, il n'est pas un joker".)

    Renvoie {"valeurs": [...], "joker": [bool, ...], "couleur": str} ou None
    si le groupe n'est pas analysable."""

    def construire(valeurs, couleur):
        jokers = []
        for carte, v in zip(groupe, valeurs):
            if carte.valeur == 0:
                jokers.append(True)
            elif carte.valeur == 2:
                jokers.append(not (v == 2 and carte.couleur == couleur))
            else:
                jokers.append(False)
        return {"valeurs": valeurs, "joker": jokers, "couleur": couleur}

    couleur_sure = next((c.couleur for c in groupe if c.valeur not in (0, 2)), None)
    if couleur_sure is not None:
        valeurs = _valeurs_conceptuelles_groupe(groupe)
        return construire(valeurs, couleur_sure) if valeurs else None

    # Cas rare : le groupe ne contient que des Jokers et des "2" (ex : Joker,
    # 2 de Carreau, Joker = 1-2-3 avec le 2 à sa vraie place). Il n'y a alors
    # aucune carte "sans ambiguïté" pour s'ancrer : l'ancre est forcément un
    # "2" utilisé comme vraie carte (valeur 2). On essaie chaque "2" et on garde
    # la lecture où aucun joker n'en touche un autre (c'est la seule
    # lecture que le moteur ait pu produire).
    for i, carte in enumerate(groupe):
        if carte.valeur != 2 or 2 - i < 1:
            continue
        valeurs = [(2 - i) + k for k in range(len(groupe))]
        analyse = construire(valeurs, carte.couleur)
        if not any(a and b for a, b in zip(analyse["joker"], analyse["joker"][1:])):
            return analyse
    return None


def _extension_suite_ok(groupe_existant, nouvelle_carte, position):
    """AJOUT : un groupe déjà posé sur la table est, par construction, déjà
    une suite valide SANS trou interne ouvert (sinon il n'aurait pas été
    valide). La SEULE façon d'y ajouter une carte est donc de prolonger une
    extrémité — jamais de "glisser" une carte au milieu. Cette fonction dit
    si nouvelle_carte peut prolonger le côté demandé ('debut' ou 'fin').

    Règles respectées :
    - une carte RÉELLE (à la bonne valeur et de la bonne couleur) peut
      toujours prolonger un bord, même si ce bord est occupé par un joker ;
    - un JOKER ne doit jamais se retrouver à côté d'un autre joker. Mais ce
      qui compte est le RÔLE de la carte du bord, pas son apparence : un "2 de
      Carreau" posé à sa place naturelle dans 2-3-4-5 de Carreau est une vraie
      carte, pas un joker — on peut donc mettre un joker juste avant lui
      (correction : l'ancienne version le prenait pour un joker et refusait) ;
    - un "2" qui arrive à la place de la valeur 2, dans la couleur de la
      suite, est lui-même une vraie carte (donc pas concerné par la règle
      "pas à côté d'un joker")."""
    if not groupe_existant:
        return False

    analyse = _analyser_groupe_suite(groupe_existant)
    if not analyse:
        return False

    index_bord = 0 if position == "debut" else -1
    v_bord = analyse["valeurs"][index_bord]
    bord_est_joker = analyse["joker"][index_bord]
    v_attendue = v_bord - 1 if position == "debut" else v_bord + 1

    if not (1 <= v_attendue <= 14):
        return False

    couleur_ref = analyse["couleur"]
    bonne_couleur = couleur_ref is None or nouvelle_carte.couleur == couleur_ref

    if nouvelle_carte.valeur == 0:
        carte_reelle_possible = False
        joker_possible = True
    elif nouvelle_carte.valeur == 2:
        carte_reelle_possible = bonne_couleur and v_attendue == 2
        joker_possible = True
    else:
        carte_reelle_possible = bonne_couleur and (
            nouvelle_carte.valeur == v_attendue
            or (v_attendue == 14 and nouvelle_carte.valeur == 1)
        )
        joker_possible = False

    if carte_reelle_possible:
        return True
    if joker_possible:
        # Un joker/2 peut représenter n'importe quelle valeur manquante, tant
        # qu'il ne touche pas un autre joker.
        return not bord_est_joker
    return False


def normaliser_suite(cartes):
    """AJOUT : renvoie les cartes d'une suite VALIDE rangées dans l'ordre réel
    de la suite (jokers/2 aux bonnes places : dans les trous, puis un par bout
    au plus), ou None si ce n'est pas une suite valide.

    Pourquoi : tout le reste du moteur (rajouts, distinction vrai 2 / joker)
    suppose que les cartes d'une suite posée sur la table sont DANS L'ORDRE.
    Or le joueur les dépose dans la fenêtre d'étalement dans l'ordre qu'il
    veut. On remet donc de l'ordre à l'étalement. Quand plusieurs rangements
    valides existent, on garde celui qui ressemble le plus à l'ordre choisi
    par le joueur (s'il avait déjà rangé sa suite correctement, rien ne
    bouge)."""
    cartes = list(cartes)
    jokers_purs = [c for c in cartes if c.valeur == 0]
    deux = [c for c in cartes if c.valeur == 2]
    autres = [c for c in cartes if c.valeur not in (0, 2)]
    position_voulue = {c.id: i for i, c in enumerate(cartes)}

    meilleur = None
    meilleur_score = -1

    for choix in itertools.product([False, True], repeat=len(deux)):
        reelles = list(autres)
        jokers = list(jokers_purs)
        for comme_vraie_carte, carte in zip(choix, deux):
            (reelles if comme_vraie_carte else jokers).append(carte)

        if not reelles:
            continue
        couleur = reelles[0].couleur
        if any(c.couleur != couleur for c in reelles):
            continue

        for as_haut in (False, True):
            if as_haut and not any(c.valeur == 1 for c in reelles):
                continue
            avec_valeur = sorted(
                ((14 if (as_haut and c.valeur == 1) else c.valeur, c) for c in reelles),
                key=lambda t: t[0],
            )
            valeurs = [v for v, _ in avec_valeur]
            for a_gauche, a_droite in _placements_sequence(valeurs, len(jokers)):
                # On range les jokers dans l'ordre où le joueur les avait mis.
                jokers_dispo = sorted(jokers, key=lambda c: position_voulue[c.id])
                sequence = []
                if a_gauche:
                    sequence.append(jokers_dispo.pop(0))
                for i, (v, carte) in enumerate(avec_valeur):
                    sequence.append(carte)
                    if i + 1 < len(avec_valeur) and avec_valeur[i + 1][0] - v == 2:
                        sequence.append(jokers_dispo.pop(0))
                if a_droite:
                    sequence.append(jokers_dispo.pop(0))

                score = sum(1 for i, c in enumerate(sequence) if position_voulue[c.id] == i)
                if score > meilleur_score:
                    meilleur, meilleur_score = sequence, score

    return meilleur


# =========================================================================
# AJOUT : diagnostics détaillés — ces fonctions ne CHANGENT aucune règle
# existante, elles expliquent juste en français pourquoi une tentative déjà
# jugée invalide par les fonctions ci-dessus échoue précisément (demande
# explicite : "pour chaque erreur possible, un message qui explique pourquoi
# je refuse"). Elles ne sont appelées qu'APRÈS un échec, jamais pour décider
# si c'est valide ou non — donc aucun risque de divergence avec les vraies
# règles.
# =========================================================================

def normaliser_brelan(cartes):
    """AJOUT : range un brelan valide pour qu'aucun joker (Joker ou "2" qui en
    joue le rôle) ne soit à côté d'un autre joker : les jokers sont intercalés
    autour des cartes réelles (ex. 9♣ + 2 jokers -> Joker 9♣ Joker). Si l'ordre
    donné par le joueur convient déjà, on le garde tel quel. Les cartes réelles
    (y compris les "2" d'un brelan de 2) peuvent, elles, se toucher."""
    lecture = _analyser_brelan(cartes)
    if lecture is None:
        return list(cartes)
    _, reelles, jokers = lecture
    ids_jokers = {id(c) for c in jokers}

    def sans_jokers_voisins(sequence):
        return not any(
            id(a) in ids_jokers and id(b) in ids_jokers
            for a, b in zip(sequence, sequence[1:])
        )

    if sans_jokers_voisins(cartes):
        return list(cartes)

    # R cartes réelles -> R+1 emplacements pour un joker : d'abord les deux
    # bouts (avant la 1ère, après la dernière), puis l'intérieur.
    nb = len(reelles)
    ordre_emplacements = [0, nb] + list(range(1, nb))
    par_emplacement = {}
    for joker, emplacement in zip(jokers, ordre_emplacements):
        par_emplacement[emplacement] = joker

    resultat = []
    for i in range(nb + 1):
        if i in par_emplacement:
            resultat.append(par_emplacement[i])
        if i < nb:
            resultat.append(reelles[i])
    return resultat


def _nom_valeur_conceptuelle(v):
    # La valeur 14 n'existe pour aucune carte réelle : c'est la façon interne
    # de représenter "l'As utilisé en carte haute, après le Roi".
    if v == 14:
        return "As (en carte haute, après le Roi)"
    return nom_valeur(v)


def _diagnostiquer_sequence(valeurs_triees, nb_jokers):
    """Même calcul que _sequence_valide_depuis_valeurs, mais explique le
    souci au lieu de renvoyer juste False. Renvoie None si en fait valide
    (ne devrait pas arriver si on l'appelle après un échec confirmé)."""
    jokers_restants = nb_jokers
    for i in range(len(valeurs_triees) - 1):
        ecart = valeurs_triees[i + 1] - valeurs_triees[i]
        if ecart == 0:
            return f"Deux de tes cartes réelles ont la même valeur ({_nom_valeur_conceptuelle(valeurs_triees[i])}) : une suite ne peut pas avoir de doublon."
        elif ecart == 2:
            if jokers_restants > 0:
                jokers_restants -= 1
            else:
                return (
                    f"Il manque une carte entre {_nom_valeur_conceptuelle(valeurs_triees[i])} et "
                    f"{_nom_valeur_conceptuelle(valeurs_triees[i + 1])}, et tu n'as plus de joker "
                    f"disponible pour la remplacer."
                )
        elif ecart >= 3:
            return (
                f"Il manque plus d'une carte entre {_nom_valeur_conceptuelle(valeurs_triees[i])} et "
                f"{_nom_valeur_conceptuelle(valeurs_triees[i + 1])} : un seul joker ne peut combler "
                f"qu'un trou d'une seule carte à la fois."
            )

    if jokers_restants > 0:
        place_gauche = valeurs_triees[0] > 1
        place_droite = valeurs_triees[-1] < 14
        places = int(place_gauche) + int(place_droite)
        if jokers_restants > places:
            if places == 2:
                return (
                    f"Tu as {jokers_restants} joker(s) en plus de ceux qui comblent les trous : on ne peut en "
                    f"placer qu'un seul avant la première carte et un seul après la dernière (sinon deux "
                    f"jokers se toucheraient), donc {jokers_restants - places} de trop."
                )
            if places == 1:
                cote = "avant la première carte" if place_gauche else "après la dernière carte"
                return (
                    f"Tu as {jokers_restants} joker(s) en plus de ceux qui comblent les trous, mais il n'y a "
                    f"de place que pour un seul, {cote} (l'autre bout de la suite est déjà l'As) : "
                    f"{jokers_restants - places} de trop."
                )
            return (
                "Cette suite va déjà de l'As à l'As : il n'y a plus aucune place pour un joker "
                "supplémentaire au bout."
            )
    return None


def diagnostiquer_brelan(cartes, taille_voulue):
    """Explique pourquoi `cartes` ne forme pas un brelan valide de
    `taille_voulue` cartes. À n'appeler qu'après un échec de brelan_valide."""
    if len(cartes) < taille_voulue:
        return f"il faut au moins {taille_voulue} cartes pour ce brelan (tu en as {len(cartes)}) — tu peux en mettre plus, mais pas moins."

    jokers_purs = [c for c in cartes if c.valeur == 0]
    deux = [c for c in cartes if c.valeur == 2]
    normales = [c for c in cartes if c.valeur not in (0, 2)]

    if normales:
        valeurs_distinctes = sorted(set(c.valeur for c in normales))
        if len(valeurs_distinctes) > 1:
            exemples = " et ".join(_nom_valeur_conceptuelle(v) for v in valeurs_distinctes)
            return f"un brelan doit être composé de cartes de même valeur (hors jokers) : tu mélanges {exemples}."
        nb_reelles = len(normales)
        nb_jokers = len(jokers_purs) + len(deux)
        precision = ""
    elif deux:
        # Brelan de 2 : les "2" sont de vraies cartes, seuls les Jokers jouent le rôle de jokers.
        nb_reelles = len(deux)
        nb_jokers = len(jokers_purs)
        precision = " (ici ce sont les 2 qui sont les vraies cartes)"
    else:
        return "un brelan ne peut pas être fait uniquement de jokers : il faut au moins une carte réelle (ou des 2)."

    if nb_jokers > nb_reelles + 1:
        return (
            f"trop de jokers pour ce brelan : avec {nb_reelles} carte{'s' if nb_reelles != 1 else ''} "
            f"réelle{'s' if nb_reelles != 1 else ''}{precision}, impossible de placer {nb_jokers} joker(s) sans "
            f"que deux d'entre eux ne se touchent (les 2 comptent comme des jokers dans un brelan d'une autre valeur)."
        )

    return None  # ne devrait pas arriver si on appelle ça après un échec confirmé


def diagnostiquer_suite(cartes, taille_voulue):
    """Explique pourquoi `cartes` ne forme pas une suite valide de
    `taille_voulue` cartes. À n'appeler qu'après un échec de suite_valide."""
    if len(cartes) < taille_voulue:
        return f"il faut au moins {taille_voulue} cartes pour cette suite (tu en as {len(cartes)}) — tu peux en mettre plus, mais pas moins."

    jokers_purs = [c for c in cartes if c.valeur == 0]
    deux = [c for c in cartes if c.valeur == 2]
    autres = [c for c in cartes if c.valeur not in (0, 2)]

    if not autres and not deux:
        return "une suite a besoin d'au moins une carte réelle pour savoir dans quelle couleur et à quelles valeurs elle se joue."

    meilleure_raison = None
    couleurs_vues = set()
    for choix in itertools.product([False, True], repeat=len(deux)):
        cartes_normales = list(autres)
        nb_jokers = len(jokers_purs)
        for utilise_comme_carte_normale, carte in zip(choix, deux):
            if utilise_comme_carte_normale:
                cartes_normales.append(carte)
            else:
                nb_jokers += 1

        if not cartes_normales:
            continue

        couleurs = set(c.couleur for c in cartes_normales)
        if len(couleurs) > 1:
            couleurs_vues |= couleurs
            continue

        valeurs = sorted(c.valeur for c in cartes_normales)
        raison = _diagnostiquer_sequence(valeurs, nb_jokers)
        if raison is None:
            return None  # en fait valide (ne devrait pas arriver)
        if 1 in valeurs:
            valeurs_haut = sorted(14 if v == 1 else v for v in valeurs)
            if _diagnostiquer_sequence(valeurs_haut, nb_jokers) is None:
                return None  # en fait valide avec l'As en carte haute

        if meilleure_raison is None:
            meilleure_raison = raison

    if meilleure_raison is None and len(couleurs_vues) > 1:
        exemples = " et ".join(sorted(couleurs_vues))
        return f"toutes les cartes réelles d'une suite doivent être de la même couleur (tu mélanges {exemples})."

    return meilleure_raison or "cette suite ne respecte pas les règles (couleur, ordre des valeurs, ou trop de jokers)."


def diagnostiquer_groupe(cartes, type_voulu, taille_voulue):
    if type_voulu == "brelan":
        return diagnostiquer_brelan(cartes, taille_voulue)
    return diagnostiquer_suite(cartes, taille_voulue)


def diagnostiquer_etalement(niveau_actuel, groupes_proposes):
    """AJOUT : explique pourquoi un étalement proposé ne correspond pas au
    contrat demandé. Diagnostique chaque groupe À SA POSITION EXACTE (le
    "Groupe 1" affiché à l'écran correspond toujours au 1er composant du
    contrat, etc. — l'interface étiquette déjà chaque zone en conséquence),
    donc le message pointe directement vers ce que le joueur voit."""
    contrat = CONTRATS.get(niveau_actuel)
    if not contrat:
        return "Contrat inconnu."

    if len(groupes_proposes) != len(contrat):
        return (
            f"Ce contrat demande {len(contrat)} groupe(s) ({DESCRIPTIONS_CONTRATS.get(niveau_actuel, '')}), "
            f"tu en as proposé {len(groupes_proposes)}."
        )

    messages = []
    for i in range(len(contrat)):
        type_voulu, taille_voulue = contrat[i]
        raison = diagnostiquer_groupe(groupes_proposes[i], type_voulu, taille_voulue)
        if raison:
            nom_type = "suite" if type_voulu == "suite" else "brelan"
            messages.append(f"Groupe {i + 1} ({nom_type} attendu) : {raison}")

    return " ".join(messages) if messages else None


def type_groupe_tapis(entree):
    """AJOUT : "brelan" ou "suite" pour un groupe posé sur la table. Le type est
    mémorisé à l'étalement (on sait toujours ce que le contrat demandait) ;
    l'ancienne devinette à partir des cartes ne sert qu'en secours."""
    if entree.get("type") in ("brelan", "suite"):
        return entree["type"]
    return "brelan" if _groupe_est_brelan(entree["cartes"]) else "suite"


def _groupe_est_brelan(groupe):
    # AJOUT : même définition que estGroupeBrelan() côté app.js — basée sur
    # les cartes SANS AMBIGUÏTÉ (ni Joker, ni "2"), pour rester cohérent avec
    # l'affichage.
    sans_ambiguite = [c for c in groupe if c.valeur not in (0, 2)]
    return len(sans_ambiguite) >= 2 and all(c.valeur == sans_ambiguite[0].valeur for c in sans_ambiguite)


def diagnostiquer_rajout_carte_reelle(groupe_cible, carte, type_groupe=None):
    """Explique pourquoi `carte` ne peut pas rejoindre `groupe_cible` déjà posé
    sur la table (pour une suite : qu'elle ait été essayée en 'debut' ou en
    'fin', les deux ont déjà échoué à ce stade). `type_groupe` ("brelan" ou
    "suite") est celui mémorisé à l'étalement."""
    if type_groupe is None:
        type_groupe = type_groupe_tapis({"cartes": groupe_cible})
    if type_groupe == "brelan":
        lecture = _analyser_brelan(groupe_cible)
        if lecture is None:
            return "Ce brelan n'est pas valide : impossible d'y ajouter une carte."
        valeur, reelles, jokers = lecture
        nom_brelan = _nom_valeur_conceptuelle(valeur)
        if carte.valeur in (0, 2):
            # Un Joker ou un "2" ajouté à un brelan sert de joker (sauf un "2"
            # dans un brelan de 2, qui est une vraie carte et passe toujours).
            return (
                f"Ce brelan de {nom_brelan} contient déjà {len(jokers)} joker(s) (jokers et 2 compris, sauf dans un "
                f"brelan de 2) pour {len(reelles)} carte(s) réelle(s) : c'est le maximum (un joker de plus que de cartes "
                f"réelles). Un joker de plus se retrouverait à côté d'un autre joker, ce qui est interdit."
            )
        if carte.valeur != valeur:
            return f"Ce groupe est un brelan de {nom_brelan} : {carte} ne peut pas s'y ajouter (il faut un {nom_brelan}, ou un joker)."
        return "Il y a déjà trop de jokers dans ce brelan pour en ajouter un de plus sans qu'ils ne se touchent."

    couleur_ref = next((c.couleur for c in groupe_cible if c.valeur not in (0, 2)), None)
    if couleur_ref is not None and carte.couleur != couleur_ref:
        return f"Cette suite est en {couleur_ref} : {carte} n'est pas de cette couleur."

    valeurs = _valeurs_conceptuelles_groupe(groupe_cible)
    if not valeurs:
        return "Ce groupe ne contient pas assez de cartes réelles pour savoir où le prolonger."

    attendu_debut = valeurs[0] - 1
    attendu_fin = valeurs[-1] + 1
    noms_attendus = []
    if 1 <= attendu_debut:
        noms_attendus.append(f"{_nom_valeur_conceptuelle(attendu_debut)} (avant la première carte)")
    if attendu_fin <= 14:
        noms_attendus.append(f"{_nom_valeur_conceptuelle(attendu_fin)} (après la dernière)")

    if not noms_attendus:
        return "Cette suite est déjà complète des deux côtés (rien avant l'As, rien après l'As en carte haute)."

    return f"Pour prolonger cette suite, il faudrait une carte de valeur {' ou '.join(noms_attendus)} — {carte} ne convient pas."


def diagnostiquer_rajout_joker(groupe_cible, carte, position):
    """Explique pourquoi un Joker/"2" ne peut pas prolonger `groupe_cible` du
    côté demandé ('debut' ou 'fin') — pour un groupe qui n'est pas un
    brelan (un brelan ne demande pas de position, voir
    diagnostiquer_rajout_carte_reelle pour ce cas)."""
    analyse = _analyser_groupe_suite(groupe_cible)
    if not analyse:
        return "Ce groupe ne contient pas assez de cartes réelles pour savoir où le prolonger."

    index_bord = 0 if position == "debut" else -1
    v_bord = analyse["valeurs"][index_bord]
    v_attendue = v_bord - 1 if position == "debut" else v_bord + 1
    if not (1 <= v_attendue <= 14):
        cote = "avant l'As" if v_attendue < 1 else "après l'As en carte haute"
        return f"Cette suite est déjà complète de ce côté : il n'y a rien {cote}."

    # CORRECTION : on regarde le RÔLE de la carte du bord (vraie carte ou
    # joker), pas son apparence — un "2" à sa place naturelle est une vraie
    # carte et n'empêche pas d'ajouter un joker juste à côté.
    if analyse["joker"][index_bord]:
        carte_bord = groupe_cible[index_bord]
        endroit = "au début" if position == "debut" else "à la fin"
        return (
            f"Un joker ne peut jamais se retrouver juste à côté d'un autre joker : "
            f"« {carte_bord} » joue déjà le rôle d'un joker {endroit} de cette suite "
            f"(il représente le {_nom_valeur_conceptuelle(v_bord)})."
        )

    return None  # ne devrait pas arriver si on appelle ça après un échec confirmé


def diagnostiquer_rajout_joker_deux_cotes(groupe_cible, carte):
    """AJOUT : message UNIQUE quand un joker ne peut aller ni au début ni à la
    fin d'une suite (au lieu d'accoler deux phrases presque identiques)."""
    analyse = _analyser_groupe_suite(groupe_cible)
    if not analyse:
        return "Ce groupe ne contient pas assez de cartes réelles pour savoir où le prolonger."

    motifs = {}
    for position, index_bord in (("debut", 0), ("fin", -1)):
        v_bord = analyse["valeurs"][index_bord]
        v_attendue = v_bord - 1 if position == "debut" else v_bord + 1
        if not (1 <= v_attendue <= 14):
            motifs[position] = ("complet", None)
        elif analyse["joker"][index_bord]:
            motifs[position] = ("joker", groupe_cible[index_bord])
        else:
            motifs[position] = ("ok", None)

    debut, fin = motifs["debut"], motifs["fin"]
    if debut[0] == "joker" and fin[0] == "joker":
        return (
            f"Un joker ne peut jamais se retrouver juste à côté d'un autre joker : cette suite a déjà "
            f"un joker à chaque bout (« {debut[1]} » au début, « {fin[1]} » à la fin), il n'y a plus de place pour en ajouter un."
        )
    if debut[0] == "complet" and fin[0] == "complet":
        return "Cette suite est déjà complète des deux côtés : rien avant l'As, rien après l'As en carte haute."

    morceaux = []
    for nom_cote, (motif, carte_bord) in (("au début", debut), ("à la fin", fin)):
        if motif == "joker":
            morceaux.append(f"« {carte_bord} » joue déjà le rôle d'un joker {nom_cote} (et deux jokers ne peuvent pas se toucher)")
        elif motif == "complet":
            morceaux.append(f"la suite est déjà complète {nom_cote}" + (" (rien avant l'As)" if nom_cote == "au début" else " (rien après l'As en carte haute)"))
    return "Impossible d'ajouter ce joker : " + ", et ".join(morceaux) + "."


def verifier_contrat(niveau_actuel, groupes_proposes):
    contrat = CONTRATS.get(niveau_actuel)
    if not contrat:
        return False

    if len(groupes_proposes) != len(contrat):
        return False

    for i in range(len(contrat)):
        type_voulu = contrat[i][0]
        taille_voulue = contrat[i][1]
        cartes = groupes_proposes[i]

        if type_voulu == "brelan":
            if not brelan_valide(cartes, taille_voulue):
                return False

        elif type_voulu == "suite":
            if not suite_valide(cartes, taille_voulue):
                return False

    return True


def verifier_contrat_toute_permutation(niveau_actuel, groupes_proposes):
    # AJOUT : ta fonction verifier_contrat attend les groupes DANS L'ORDRE du
    # dictionnaire CONTRATS (ex: contrat 3 = d'abord la suite, puis le brelan).
    # Demander ça au joueur dans l'interface serait pénible ("range bien tes
    # groupes dans le bon ordre !"), donc côté serveur on essaie tous les
    # arrangements possibles des groupes proposés et on accepte si l'un d'eux
    # correspond. Le nombre de groupes est petit (2 ou 3 max), donc c'est
    # négligeable en performance.
    from itertools import permutations
    for arrangement in permutations(groupes_proposes):
        if verifier_contrat(niveau_actuel, list(arrangement)):
            return list(arrangement)
    return None
