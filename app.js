/* =====================================================================
   RAMI DE FAMILLE — logique côté navigateur
   ===================================================================== */

const socket = io();

// --- État local -------------------------------------------------------
let monPseudo = null;
let monCode = null;
let dernierEtat = null;

// Étalement en cours de préparation (uniquement côté client, tant que
// "Valider" n'a pas été cliqué) : tableau de groupes, chaque groupe étant
// un tableau d'ids de cartes.
let groupesEtalement = [];
let carteEnAttenteEtaler = null;
let modaleEtalerOuverte = false;

// Rajout : carte en attente de destination
let carteEnAttenteRajouter = null;
let modaleRajouterOuverte = false;
// AJOUT : quand on rajoute un joker/2 sur une suite, la position (avant la
// première carte, ou après la dernière) est ambiguë -> on demande au joueur.
// null quand aucun choix n'est en attente, sinon { carteId, indexGroupe }.
let choixPositionRajout = null;

// Main : carte actuellement "levée" (sélectionnée). Sert à la fois pour la
// défausse (Défausser agit sur cette carte) et pour la réordonner (flèches).
// Utilisable à tout moment, même hors de ton tour, pour organiser sa main.
let carteSelectionneeMain = null;

// Ordre d'affichage de la main, choisi par le joueur (persiste tant que les
// cartes sont les mêmes ; les nouvelles cartes piochées s'ajoutent à la fin).
let ordreMainIds = [];

// Minuteur de l'overlay de fin de mène (pour pouvoir l'annuler si la partie
// se termine juste après, ou si le joueur touche l'écran pour continuer).
let minuteurResultatMene = null;

// -----------------------------------------------------------------------
// Utilitaires généraux
// -----------------------------------------------------------------------

function el(id) { return document.getElementById(id); }

function afficherEcran(id) {
  document.querySelectorAll(".ecran").forEach((e) => e.classList.remove("actif"));
  el(id).classList.add("actif");
}

function toast(message) {
  const conteneur = el("toasts");
  const div = document.createElement("div");
  div.className = "toast";
  div.textContent = message;
  conteneur.appendChild(div);
  setTimeout(() => div.remove(), 3800);
}

function libelleValeur(valeur) {
  if (valeur === 1) return "A";
  if (valeur === 11) return "V";
  if (valeur === 12) return "D";
  if (valeur === 13) return "R";
  return String(valeur);
}

function infosCouleur(couleur) {
  switch (couleur) {
    case "Coeur": return { symbole: "♥", classe: "rouge" };
    case "Carreau": return { symbole: "♦", classe: "rouge" };
    case "Pique": return { symbole: "♠", classe: "noir" };
    case "Trefle": return { symbole: "♣", classe: "noir" };
    default: return { symbole: "🃏", classe: "joker" };
  }
}

/**
 * Construit l'élément DOM d'une carte.
 * options: { selectionnable, selectionnee, miniature, onClick }
 */
function creerElementCarte(carte, options = {}) {
  const div = document.createElement("div");
  const estJoker = carte.valeur === 0;
  const { symbole, classe } = infosCouleur(carte.couleur);

  div.className = "carte " + (estJoker ? "joker" : classe);
  if (carte.joker) div.classList.add("wild");
  if (options.miniature) div.classList.add("carte--miniature");
  if (options.selectionnable) div.classList.add("carte--selectionnable");
  if (options.selectionnee) div.classList.add("carte--selectionnee");

  if (estJoker) {
    div.innerHTML = `<span class="carte__symbole">🃏</span><span>Joker</span>`;
  } else {
    div.innerHTML = `<span>${libelleValeur(carte.valeur)}</span><span class="carte__symbole">${symbole}</span>`;
  }

  div.title = carte.label;
  div.dataset.id = carte.id;

  if (options.onClick) {
    div.addEventListener("click", () => options.onClick(carte));
  }
  return div;
}

function afficherErreurCiblee(message) {
  if (!el("modale-etaler").hidden) {
    el("etaler-erreur").textContent = message;
  } else if (!el("modale-rajouter").hidden) {
    el("rajouter-erreur").textContent = message;
  } else if (el("ecran-accueil").classList.contains("actif")) {
    el("accueil-erreur").textContent = message;
  } else if (el("ecran-salon").classList.contains("actif")) {
    el("salon-erreur").textContent = message;
  } else {
    toast(message);
  }
}

// AJOUT : pour un BRELAN (cartes de même valeur), on entrelace visuellement
// les jokers/2 entre les cartes réelles (réelle, joker, réelle, joker...)
// pour que ce soit immédiatement visible qu'aucun joker n'en touche un
// autre — cohérent avec la règle qui l'interdit désormais. Une suite garde
// l'ordre tel quel (l'ordre y est déjà significatif).
//
// CORRECTION : détecter "brelan" via carte.joker (vrai pour TOUT "2", même
// utilisé comme vraie carte dans une suite) faisait croire à tort qu'une
// suite du style As-2(normal)-3 était un brelan (le 2 étant exclu comme
// "joker", il ne restait qu'une seule carte "réelle" apparente, donc
// "toutes les cartes réelles ont la même valeur" par défaut). On se base
// désormais sur les cartes SANS AMBIGUÏTÉ (ni Joker, ni "2") : si elles ont
// toutes la même valeur, c'est un brelan ; si elles ont des valeurs
// différentes, c'est forcément une suite (jamais l'inverse).
// Filet de sécurité d'affichage d'un brelan dont le serveur aurait laissé deux
// jokers côte à côte (ne devrait jamais arriver : le serveur range les brelans à
// l'étalement et à chaque rajout). Avec R cartes réelles il y a R+1 emplacements
// pour un joker : d'abord les deux bouts, puis l'intérieur.
function intercalerJokers(cartes) {
  const voisins = cartes.some((c, i) => i > 0 && c.joker && cartes[i - 1].joker);
  if (!voisins) return cartes;
  const reelles = cartes.filter((c) => !c.joker);
  const jokers = cartes.filter((c) => c.joker);
  const nb = reelles.length;
  if (nb === 0) return cartes;
  const ordre = [0, nb];
  for (let i = 1; i < nb; i++) ordre.push(i);
  const parEmplacement = {};
  const enTrop = [];
  jokers.forEach((j, k) => { if (k < ordre.length) parEmplacement[ordre[k]] = j; else enTrop.push(j); });
  const resultat = [];
  for (let i = 0; i <= nb; i++) {
    if (parEmplacement[i]) resultat.push(parEmplacement[i]);
    if (i < nb) resultat.push(reelles[i]);
  }
  return resultat.concat(enTrop);
}

function ordonnerPourAffichage(cartes, typeGroupe) {
  // Dès que le serveur donne le type du groupe (brelan / suite), l'ordre des
  // cartes est celui qu'il a rangé (jokers jamais côte à côte) : on l'affiche tel quel.
  if (typeGroupe === "suite") return cartes;
  if (typeGroupe === "brelan") return intercalerJokers(cartes);
  const sansAmbiguite = cartes.filter((c) => c.valeur !== 0 && c.valeur !== 2);
  const estBrelan = sansAmbiguite.length >= 2 && sansAmbiguite.every((c) => c.valeur === sansAmbiguite[0].valeur);
  if (!estBrelan) return cartes; // suite, ou cas trop ambigu (quasi jamais en pratique) : ordre inchangé

  const reelles = cartes.filter((c) => !c.joker);
  const wilds = cartes.filter((c) => c.joker);
  if (wilds.length === 0) return cartes;

  // CORRECTION : l'ancien algorithme alternait "une réelle, un joker" en
  // boucle puis, une fois les cartes réelles épuisées, empilait TOUS les
  // jokers restants d'un coup — dès qu'il y avait plus de jokers que de
  // cartes réelles (cas limite autorisé par les règles), les derniers se
  // retrouvaient côte à côte, ce que le jeu interdit justement. Avec R
  // cartes réelles il y a R+1 "emplacements" possibles pour un joker (avant
  // la 1ère, entre chaque paire, après la dernière) ; comme il ne peut
  // jamais y en avoir deux dans le même emplacement, on les distribue un par
  // un dans ces emplacements (en partant du premier) : deux jokers placés
  // ainsi sont toujours séparés par au moins une carte réelle.
  const resultat = [];
  let iW = 0;
  if (iW < wilds.length) resultat.push(wilds[iW++]); // emplacement "avant la 1ère"
  for (const reelle of reelles) {
    resultat.push(reelle);
    if (iW < wilds.length) resultat.push(wilds[iW++]); // emplacement "après cette carte"
  }
  return resultat;
}

// -----------------------------------------------------------------------
// Glisser-déposer (pointer events -> marche à la souris ET au tactile)
// -----------------------------------------------------------------------
// Utilisé uniquement là où il n'y a pas de défilement à l'endroit du geste
// (la modale "S'étaler" a des cartes qui passent à la ligne, pas de
// défilement horizontal), pour éviter tout conflit avec le geste de scroll
// sur mobile. Dans la main du bas (qui défile), on préfère les flèches.

let carteFantome = null;

function demarrerFantome(element, evt) {
  const rect = element.getBoundingClientRect();
  const fantome = element.cloneNode(true);
  fantome.classList.add("carte--fantome");
  fantome.classList.remove("carte--selectionnable", "carte--selectionnee");
  fantome.style.width = rect.width + "px";
  fantome.style.height = rect.height + "px";
  fantome.style.left = rect.left + "px";
  fantome.style.top = rect.top + "px";
  fantome.style.margin = "0";
  document.body.appendChild(fantome);
  fantome._offsetX = evt.clientX - rect.left;
  fantome._offsetY = evt.clientY - rect.top;
  carteFantome = fantome;
  element.classList.add("carte--en-glissement");
}

function deplacerFantome(evt) {
  if (!carteFantome) return;
  carteFantome.style.left = (evt.clientX - carteFantome._offsetX) + "px";
  carteFantome.style.top = (evt.clientY - carteFantome._offsetY) + "px";
}

function detruireFantome(elementOrigine) {
  if (carteFantome) { carteFantome.remove(); carteFantome = null; }
  if (elementOrigine) elementOrigine.classList.remove("carte--en-glissement");
}

/**
 * Rend un élément carte "glissable" : un simple tap déclenche onTap, un
 * mouvement suffisant déclenche onDragStart -> onDragMove(s) -> onDrop.
 */
function rendreGlissable(element, { onTap, onDragStart, onDragMove, onDrop }) {
  const SEUIL = 6;
  let origine = null;
  let enGlissement = false;
  let pointerId = null;

  element.addEventListener("pointerdown", (evt) => {
    if (evt.pointerType === "mouse" && evt.button !== 0) return;
    origine = { x: evt.clientX, y: evt.clientY };
    enGlissement = false;
    pointerId = evt.pointerId;
    try { element.setPointerCapture(pointerId); } catch (e) { /* ignore */ }
  });

  element.addEventListener("pointermove", (evt) => {
    if (!origine || evt.pointerId !== pointerId) return;
    const dx = evt.clientX - origine.x;
    const dy = evt.clientY - origine.y;
    if (!enGlissement && Math.hypot(dx, dy) > SEUIL) {
      enGlissement = true;
      if (onDragStart) onDragStart(evt);
    }
    if (enGlissement && onDragMove) onDragMove(evt);
  });

  function relacher(evt) {
    if (!origine) return;
    if (enGlissement) {
      if (onDrop) onDrop(evt);
    } else if (onTap) {
      onTap(evt);
    }
    origine = null;
    enGlissement = false;
  }

  element.addEventListener("pointerup", relacher);
  element.addEventListener("pointercancel", relacher);
}

function trouverCibleSous(evt, selecteur) {
  const elementSous = document.elementFromPoint(evt.clientX, evt.clientY);
  return elementSous ? elementSous.closest(selecteur) : null;
}

// -----------------------------------------------------------------------
// Écran d'accueil
// -----------------------------------------------------------------------

try {
  const session = JSON.parse(localStorage.getItem("ramiSession") || "null");
  if (session) {
    el("input-pseudo").value = session.pseudo || "";
    el("input-code").value = session.code || "";
  }
} catch (e) { /* localStorage indisponible, tant pis */ }

function sauvegarderSession(pseudo, code) {
  try {
    localStorage.setItem("ramiSession", JSON.stringify({ pseudo, code }));
  } catch (e) { /* ignore */ }
}

el("btn-creer").addEventListener("click", () => {
  const pseudo = el("input-pseudo").value.trim();
  el("accueil-erreur").textContent = "";
  if (!pseudo) { el("accueil-erreur").textContent = "Choisis un prénom."; return; }
  socket.emit("creer_salle", { pseudo });
});

el("btn-rejoindre").addEventListener("click", () => {
  const pseudo = el("input-pseudo").value.trim();
  const code = el("input-code").value.trim().toUpperCase();
  el("accueil-erreur").textContent = "";
  if (!pseudo) { el("accueil-erreur").textContent = "Choisis un prénom."; return; }
  if (!code) { el("accueil-erreur").textContent = "Entre le code de la partie."; return; }
  socket.emit("rejoindre_salle", { pseudo, code });
});

[el("input-pseudo"), el("input-code")].forEach((input) => {
  input.addEventListener("keydown", (evt) => {
    if (evt.key === "Enter") el("btn-rejoindre").click();
  });
});

// -----------------------------------------------------------------------
// Salon d'attente
// -----------------------------------------------------------------------

socket.on("salle_rejointe", (data) => {
  monPseudo = data.pseudo;
  monCode = data.code;
  sauvegarderSession(monPseudo, monCode);
});

socket.on("etat_lobby", (lobby) => {
  if (lobby.code !== monCode) return;
  afficherEcran("ecran-salon");
  el("salon-code").textContent = lobby.code;

  const liste = el("salon-liste-joueurs");
  liste.innerHTML = "";
  lobby.joueurs.forEach((nom) => {
    const li = document.createElement("li");
    const estHote = nom === lobby.hote;
    li.innerHTML = `<span>${nom}${nom === monPseudo ? " (toi)" : ""}</span>` +
      (estHote ? `<span class="badge-hote">Hôte</span>` : "");
    liste.appendChild(li);
  });

  const jeSuisHote = lobby.hote === monPseudo;
  const assezDeJoueurs = lobby.joueurs.length >= lobby.min_joueurs;
  el("btn-lancer").hidden = !jeSuisHote;
  el("btn-lancer").disabled = !assezDeJoueurs;
  el("btn-lancer").textContent = assezDeJoueurs
    ? "Lancer la partie"
    : `Lancer la partie (encore ${lobby.min_joueurs - lobby.joueurs.length} joueur(s) minimum)`;
  el("salon-attente-hote").hidden = jeSuisHote;
});

el("btn-lancer").addEventListener("click", () => {
  socket.emit("demarrer_partie", { code: monCode });
});

// -----------------------------------------------------------------------
// Table de jeu — rendu
// -----------------------------------------------------------------------

socket.on("etat_partie", (etat) => {
  dernierEtat = etat;
  afficherEcran("ecran-jeu");

  // Sécurité : si la carte qu'on avait sélectionnée n'existe plus dans la
  // main (jouée, défaussée...), on oublie la sélection.
  if (carteSelectionneeMain && !etat.ma_main.some((c) => c.id === carteSelectionneeMain)) {
    carteSelectionneeMain = null;
  }

  // CORRECTION : on n'efface "carteEnAttenteRajouter" qu'ici, une fois que
  // le serveur a confirmé le rajout (la carte a disparu de la main) — voir
  // tenterRajout() pour le détail du bug corrigé (il ne fallait plus la
  // vider dès l'envoi, sinon un essai refusé sur un groupe obligeait à
  // resélectionner la carte en main pour retenter sur un autre groupe).
  if (carteEnAttenteRajouter && !etat.ma_main.some((c) => c.id === carteEnAttenteRajouter)) {
    carteEnAttenteRajouter = null;
  }

  rendreTable(etat);

  if (modaleRajouterOuverte) rendreModaleRajouter();

  // La demande était explicite : une fois étalé, on referme automatiquement
  // la fenêtre d'étalement plutôt que de laisser un bouton "Annuler" trompeur
  // (le contrat est déjà validé côté serveur à ce stade).
  if (modaleEtalerOuverte && etat.je_suis_etale) {
    fermerModaleEtaler();
  }
});

function idsMainActuelle(etat) {
  return etat.ma_main.map((c) => c.id);
}

function reconcilierOrdreMain(etat) {
  const presentes = new Set(idsMainActuelle(etat));
  ordreMainIds = ordreMainIds.filter((id) => presentes.has(id));
  etat.ma_main.forEach((c) => {
    if (!ordreMainIds.includes(c.id)) ordreMainIds.push(c.id);
  });
}

function mainOrdonnee(etat) {
  reconcilierOrdreMain(etat);
  const parId = new Map(etat.ma_main.map((c) => [c.id, c]));
  return ordreMainIds.map((id) => parId.get(id)).filter(Boolean);
}

function rendreTable(etat) {
  const monTour = etat.joueur_actif === etat.mon_pseudo;

  el("jeu-niveau").textContent = etat.niveau;
  el("jeu-description-contrat").textContent = etat.contrat_description;
  el("jeu-distributeur").textContent = `Distribué par ${etat.distributeur}`;

  const indicateur = el("jeu-indicateur-tour");
  indicateur.textContent = monTour ? "C'est à toi de jouer !" : `Au tour de ${etat.joueur_actif}`;
  indicateur.classList.toggle("mon-tour", monTour);

  // Adversaires (tous les joueurs, "toi" inclus, avec repère visuel)
  const rangee = el("rangee-adversaires");
  rangee.innerHTML = "";
  etat.joueurs.forEach((j) => {
    const div = document.createElement("div");
    div.className = "siege-adversaire" + (j.nom === etat.joueur_actif ? " au-tour" : "");
    div.innerHTML = `
      <div class="siege-adversaire__nom">
        ${j.est_etale ? '<span class="puce-etale" title="Étalé"></span>' : ""}
        ${j.nom}${j.nom === etat.mon_pseudo ? " (toi)" : ""}
      </div>
      <div class="siege-adversaire__details">${j.nb_cartes} carte(s) · ${j.score} pts</div>
    `;
    rangee.appendChild(div);
  });

  // Pioche / défausse
  el("jeu-nb-pioche").textContent = etat.pioche_count;
  const piocheEpuisee = etat.pioche_count === 0;
  el("btn-piocher-pioche").title = !piocheEpuisee
    ? "Piocher une carte"
    : (etat.defausse_count > 0
      ? "Pioche épuisée : en piochant ici, la défausse est retournée (sans mélange) pour former une nouvelle pioche"
      : "Plus aucune carte");
  const nouvelleCarteDefausse = etat.defausse_top
    ? creerElementCarte(etat.defausse_top, { miniature: true })
    : Object.assign(document.createElement("span"), { className: "carte carte--vide", textContent: "—" });
  nouvelleCarteDefausse.id = "jeu-carte-defausse";
  el("jeu-carte-defausse").replaceWith(nouvelleCarteDefausse);

  const peutPiocher = monTour && !etat.a_pioche_ce_tour;
  el("btn-piocher-pioche").disabled = !peutPiocher || (piocheEpuisee && etat.defausse_count === 0);
  el("btn-piocher-defausse").disabled = !peutPiocher || !etat.defausse_top;

  // Tapis — AJOUT : regroupé par "zone" de joueur (demande explicite : on
  // ne voyait pas facilement qui avait étalé quoi, une simple rangée de
  // groupes sans distinction). On garde l'ordre des joueurs de la partie et
  // on n'affiche une zone que pour ceux qui ont au moins un groupe posé.
  const tapisDiv = el("jeu-tapis");
  tapisDiv.innerHTML = "";
  etat.joueurs.forEach((j) => {
    const groupesDuJoueur = etat.tapis.filter((g) => g.proprietaire === j.nom);
    if (groupesDuJoueur.length === 0) return;

    const zoneDiv = document.createElement("div");
    zoneDiv.className = "zone-etalement";

    const titre = document.createElement("div");
    titre.className = "zone-etalement__titre";
    titre.textContent = j.nom === etat.mon_pseudo ? "Ton étalage" : `Étalage de ${j.nom}`;
    zoneDiv.appendChild(titre);

    const groupesDiv = document.createElement("div");
    groupesDiv.className = "zone-etalement__groupes";
    groupesDuJoueur.forEach((groupe) => {
      const groupeDiv = document.createElement("div");
      groupeDiv.className = "groupe-tapis";
      ordonnerPourAffichage(groupe.cartes, groupe.type).forEach((carte) => groupeDiv.appendChild(creerElementCarte(carte, { miniature: true })));
      groupesDiv.appendChild(groupeDiv);
    });
    zoneDiv.appendChild(groupesDiv);
    tapisDiv.appendChild(zoneDiv);
  });

  // Journal
  const journalDiv = el("jeu-journal");
  journalDiv.innerHTML = "";
  etat.journal.forEach((ligne) => {
    const p = document.createElement("p");
    p.textContent = ligne;
    journalDiv.appendChild(p);
  });
  journalDiv.scrollTop = journalDiv.scrollHeight;

  // Boutons d'action
  const peutAgir = monTour && etat.a_pioche_ce_tour;
  // AJOUT : il faut toujours garder une carte "morte" à défausser pour
  // terminer — impossible de s'étaler/rajouter avec sa toute dernière carte
  // (le serveur le refuserait de toute façon, mais autant le rendre clair
  // tout de suite plutôt que de laisser cliquer dans le vide).
  const carteMorteObligatoire = peutAgir && etat.ma_main.length === 1;

  el("btn-action-etaler").disabled = !peutAgir || etat.je_suis_etale || carteMorteObligatoire;
  el("btn-action-rajouter").disabled = !peutAgir || !etat.je_suis_etale || carteMorteObligatoire;
  el("btn-action-defausser").disabled = !peutAgir || !carteSelectionneeMain;

  if (carteSelectionneeMain) {
    el("jeu-aide-action").textContent = peutAgir
      ? "Carte sélectionnée — touche \"Défausser\" pour confirmer, ou déplace-la avec les flèches / en la faisant glisser."
      : "Carte sélectionnée — déplace-la avec les flèches, ou en la faisant glisser dans ta main.";
  } else if (carteMorteObligatoire) {
    el("jeu-aide-action").textContent = "Il ne te reste qu'une carte : sélectionne-la puis défausse-la pour terminer la manche.";
  } else {
    if (!monTour) {
      el("jeu-aide-action").textContent = "";
    } else if (!etat.a_pioche_ce_tour) {
      el("jeu-aide-action").textContent = piocheEpuisee && etat.defausse_count > 0
        ? "La pioche est épuisée : si tu pioches dedans, la défausse est retournée (sans mélange) pour former une nouvelle pioche."
        : "Pioche une carte pour commencer ton tour.";
    } else {
      el("jeu-aide-action").textContent = "";
    }
  }

  // Barre de réordonnancement (flèches)
  el("barre-reordonner").hidden = !carteSelectionneeMain;

  // Main (dans l'ordre choisi par le joueur)
  // Si un glissé-déposé est en cours pendant qu'un nouvel état arrive (ex :
  // l'adversaire joue), on l'abandonne proprement : les cartes vont être
  // redessinées.
  annulerDragMain();
  const mainDiv = el("jeu-main");
  mainDiv.innerHTML = "";
  mainOrdonnee(etat).forEach((carte) => {
    const carteEl = creerElementCarte(carte, {
      selectionnable: true,
      selectionnee: carteSelectionneeMain === carte.id,
    });
    carteEl.addEventListener("click", () => {
      // Un glissé-déposé vient de se terminer sur cette carte : ce n'est pas
      // un "clic" pour la sélectionner.
      if (Date.now() < ignorerClicMainJusqua) return;
      carteSelectionneeMain = (carteSelectionneeMain === carte.id) ? null : carte.id;
      rendreTable(dernierEtat);
    });
    brancherGlisserDeposerMain(carteEl, carte.id);
    mainDiv.appendChild(carteEl);
  });
}

el("btn-piocher-pioche").addEventListener("click", () => {
  socket.emit("piocher", { code: monCode, source: "pioche" });
});
el("btn-piocher-defausse").addEventListener("click", () => {
  socket.emit("piocher", { code: monCode, source: "defausse" });
});

// AJOUT : flux de défausse inversé, comme demandé — on choisit d'abord la
// carte (elle se lève), puis on confirme avec le bouton.
el("btn-action-defausser").addEventListener("click", () => {
  if (!carteSelectionneeMain) return;
  socket.emit("defausser", { code: monCode, carte_id: carteSelectionneeMain });
  carteSelectionneeMain = null;
});

// AJOUT : flèches pour réordonner sa main (échange avec la carte voisine,
// en bouclant d'un bout à l'autre : depuis la dernière carte, "droite"
// ramène à la première position, et inversement pour "gauche" depuis la
// première). Ça marche à tout moment, même hors de ton tour.
function deplacerCarteSelectionnee(direction) {
  if (!carteSelectionneeMain) return;
  const index = ordreMainIds.indexOf(carteSelectionneeMain);
  if (index === -1) return;
  const n = ordreMainIds.length;
  let nouvelIndex = index + direction;
  if (nouvelIndex < 0) nouvelIndex = n - 1;
  if (nouvelIndex >= n) nouvelIndex = 0;
  // CORRECTION : on RETIRE la carte puis on la RÉINSÈRE à sa nouvelle place,
  // au lieu d'échanger juste son contenu avec la case d'arrivée. Pour un
  // déplacement normal (pas de bouclage), les deux donnent le même résultat
  // — mais au bouclage (dernière carte -> première, ou l'inverse), un simple
  // échange de contenu faisait sauter la carte tout à l'autre bout EN TROC
  // avec celle qui s'y trouvait déjà, plutôt que de simplement glisser d'un
  // cran vers sa voisine circulaire (ce qui décale alors toutes les cartes
  // intermédiaires d'un cran, comme n'importe quelle liste réordonnable).
  const [carte] = ordreMainIds.splice(index, 1);
  ordreMainIds.splice(nouvelIndex, 0, carte);
  if (dernierEtat) rendreTable(dernierEtat);
}
el("btn-carte-gauche").addEventListener("click", () => deplacerCarteSelectionnee(-1));
el("btn-carte-droite").addEventListener("click", () => deplacerCarteSelectionnee(1));

// -----------------------------------------------------------------------
// Glisser-déposer pour réorganiser sa main
// -----------------------------------------------------------------------
// À la souris : on attrape la carte et on la glisse (dès 6 px de mouvement).
// Au doigt : appui LONG (~0,25 s) sur la carte, puis glisser — un simple
// balayage rapide continue de faire défiler la main horizontalement, sans
// jamais déplacer une carte par erreur. Un petit trait doré montre où la
// carte va s'insérer, et la main défile toute seule quand on approche d'un
// bord.

let dragMain = null; // { id, el, dernierX, marqueur, raf } pendant un glissé actif
let ignorerClicMainJusqua = 0;

const SEUIL_GLISSE_SOURIS = 6;
const DELAI_APPUI_LONG = 260;
const TOLERANCE_APPUI_LONG = 10;

// Pendant un glissé au doigt, on empêche le navigateur de faire défiler la
// page (sinon il "vole" le geste). Écouteur non passif, enregistré une fois.
window.addEventListener("touchmove", (evt) => {
  if (dragMain) evt.preventDefault();
}, { passive: false });

function annulerDragMain() {
  if (!dragMain) return;
  cancelAnimationFrame(dragMain.raf);
  if (dragMain.marqueur) dragMain.marqueur.remove();
  detruireFantome(dragMain.el);
  dragMain = null;
}

function calculerInsertionMain(clientX) {
  const autres = Array.from(el("jeu-main").querySelectorAll(".carte"))
    .filter((c) => c.dataset.id !== dragMain.id);
  let index = 0;
  for (const c of autres) {
    const r = c.getBoundingClientRect();
    if (clientX > r.left + r.width / 2) index += 1; else break;
  }
  return { index, autres };
}

function afficherMarqueurInsertion(index, autres) {
  const conteneur = el("jeu-main");
  if (!dragMain.marqueur) {
    const m = document.createElement("div");
    m.className = "marqueur-insertion";
    conteneur.appendChild(m);
    dragMain.marqueur = m;
  }
  const ref = autres[0];
  let gauche = 0;
  if (autres.length > 0) {
    if (index < autres.length) {
      gauche = autres[index].offsetLeft - 5;
    } else {
      const derniere = autres[autres.length - 1];
      gauche = derniere.offsetLeft + derniere.offsetWidth + 3;
    }
  }
  dragMain.marqueur.style.left = gauche + "px";
  dragMain.marqueur.style.top = (ref ? ref.offsetTop : 0) + "px";
  dragMain.marqueur.style.height = (ref ? ref.offsetHeight : 60) + "px";
}

function mettreAJourInsertionMain(clientX) {
  const { index, autres } = calculerInsertionMain(clientX);
  afficherMarqueurInsertion(index, autres);
}

function boucleAutoDefilementMain() {
  if (!dragMain) return;
  const conteneur = el("jeu-main");
  const r = conteneur.getBoundingClientRect();
  const ZONE = 56;
  const VITESSE_MAX = 16;
  let v = 0;
  if (dragMain.dernierX < r.left + ZONE) {
    v = -Math.min(VITESSE_MAX, Math.ceil((r.left + ZONE - dragMain.dernierX) / 4));
  } else if (dragMain.dernierX > r.right - ZONE) {
    v = Math.min(VITESSE_MAX, Math.ceil((dragMain.dernierX - (r.right - ZONE)) / 4));
  }
  if (v !== 0) {
    conteneur.scrollLeft += v;
    mettreAJourInsertionMain(dragMain.dernierX);
  }
  dragMain.raf = requestAnimationFrame(boucleAutoDefilementMain);
}

function brancherGlisserDeposerMain(carteEl, carteId) {
  let depart = null;
  let minuteur = null;

  function activer(evt) {
    clearTimeout(minuteur);
    depart.actif = true;
    try { carteEl.setPointerCapture(depart.pointerId); } catch (e) { /* ignore */ }
    demarrerFantome(carteEl, evt);
    dragMain = { id: carteId, el: carteEl, dernierX: evt.clientX, marqueur: null, raf: 0 };
    if (navigator.vibrate) { try { navigator.vibrate(12); } catch (e) { /* ignore */ } }
    mettreAJourInsertionMain(evt.clientX);
    dragMain.raf = requestAnimationFrame(boucleAutoDefilementMain);
  }

  carteEl.addEventListener("pointerdown", (evt) => {
    if (evt.pointerType === "mouse" && evt.button !== 0) return;
    depart = {
      x: evt.clientX, y: evt.clientY, pointerId: evt.pointerId,
      tactile: evt.pointerType !== "mouse", actif: false,
    };
    if (depart.tactile) {
      const point = { clientX: evt.clientX, clientY: evt.clientY };
      minuteur = setTimeout(() => { if (depart && !depart.actif) activer(point); }, DELAI_APPUI_LONG);
    } else {
      try { carteEl.setPointerCapture(evt.pointerId); } catch (e) { /* ignore */ }
    }
  });

  carteEl.addEventListener("pointermove", (evt) => {
    if (!depart || evt.pointerId !== depart.pointerId) return;
    if (!depart.actif) {
      const distance = Math.hypot(evt.clientX - depart.x, evt.clientY - depart.y);
      if (depart.tactile) {
        // Le doigt bouge avant la fin de l'appui long : c'est un défilement.
        if (distance > TOLERANCE_APPUI_LONG) { clearTimeout(minuteur); depart = null; }
      } else if (distance > SEUIL_GLISSE_SOURIS) {
        activer(evt);
      }
      return;
    }
    if (!dragMain) return;
    dragMain.dernierX = evt.clientX;
    deplacerFantome(evt);
    mettreAJourInsertionMain(evt.clientX);
  });

  function terminer(evt, annule) {
    clearTimeout(minuteur);
    if (!depart) return;
    const etaitActif = depart.actif;
    depart = null;
    if (!etaitActif) return;
    ignorerClicMainJusqua = Date.now() + 120;
    if (!dragMain) return;
    const { index, autres } = calculerInsertionMain(evt.clientX !== undefined ? evt.clientX : dragMain.dernierX);
    annulerDragMain();
    if (annule) return;
    const ids = autres.map((c) => c.dataset.id);
    ids.splice(index, 0, carteId);
    ordreMainIds = ids;
    if (dernierEtat) rendreTable(dernierEtat);
  }
  carteEl.addEventListener("pointerup", (evt) => terminer(evt, false));
  carteEl.addEventListener("pointercancel", (evt) => terminer(evt, true));
  carteEl.addEventListener("contextmenu", (evt) => evt.preventDefault());
}

// -----------------------------------------------------------------------
// Modale : S'étaler
// -----------------------------------------------------------------------

el("btn-action-etaler").addEventListener("click", ouvrirModaleEtaler);
el("btn-etaler-annuler").addEventListener("click", fermerModaleEtaler);

function ouvrirModaleEtaler() {
  if (!dernierEtat) return;
  const nbGroupes = dernierEtat.contrat_structure.length;
  groupesEtalement = Array.from({ length: nbGroupes }, () => []);
  carteEnAttenteEtaler = null;
  carteSelectionneeMain = null; // évite tout résidu visuel dans la main derrière la modale
  modaleEtalerOuverte = true;
  el("etaler-erreur").textContent = "";
  el("etaler-description").textContent = dernierEtat.contrat_description;
  rendreModaleEtaler();
  el("modale-etaler").hidden = false;
}

function fermerModaleEtaler() {
  modaleEtalerOuverte = false;
  el("modale-etaler").hidden = true;
}

function cartesDejaPlacees() {
  return new Set(groupesEtalement.flat());
}

function retirerDeTousLesGroupesEtalement(carteId) {
  groupesEtalement = groupesEtalement.map((g) => g.filter((cid) => cid !== carteId));
}

function rendreModaleEtaler() {
  if (!dernierEtat) return;
  const placees = cartesDejaPlacees();

  // Groupes
  const conteneurGroupes = el("etaler-groupes");
  conteneurGroupes.innerHTML = "";
  groupesEtalement.forEach((groupeIds, index) => {
    // AJOUT : titre de zone basé sur le CONTENU du contrat ("Suite", "Brelan")
    // plutôt qu'un numéro générique — et affiche la taille attendue pour que
    // ce soit visible d'un coup d'œil si un groupe a trop ou pas assez de
    // cartes (demande explicite après une confusion sur ce point).
    const composant = dernierEtat.contrat_structure[index] || [];
    const typeComposant = composant[0] === "suite" ? "Suite" : "Brelan";
    const tailleVoulue = composant[1];
    const boite = document.createElement("div");
    boite.className = "groupe-etalement cliquable";
    const nb = groupeIds.length;
    const assez = nb >= tailleVoulue;
    boite.innerHTML = `<div class="groupe-etalement__titre${assez ? " groupe-etalement__titre--ok" : ""}">${typeComposant} — ${nb} carte${nb > 1 ? "s" : ""} (minimum ${tailleVoulue})</div>`;
    const zoneCartes = document.createElement("div");
    zoneCartes.className = "groupe-etalement__cartes";

    groupeIds.forEach((id) => {
      const carteData = dernierEtat.ma_main.find((c) => c.id === id);
      if (!carteData) return;
      const carteEl = creerElementCarte(carteData, { selectionnable: true, miniature: true });
      rendreGlissable(carteEl, {
        onTap: () => {
          // Toucher une carte déjà posée -> elle retourne en main.
          retirerDeTousLesGroupesEtalement(id);
          rendreModaleEtaler();
        },
        onDragStart: (evt) => demarrerFantome(carteEl, evt),
        onDragMove: (evt) => deplacerFantome(evt),
        onDrop: (evt) => {
          detruireFantome(carteEl);
          deposerCarteEtalement(id, evt);
        },
      });
      zoneCartes.appendChild(carteEl);
    });
    boite.appendChild(zoneCartes);

    boite.addEventListener("click", (evt) => {
      if (evt.target.closest(".carte")) return;
      if (carteEnAttenteEtaler) {
        retirerDeTousLesGroupesEtalement(carteEnAttenteEtaler);
        groupesEtalement[index].push(carteEnAttenteEtaler);
        carteEnAttenteEtaler = null;
        rendreModaleEtaler();
      }
    });

    conteneurGroupes.appendChild(boite);
  });

  // Main disponible (glissable vers un groupe, ou cliquable en 2 temps)
  // CORRECTION : on utilise le même ordre que celui choisi par le joueur
  // dans sa main (mainOrdonnee), pas l'ordre brut renvoyé par le serveur —
  // sinon les cartes changent de place entre la table et cette fenêtre.
  const dispo = mainOrdonnee(dernierEtat).filter((c) => !placees.has(c.id));
  const mainDiv = el("etaler-main");
  mainDiv.innerHTML = "";
  dispo.forEach((carte) => {
    const carteEl = creerElementCarte(carte, {
      selectionnable: true,
      selectionnee: carteEnAttenteEtaler === carte.id,
    });
    rendreGlissable(carteEl, {
      onTap: () => {
        carteEnAttenteEtaler = (carteEnAttenteEtaler === carte.id) ? null : carte.id;
        rendreModaleEtaler();
      },
      onDragStart: (evt) => demarrerFantome(carteEl, evt),
      onDragMove: (evt) => deplacerFantome(evt),
      onDrop: (evt) => {
        detruireFantome(carteEl);
        deposerCarteEtalement(carte.id, evt);
      },
    });
    mainDiv.appendChild(carteEl);
  });
}

function deposerCarteEtalement(carteId, evt) {
  // AJOUT : glisser-déposer une carte directement sur un groupe (en plus du
  // clic en 2 temps qui reste disponible). On retire d'abord la carte de
  // partout, puis on la place dans le groupe visé si le relâchement tombe
  // bien sur un groupe ; sinon elle retourne simplement dans le pool "main".
  retirerDeTousLesGroupesEtalement(carteId);
  carteEnAttenteEtaler = null;
  const groupeCible = trouverCibleSous(evt, ".groupe-etalement");
  if (groupeCible) {
    const index = Array.from(el("etaler-groupes").children).indexOf(groupeCible);
    if (index !== -1) groupesEtalement[index].push(carteId);
  }
  rendreModaleEtaler();
}

// Surlignage visuel de la zone survolée pendant un glissé (délégation simple :
// on écoute au niveau du document pendant qu'un fantôme existe).
document.addEventListener("pointermove", (evt) => {
  if (!carteFantome) return;
  document.querySelectorAll(".groupe-etalement.survole, .groupe-tapis.survole")
    .forEach((e) => e.classList.remove("survole"));
  const cible = document.elementFromPoint(evt.clientX, evt.clientY);
  const groupe = cible && (cible.closest(".groupe-etalement") || cible.closest(".groupe-tapis.cliquable"));
  if (groupe) groupe.classList.add("survole");
});

el("btn-etaler-valider").addEventListener("click", () => {
  const groupesNonVides = groupesEtalement.filter((g) => g.length > 0);
  if (groupesNonVides.length !== groupesEtalement.length) {
    el("etaler-erreur").textContent = "Remplis tous les groupes avant de valider.";
    return;
  }
  el("etaler-erreur").textContent = "";
  socket.emit("etaler", { code: monCode, groupes: groupesEtalement });
});

// -----------------------------------------------------------------------
// Modale : Rajouter sur la table
// -----------------------------------------------------------------------

el("btn-action-rajouter").addEventListener("click", () => {
  // AJOUT : si une carte était déjà sélectionnée dans la main (avant d'ouvrir
  // cette fenêtre), on la garde "en attente" directement — il ne reste plus
  // qu'à toucher le groupe visé, pas besoin de la resélectionner ici.
  carteEnAttenteRajouter = carteSelectionneeMain || null;
  carteSelectionneeMain = null;
  choixPositionRajout = null;
  el("rajouter-erreur").textContent = "";
  modaleRajouterOuverte = true;
  rendreModaleRajouter();
  el("modale-rajouter").hidden = false;
});

el("btn-rajouter-annuler").addEventListener("click", () => {
  modaleRajouterOuverte = false;
  choixPositionRajout = null;
  // CORRECTION : si une carte était en attente (sélectionnée dans la main,
  // ou choisie dans cette fenêtre) sans qu'on ait finalisé le rajout, elle
  // reste sélectionnée dans la main en refermant — sinon il fallait cliquer
  // sur une autre carte puis revenir pour pouvoir enfin la défausser.
  if (carteEnAttenteRajouter) {
    carteSelectionneeMain = carteEnAttenteRajouter;
    carteEnAttenteRajouter = null;
  }
  el("modale-rajouter").hidden = true;
  if (dernierEtat) rendreTable(dernierEtat);
});

function estGroupeBrelan(groupe) {
  // CORRECTION : même bug que ordonnerPourAffichage — se baser sur les
  // cartes sans ambiguïté (ni Joker ni "2"), pas sur le flag .joker qui
  // exclurait à tort un "2" utilisé comme vraie carte dans une suite.
  const sansAmbiguite = groupe.filter((c) => c.valeur !== 0 && c.valeur !== 2);
  return sansAmbiguite.length >= 2 && sansAmbiguite.every((c) => c.valeur === sansAmbiguite[0].valeur);
}

// AJOUT : point d'entrée unique pour tenter un rajout, qu'il vienne d'un
// clic en 2 temps ou d'un glisser-déposer. Si la carte est un joker/2 et que
// le groupe visé est une suite (pas un brelan), la position est ambiguë
// (avant ou après) : on demande au joueur plutôt que de choisir à sa place.
function tenterRajout(carteId, indexGroupe) {
  const carteData = dernierEtat.ma_main.find((c) => c.id === carteId);
  const groupe = dernierEtat.tapis[indexGroupe];
  if (!carteData || !groupe) return;

  el("rajouter-erreur").textContent = "";

  const groupeEstBrelan = groupe.type ? groupe.type === "brelan" : estGroupeBrelan(groupe.cartes);
  if (carteData.joker && groupe.cartes.length > 0 && !groupeEstBrelan) {
    // CORRECTION : on ne propose plus systématiquement le choix "avant /
    // après" — on demande d'abord au serveur, sans rien modifier, si chaque
    // côté est réellement possible. S'il n'y a nulle part où ce joker peut
    // aller, inutile de poser la question : le message d'erreur s'affiche
    // directement (voir socket.on("positions_rajout", ...) plus bas).
    socket.emit("verifier_positions_rajout", { code: monCode, carte_id: carteId, index_groupe: indexGroupe });
    return;
  }

  // CORRECTION : on NE vide PLUS carteEnAttenteRajouter ici. Le serveur peut
  // très bien refuser ce rajout (groupe incompatible) — le vider tout de
  // suite forçait à resélectionner la carte en main pour pouvoir retenter sur
  // un autre groupe, et laissait en plus un surlignage périmé (la carte
  // paraissait toujours sélectionnée alors que l'état interne disait "aucune
  // carte choisie"). Elle n'est désormais effacée que lorsque le serveur
  // confirme le rajout — voir socket.on("etat_partie", ...) plus haut.
  socket.emit("rajouter", { code: monCode, carte_id: carteId, index_groupe: indexGroupe });
  rendreModaleRajouter();
}

socket.on("positions_rajout", (data) => {
  const { carte_id, index_groupe, debut, fin, message } = data;
  if (debut && fin) {
    // Les deux côtés fonctionnent vraiment : là, la question a un sens.
    choixPositionRajout = { carteId: carte_id, indexGroupe: index_groupe };
    carteEnAttenteRajouter = null;
  } else if (debut || fin) {
    // Un seul côté fonctionne : pas besoin de demander, on l'applique direct.
    socket.emit("rajouter", { code: monCode, carte_id, index_groupe, position: debut ? "debut" : "fin" });
    carteEnAttenteRajouter = carte_id;
  } else {
    // Aucun des deux côtés ne fonctionne : message précis tout de suite, la
    // carte reste sélectionnée pour pouvoir retenter sur un autre groupe.
    el("rajouter-erreur").textContent = message || "Cette carte ne peut pas être ajoutée à ce groupe.";
    carteEnAttenteRajouter = carte_id;
  }
  rendreModaleRajouter();
});

el("btn-position-debut").addEventListener("click", () => {
  if (!choixPositionRajout) return;
  el("rajouter-erreur").textContent = "";
  socket.emit("rajouter", { code: monCode, carte_id: choixPositionRajout.carteId, index_groupe: choixPositionRajout.indexGroupe, position: "debut" });
  // CORRECTION : même principe que tenterRajout — on remet la carte "en
  // attente" (plutôt que de tout effacer) tant que le serveur n'a pas
  // confirmé, pour pouvoir retenter ailleurs sans la resélectionner si ce
  // choix de position est refusé.
  carteEnAttenteRajouter = choixPositionRajout.carteId;
  choixPositionRajout = null;
  rendreModaleRajouter();
});
el("btn-position-fin").addEventListener("click", () => {
  if (!choixPositionRajout) return;
  el("rajouter-erreur").textContent = "";
  socket.emit("rajouter", { code: monCode, carte_id: choixPositionRajout.carteId, index_groupe: choixPositionRajout.indexGroupe, position: "fin" });
  carteEnAttenteRajouter = choixPositionRajout.carteId;
  choixPositionRajout = null;
  rendreModaleRajouter();
});
el("btn-position-annuler").addEventListener("click", () => {
  choixPositionRajout = null;
  rendreModaleRajouter();
});

function rendreModaleRajouter() {
  if (!dernierEtat) return;

  el("rajouter-choix-position").hidden = !choixPositionRajout;

  const tapisDiv = el("rajouter-tapis");
  tapisDiv.innerHTML = "";
  if (dernierEtat.tapis.length === 0) {
    const p = document.createElement("p");
    p.className = "astuce";
    p.textContent = "Aucun groupe sur la table pour l'instant.";
    tapisDiv.appendChild(p);
  }

  // AJOUT : même regroupement par zone de joueur que sur la table principale
  // (plus facile de repérer à qui appartient chaque groupe avant d'y ajouter
  // une carte). On garde toujours l'INDEX D'ORIGINE dans dernierEtat.tapis —
  // celui que le serveur attend — via un attribut data-index plutôt qu'une
  // position dans le DOM, pour que le glisser-déposer reste correct même une
  // fois les groupes répartis dans des zones imbriquées.
  dernierEtat.joueurs.forEach((j) => {
    const groupesDuJoueur = dernierEtat.tapis
      .map((groupe, index) => ({ groupe, index }))
      .filter(({ groupe }) => groupe.proprietaire === j.nom);
    if (groupesDuJoueur.length === 0) return;

    const zoneDiv = document.createElement("div");
    zoneDiv.className = "zone-etalement";
    const titre = document.createElement("div");
    titre.className = "zone-etalement__titre";
    titre.textContent = j.nom === dernierEtat.mon_pseudo ? "Ton étalage" : `Étalage de ${j.nom}`;
    zoneDiv.appendChild(titre);

    const groupesDiv = document.createElement("div");
    groupesDiv.className = "zone-etalement__groupes";
    groupesDuJoueur.forEach(({ groupe, index }) => {
      const boite = document.createElement("div");
      boite.className = "groupe-tapis cliquable";
      boite.dataset.index = index;
      ordonnerPourAffichage(groupe.cartes, groupe.type).forEach((carte) => boite.appendChild(creerElementCarte(carte, { miniature: true })));
      boite.addEventListener("click", () => {
        if (!carteEnAttenteRajouter) {
          el("rajouter-erreur").textContent = "Touche d'abord une carte de ta main.";
          return;
        }
        tenterRajout(carteEnAttenteRajouter, index);
      });
      groupesDiv.appendChild(boite);
    });
    zoneDiv.appendChild(groupesDiv);
    tapisDiv.appendChild(zoneDiv);
  });

  const mainDiv = el("rajouter-main");
  mainDiv.innerHTML = "";
  mainOrdonnee(dernierEtat).forEach((carte) => {
    const carteEl = creerElementCarte(carte, {
      selectionnable: true,
      selectionnee: carteEnAttenteRajouter === carte.id,
    });
    rendreGlissable(carteEl, {
      onTap: () => {
        carteEnAttenteRajouter = (carteEnAttenteRajouter === carte.id) ? null : carte.id;
        rendreModaleRajouter();
      },
      onDragStart: (evt) => demarrerFantome(carteEl, evt),
      onDragMove: (evt) => deplacerFantome(evt),
      onDrop: (evt) => {
        detruireFantome(carteEl);
        const groupeCible = trouverCibleSous(evt, "#rajouter-tapis .groupe-tapis.cliquable");
        if (groupeCible) {
          // CORRECTION : les groupes sont maintenant imbriqués dans des
          // zones par joueur, donc leur position parmi les enfants directs
          // de #rajouter-tapis ne correspond plus à l'index côté serveur —
          // on lit l'index d'origine posé sur chaque boîte (voir plus haut).
          const index = Number(groupeCible.dataset.index);
          if (!Number.isNaN(index)) {
            tenterRajout(carte.id, index);
          }
        } else {
          carteEnAttenteRajouter = null;
        }
      },
    });
    mainDiv.appendChild(carteEl);
  });
}

// -----------------------------------------------------------------------
// Transition entre manches (animation + classement + prochain contrat)
// -----------------------------------------------------------------------

socket.on("resultat_mene", (data) => {
  // Si une modale d'action était ouverte, ses cartes sélectionnées font
  // référence à l'ancienne main : on ferme tout pour repartir propre.
  if (modaleEtalerOuverte) fermerModaleEtaler();
  if (modaleRajouterOuverte) { modaleRajouterOuverte = false; choixPositionRajout = null; el("modale-rajouter").hidden = true; }
  carteSelectionneeMain = null;

  const bonusTxt = data.bonus_d_un_coup
    ? " · Fini d'un coup (étalement puis dernière carte dans le même tour) : points doublés pour qui ne s'était pas étalé !"
    : "";
  el("resultat-titre").textContent = `${data.gagnant} remporte la manche !`;
  const detailTxt = `${data.gagnant} : 0 point · ` + data.details_perdants.map((p) => `${p.nom} +${p.points}${p.double ? " (doublé)" : ""}`).join(" · ");
  el("resultat-detail").textContent = detailTxt + bonusTxt;

  const liste = el("resultat-classement");
  liste.innerHTML = "";
  data.classement.forEach((j) => {
    const li = document.createElement("li");
    li.innerHTML = `<span>${j.nom}</span><span>${j.score} pts</span>`;
    liste.appendChild(li);
  });

  el("resultat-prochain").textContent = data.partie_terminee
    ? ""
    : `Prochain contrat : ${data.prochain_contrat_description}`;

  el("overlay-resultat-mene").hidden = false;

  clearTimeout(minuteurResultatMene);
  minuteurResultatMene = setTimeout(() => {
    el("overlay-resultat-mene").hidden = true;
  }, data.partie_terminee ? 1200 : 5500);
});

el("overlay-resultat-mene").addEventListener("click", () => {
  clearTimeout(minuteurResultatMene);
  el("overlay-resultat-mene").hidden = true;
});

// -----------------------------------------------------------------------
// Fin de partie
// -----------------------------------------------------------------------

socket.on("partie_terminee", (data) => {
  clearTimeout(minuteurResultatMene);
  el("overlay-resultat-mene").hidden = true;

  el("fin-titre").textContent = `🏆 ${data.vainqueur} remporte la partie !`;
  const liste = el("fin-classement");
  liste.innerHTML = "";
  data.classement.forEach((j) => {
    const li = document.createElement("li");
    li.innerHTML = `<span>${j.nom}</span><span>${j.score} pts</span>`;
    liste.appendChild(li);
  });
  el("modale-fin").hidden = false;
});

el("btn-fin-fermer").addEventListener("click", () => {
  try { localStorage.removeItem("ramiSession"); } catch (e) { /* ignore */ }
  window.location.reload();
});

// -----------------------------------------------------------------------
// Erreurs génériques
// -----------------------------------------------------------------------

socket.on("erreur", (data) => afficherErreurCiblee(data.message));

socket.on("connect_error", () => toast("Connexion au serveur impossible pour le moment."));
