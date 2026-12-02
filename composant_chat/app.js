/* Logique de l'interface : protocole Streamlit, thème, navigation, historique, conversation, dictée vocale, pages. */
(function () { /* Fonction isolée : aucune variable globale */
  "use strict"; /* Mode strict : détecte les erreurs courantes */

  /* ===== Protocole de communication avec Streamlit ===== */
  const envoyer = (type, data) => window.parent.postMessage(Object.assign({ isStreamlitMessage: true, type: type }, data), "*"); /* Envoie un message au parent */
  const Streamlit = { /* Petite API Streamlit */
    pret: () => envoyer("streamlit:componentReady", { apiVersion: 1 }), /* Annonce que le composant est prêt */
    valeur: (v) => envoyer("streamlit:setComponentValue", { value: v, dataType: "json" }), /* Renvoie un événement à Python */
    hauteur: (h) => envoyer("streamlit:setFrameHeight", { height: h }), /* Fixe la hauteur du cadre */
  }; /* Fin de l'API */

  /* ===== Raccourcis et état local ===== */
  const $ = (s, r) => (r || document).querySelector(s); /* Premier élément correspondant */
  const $$ = (s, r) => Array.from((r || document).querySelectorAll(s)); /* Tous les éléments correspondants */
  const icone = (nom) => '<svg class="ic" aria-hidden="true"><use href="#i-' + nom + '"/></svg>'; /* HTML d'une icône du sprite */
  const tactile = window.matchMedia("(pointer: coarse)").matches; /* Appareil tactile ? */
  const normaliser = (t) => t.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, ""); /* Minuscules sans accents (recherche) */
  const S = { etat: null, epoch: null, rendus: 0, attente: null, minuteur: null, dernier: null, page: "accueil", ecoute: false, tts: false, pref: "auto", nonce: null, selection: new Set(), cache: {}, premier: false, testsEnCours: false, chips: "", histo: "" }; /* État de l'interface */
  const champ = $("#champ"), btnEnvoyer = $("#btn-envoyer"), btnMicro = $("#btn-micro"), composer = $("#composer"), fil = $("#fil"), zoneDefil = $("#defilement"); /* Éléments fréquents */
  const TITRES = { accueil: "Accueil", chat: "Conversation", guide: "Guide d'utilisation", kb: "Base de connaissances", tests: "Tests", apropos: "À propos" }; /* Titre de chaque page */

  /* ===== Intégration au cadre Streamlit ===== */
  try { if (window.frameElement) window.frameElement.style.cssText = "position:fixed;inset:0;width:100vw;height:100dvh;border:0;z-index:1000"; } catch (e) {} /* Plein écran sans marges */
  try { /* Icône d'onglet vectorielle (sans emoji) */
    const d = window.parent.document; /* Document parent */
    const svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect width="24" height="24" rx="6" fill="#0a6a62"/><g transform="translate(4 4) scale(.67)" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7Z"/><path d="M3.22 12H9.5l.5-1 2 4.5 2-7 1.5 3.5h5.27"/></g></svg>'; /* SVG de l'icône */
    let l = d.querySelector('link[rel~="icon"]'); /* Lien d'icône existant */
    if (!l) { l = d.createElement("link"); l.rel = "icon"; d.head.appendChild(l); } /* Crée le lien si absent */
    l.type = "image/svg+xml"; l.href = "data:image/svg+xml," + encodeURIComponent(svg); /* Applique l'icône */
    d.title = "Assistant d'orientation"; /* Titre d'onglet cohérent */
  } catch (e) {} /* Sans importance si le parent est inaccessible */

  /* ===== Notifications discrètes ===== */
  function toast(message, type) { /* Affiche une notification éphémère (type : ok, erreur ou info) */
    const t = document.createElement("div"); t.className = "toast toast-" + (type || "info"); /* Crée la notification */
    t.innerHTML = icone(type === "erreur" ? "alert" : type === "ok" ? "check-circle" : "info") + "<span></span>"; /* Icône selon le type */
    t.lastChild.textContent = message; /* Texte inséré sans HTML (sécurité) */
    $("#toasts").appendChild(t); /* L'ajoute à la pile */
    while ($("#toasts").children.length > 3) $("#toasts").firstChild.remove(); /* Jamais plus de trois à la fois */
    setTimeout(() => { t.classList.add("sortie"); setTimeout(() => t.remove(), 280); }, 2800); /* Disparition en douceur */
  } /* Fin de toast */

  /* ===== Boîte de confirmation pour les actions importantes ===== */
  function confirmer(titre, texte, libelle) { /* Renvoie une promesse : true si l'utilisateur confirme */
    return new Promise((resoudre) => { /* La promesse attend le choix */
      const d = $("#dlg-confirm"); /* Élément <dialog> */
      $("#dlg-titre").textContent = titre; $("#dlg-texte").textContent = texte; $("#dlg-ok").textContent = libelle; /* Textes */
      if (typeof d.showModal !== "function") { resoudre(window.confirm(titre + "\n" + texte)); return; } /* Repli pour un navigateur sans <dialog> */
      let fait = false; /* Évite une double résolution */
      const fin = (v) => { if (fait) return; fait = true; d.removeEventListener("close", surFermeture); if (d.open) d.close(); resoudre(v); }; /* Termine avec la réponse */
      const surFermeture = () => fin(false); /* Échap ferme le dialogue : équivaut à annuler */
      d.addEventListener("close", surFermeture); /* Écoute la fermeture */
      $("#dlg-ok").onclick = () => fin(true); $("#dlg-annuler").onclick = () => fin(false); /* Boutons */
      d.showModal(); $("#dlg-annuler").focus(); /* Ouvre, le focus va sur l'option sûre */
    }); /* Fin de la promesse */
  } /* Fin de confirmer */

  /* ===== Thème clair, sombre ou automatique ===== */
  const mq = window.matchMedia("(prefers-color-scheme: dark)"); /* Préférence du système */
  const THEMES = [["light", "Clair", "sun"], ["dark", "Sombre", "moon"], ["auto", "Automatique", "monitor"]]; /* Thèmes proposés */
  function appliquerTheme(pref, annoncer) { /* Applique un thème et le mémorise */
    S.pref = pref; /* Mémorise la préférence */
    const effectif = pref === "auto" ? (mq.matches ? "dark" : "light") : pref; /* Thème réellement affiché */
    document.documentElement.setAttribute("data-theme", effectif); /* Applique au composant */
    try { window.parent.document.documentElement.setAttribute("data-theme", effectif); } catch (e) {} /* Applique aussi à la page parente */
    try { localStorage.setItem("theme-pref", pref); } catch (e) {} /* Persistance dans le stockage local */
    try { document.cookie = "theme_pref=" + pref + "; path=/; max-age=31536000; SameSite=Lax"; } catch (e) {} /* Cookie lu par Python au prochain chargement (zéro flash) */
    const t = THEMES.find((x) => x[0] === pref); /* Entrée du thème choisi */
    $("#theme-use").setAttribute("href", "#i-" + t[2]); /* Icône du bouton */
    $("#btn-theme").title = "Thème : " + t[1]; /* Infobulle */
    $$("#menu-theme button").forEach((b) => { b.querySelector(".coche").style.visibility = b.dataset.theme === pref ? "visible" : "hidden"; }); /* Coche sur l'option active */
    if (annoncer) toast("Thème : " + t[1].toLowerCase(), "ok"); /* Retour visuel */
  } /* Fin de appliquerTheme */
  THEMES.forEach(([cle, nom, ico]) => { /* Construit le menu de thème */
    const b = document.createElement("button"); b.type = "button"; b.setAttribute("role", "menuitemradio"); b.dataset.theme = cle; /* Entrée */
    b.innerHTML = icone(ico) + '<span class="menu-txt"><strong>' + nom + "</strong></span>" + icone("check").replace('class="ic"', 'class="ic coche"'); /* Icône, nom, coche */
    b.addEventListener("click", () => { appliquerTheme(cle, true); fermerMenus(); }); /* Applique puis ferme */
    $("#menu-theme").appendChild(b); /* Ajoute l'entrée */
  }); /* Fin du menu de thème */
  let prefInitiale = "auto"; try { prefInitiale = localStorage.getItem("theme-pref") || "auto"; } catch (e) {} /* Lit la préférence enregistrée */
  appliquerTheme(prefInitiale, false); /* Applique au démarrage */
  mq.addEventListener("change", () => { if (S.pref === "auto") appliquerTheme("auto", false); }); /* Suit le système en mode automatique */

  /* ===== Menus déroulants ===== */
  const MENUS = { demo: ["#btn-demo", "#menu-demo"], theme: ["#btn-theme", "#menu-theme"] }; /* Boutons et panneaux */
  function fermerMenus() { Object.values(MENUS).forEach(([b, m]) => { $(m).hidden = true; $(b).setAttribute("aria-expanded", "false"); }); } /* Ferme tous les menus */
  function basculerMenu(nom) { /* Ouvre un menu et ferme les autres */
    const [b, m] = MENUS[nom]; const ouvrir = $(m).hidden; /* Doit-on l'ouvrir ? */
    fermerMenus(); $(m).hidden = !ouvrir; $(b).setAttribute("aria-expanded", String(ouvrir)); /* Applique */
  } /* Fin de basculerMenu */
  $("#btn-demo").addEventListener("click", (e) => { e.stopPropagation(); basculerMenu("demo"); }); /* Menu des démonstrations */
  $("#btn-theme").addEventListener("click", (e) => { e.stopPropagation(); basculerMenu("theme"); }); /* Menu de thème */
  document.addEventListener("click", (e) => { if (!e.target.closest(".menu-zone")) fermerMenus(); }); /* Clic ailleurs : ferme */

  /* ===== Navigation entre les pages et tiroir mobile ===== */
  function ouvrirLateral(ouvrir) { /* Ouvre ou ferme le tiroir (petits écrans) */
    $("#lateral").classList.toggle("ouvert", ouvrir); $("#scrim").hidden = !ouvrir; /* Tiroir et voile */
    $("#btn-menu").setAttribute("aria-expanded", String(ouvrir)); /* Accessibilité */
  } /* Fin de ouvrirLateral */
  function aller(page) { /* Affiche une page */
    S.page = page; /* Mémorise la page */
    $$(".nav-item").forEach((o) => { if (o.dataset.page === page) o.setAttribute("aria-current", "page"); else o.removeAttribute("aria-current"); }); /* Entrée active */
    $$(".page").forEach((p) => p.classList.toggle("actif", p.id === "page-" + page)); /* Page visible */
    $("#titre-page").textContent = TITRES[page]; /* Titre de la barre */
    majBarreEtat(); /* Pastille de progression : visible seulement dans la conversation */
    fermerMenus(); ouvrirLateral(false); /* Ferme menus et tiroir */
    const c = $("#page-" + page + " .contenu"); if (c) c.scrollTop = 0; /* Pages de lecture : retour en haut */
    if (page === "chat") { defiler(true); if (!tactile) champ.focus(); } /* Conversation : descend et place le curseur */
  } /* Fin de aller */
  $$(".nav-item").forEach((o) => o.addEventListener("click", () => aller(o.dataset.page))); /* Clic sur une entrée */
  $("#btn-menu").addEventListener("click", () => ouvrirLateral(true)); /* Ouvre le tiroir */
  $("#btn-fermer-lateral").addEventListener("click", () => ouvrirLateral(false)); /* Ferme le tiroir */
  $("#scrim").addEventListener("click", () => ouvrirLateral(false)); /* Clic sur le voile */
  window.matchMedia("(min-width: 861px)").addEventListener("change", (e) => { if (e.matches) ouvrirLateral(false); }); /* Grand écran : plus de tiroir */

  /* ===== Envoi d'événements vers Python ===== */
  function ajouterProvisoire(texte) { /* Affiche tout de suite le message de l'utilisateur */
    const el = creerMessage({ role: "user", kind: "texte", html: "<p></p>" }, true, 0); /* Message vide */
    el.classList.add("tmp"); el.querySelector("p").textContent = texte; /* Texte inséré sans HTML (sécurité) */
    fil.appendChild(el); /* Ajoute au fil */
  } /* Fin de ajouterProvisoire */
  function majFrappe() { /* Affiche ou masque l'indicateur de réflexion */
    $("#frappe").hidden = S.attente === null || S.page !== "chat"; /* Visible pendant l'attente dans la conversation */
    $("#reponses").classList.toggle("inactif", S.attente !== null); /* Désactive les réponses rapides */
    ajusterChamp(); /* Met à jour l'état du bouton d'envoi */
  } /* Fin de majFrappe */
  function delaiDepasse() { /* Aucun accusé de réception : erreur claire et sans perte de texte */
    S.attente = null; $$(".msg.tmp", fil).forEach((n) => n.remove()); majFrappe(); /* Retire le message provisoire */
    if (S.dernier && S.dernier.type === "message" && !champ.value.trim()) { champ.value = S.dernier.texte; ajusterChamp(); } /* Replace le texte dans le champ */
    montrerErreur("Le serveur ne répond pas. " + (S.dernier && S.dernier.type === "message" ? "Votre message a été replacé dans le champ : vérifiez votre connexion puis renvoyez-le." : "Vérifiez votre connexion puis recommencez.")); /* Message explicite */
  } /* Fin de delaiDepasse */
  function envoyerEvenement(evt, affichage) { /* Envoie un événement à Python */
    if (S.attente !== null) return; /* Une requête est déjà en cours */
    evt.evt_id = Date.now() + "-" + Math.random().toString(36).slice(2, 7); /* Identifiant unique de l'événement */
    S.attente = evt.evt_id; S.dernier = evt; /* Attend l'accusé de réception */
    effacerErreur(); /* Efface une éventuelle erreur précédente */
    if (affichage) ajouterProvisoire(affichage); /* Affichage immédiat */
    majFrappe(); defiler(true); /* Indicateur et défilement */
    clearTimeout(S.minuteur); S.minuteur = setTimeout(() => { if (S.attente !== null) delaiDepasse(); }, 25000); /* Filet de sécurité */
    Streamlit.valeur(evt); /* Transmet à Python */
  } /* Fin de envoyerEvenement */
  const envoyerMessage = (texte) => envoyerEvenement({ type: "message", texte: texte }, texte); /* Envoie un message texte */

  /* ===== Fil de conversation ===== */
  function creerMessage(m, animer, rang) { /* Construit l'élément d'un message */
    const el = document.createElement("div"); /* Conteneur */
    el.className = "msg msg-" + m.role + " kind-" + m.kind + (animer ? "" : " sans-anim"); /* Classes de style */
    if (animer && rang) el.style.animationDelay = Math.min(rang, 4) * 110 + "ms"; /* Apparition échelonnée des réponses */
    const actions = (m.role === "bot" && m.kind === "texte") ? '<div class="msg-actions"><button class="btn-icone petit" type="button" data-action="copier-msg" title="Copier le message" aria-label="Copier le message">' + icone("copy") + '</button><button class="btn-icone petit" type="button" data-action="lire-msg" title="Écouter le message" aria-label="Écouter le message">' + icone("speak") + "</button></div>" : ""; /* Actions de message */
    el.innerHTML = m.role === "bot" ? '<span class="avatar">' + icone("heart-pulse") + '</span><div class="corps">' + m.html + actions + "</div>" : '<div class="corps">' + m.html + "</div>"; /* Contenu produit par Python (échappé côté serveur) */
    return el; /* Élément prêt */
  } /* Fin de creerMessage */
  function defiler(bas) { /* Fait défiler le fil */
    requestAnimationFrame(() => zoneDefil.scrollTo({ top: bas ? zoneDefil.scrollHeight : zoneDefil.scrollTop, behavior: "smooth" })); /* Défilement doux */
  } /* Fin de defiler */
  zoneDefil.addEventListener("scroll", () => { $("#btn-bas").hidden = zoneDefil.scrollHeight - zoneDefil.scrollTop - zoneDefil.clientHeight < 260; }); /* Bouton « revenir en bas » */
  $("#btn-bas").addEventListener("click", () => defiler(true)); /* Revient en bas */
  function preremplir(texte) { /* Place un texte dans le champ sans l'envoyer */
    aller("chat"); champ.value = texte; ajusterChamp(); champ.focus(); /* Va à la conversation et remplit */
    try { champ.setSelectionRange(texte.length, texte.length); } catch (e) {} /* Curseur à la fin */
  } /* Fin de preremplir */
  function dessinerReponses(rep, phase) { /* Dessine les réponses rapides et les aides contextuelles */
    const cle = JSON.stringify([rep, phase, S.epoch, S.nonce]); if (cle === S.chips) return; S.chips = cle; /* Ne reconstruit que si nécessaire (préserve la sélection) */
    const zone = $("#reponses"); zone.innerHTML = ""; S.selection = new Set(); /* Vide la zone */
    const ajouter = (label, classe, action) => { const b = document.createElement("button"); b.type = "button"; b.className = "chip " + classe; b.textContent = label; b.addEventListener("click", action); zone.appendChild(b); return b; }; /* Crée un bouton */
    if (rep && rep.mode !== "aucun") rep.options.forEach((label) => { /* Un bouton par option */
      if (rep.mode === "multi") { /* Choix multiple */
        const b = ajouter(label, "", () => { const on = !S.selection.has(label); on ? S.selection.add(label) : S.selection.delete(label); b.setAttribute("aria-pressed", String(on)); }); /* Bascule la sélection */
        b.setAttribute("aria-pressed", "false"); /* État initial */
      } else ajouter(label, "", () => rep.mode === "suggestions" ? envoyerMessage(label) : envoyerEvenement({ type: "chip", label: label }, label)); /* Envoie la réponse */
    }); /* Fin des options */
    if (rep && rep.mode === "multi") ajouter("Valider", "chip-valider", () => { const l = Array.from(S.selection); envoyerEvenement({ type: "symptomes", labels: l }, l.length ? l.join(", ") : "Aucun de ces signes"); }); /* Validation du choix multiple */
    if (phase === "questions") { /* Aides pendant le questionnaire */
      ajouter("Pourquoi cette question ?", "chip-discret", () => envoyerMessage("Pourquoi cette question ?")); /* Explique la question */
      ajouter("Analyser maintenant", "chip-discret", () => envoyerMessage("Analyser")); /* Arrête les questions */
    } /* Fin des aides du questionnaire */
    if (phase === "resultat") { /* Actions après un résultat */
      ajouter("Corriger une information", "chip-discret", () => preremplir("En fait, ")); /* Prépare une correction */
      ajouter("Nouvelle conversation", "chip-discret", nouvelleConversation); /* Recommence */
    } /* Fin des actions de résultat */
    zone.hidden = zone.children.length === 0; /* Cache la zone si vide */
  } /* Fin de dessinerReponses */

  /* ===== Historique des conversations ===== */
  function libelleHisto(h) { return h.n === 0 ? (h.titre === "Nouvelle conversation" ? "Vide" : "Cas de démonstration") : h.n + (h.n > 1 ? " messages" : " message"); } /* Sous-titre d'une conversation */
  function dessinerHistorique(h) { /* Redessine la liste des conversations */
    const cle = JSON.stringify(h); if (cle === S.histo) return; S.histo = cle; /* Évite les redessins inutiles */
    const ul = $("#histo-liste"); ul.innerHTML = ""; /* Vide la liste */
    h.forEach((c) => { /* Une ligne par conversation */
      const li = document.createElement("li"); li.className = "histo-item" + (c.courante ? " courante" : ""); /* Ligne */
      const ouvrir = document.createElement("button"); ouvrir.type = "button"; ouvrir.className = "histo-ouvrir"; /* Zone cliquable */
      if (c.courante) ouvrir.setAttribute("aria-current", "true"); /* Conversation ouverte */
      ouvrir.innerHTML = '<span class="histo-titre"><span class="pt pt-' + (c.niveau || "") + '"></span><span></span></span><span class="histo-meta"></span>'; /* Structure */
      ouvrir.querySelector(".histo-titre span:last-child").textContent = c.titre; ouvrir.querySelector(".histo-meta").textContent = libelleHisto(c); /* Textes sans HTML */
      ouvrir.addEventListener("click", () => { if (!c.courante) envoyerEvenement({ type: "ouvrir", conv: c.id }, null); aller("chat"); }); /* Rouvre la conversation */
      const suppr = document.createElement("button"); suppr.type = "button"; suppr.className = "btn-icone petit histo-suppr"; suppr.innerHTML = icone("trash"); /* Bouton de suppression */
      suppr.setAttribute("aria-label", "Supprimer la conversation : " + c.titre); suppr.title = "Supprimer cette conversation"; /* Libellés */
      suppr.addEventListener("click", async () => { /* Suppression avec confirmation */
        if (await confirmer("Supprimer cette conversation ?", "« " + c.titre + " » sera effacée définitivement de la session.", "Supprimer")) { envoyerEvenement({ type: "supprimer", conv: c.id }, null); toast("Conversation supprimée", "ok"); } /* Confirmée */
      }); /* Fin de la suppression */
      li.appendChild(ouvrir); li.appendChild(suppr); ul.appendChild(li); /* Assemble la ligne */
    }); /* Fin des lignes */
    $("#histo-vide").hidden = h.length > 0; /* État vide */
    $("#btn-tout-effacer").hidden = !h.some((c) => c.n > 0 || c.titre !== "Nouvelle conversation"); /* « Tout effacer » seulement s'il y a quelque chose */
  } /* Fin de dessinerHistorique */
  function nouvelleConversation() { /* Démarre une nouvelle conversation */
    const cour = S.etat && S.etat.historique.find((c) => c.courante); /* Conversation courante */
    if (cour && cour.n === 0 && cour.titre === "Nouvelle conversation") { aller("chat"); toast("Vous êtes déjà dans une nouvelle conversation", "info"); return; } /* Rien à créer */
    aller("chat"); envoyerEvenement({ type: "nouvelle" }, null); toast("Nouvelle conversation. La précédente reste dans l'historique.", "ok"); /* Crée et informe */
  } /* Fin de nouvelleConversation */
  $("#btn-nouvelle").addEventListener("click", nouvelleConversation); /* Bouton du panneau latéral */
  $("#btn-tout-effacer").addEventListener("click", async () => { /* Efface tout l'historique */
    if (await confirmer("Effacer toutes les conversations ?", "Toutes les conversations de cette session seront supprimées définitivement. Cette action est irréversible.", "Tout effacer")) { envoyerEvenement({ type: "tout_effacer" }, null); aller("chat"); toast("Historique effacé", "ok"); } /* Confirmée */
  }); /* Fin de l'effacement */

  /* ===== Réception de l'état envoyé par Python ===== */
  function injecter(cle, selecteur, html) { if (html && S.cache[cle] !== html) { $(selecteur).innerHTML = html; S.cache[cle] = html; if (cle === "kb") filtrerKb(""); } } /* Injecte une page seulement si elle a changé */
  function majBarreEtat() { /* Pastille de progression dans la barre */
    const e = S.etat, b = $("#barre-etat"); /* Élément et état */
    const visible = e && S.page === "chat" && e.phase === "questions"; /* Seulement pendant le questionnaire */
    b.hidden = !visible; if (visible) b.textContent = "Évaluation : " + Math.round((e.progression || 0) * 100) + " %"; /* Texte */
  } /* Fin de majBarreEtat */
  function majAide(phase) { /* Aide contextuelle et texte d'invite selon la phase */
    const aides = { accueil: tactile ? "Décrivez votre situation avec vos mots, ou touchez une suggestion." : "Entrée pour envoyer · Maj + Entrée pour une nouvelle ligne · « / » pour écrire depuis n'importe où", questions: "Répondez avec les boutons ou écrivez librement. « Je ne sais pas » est une réponse valable.", resultat: "Une information est inexacte ? Écrivez par exemple « en fait, c'était avant-hier »." }; /* Aides */
    const invites = { accueil: "Décrivez votre situation…", questions: "Votre réponse ou une précision…", resultat: "Corriger une information…" }; /* Invites */
    $("#aide").textContent = aides[phase] || aides.accueil; champ.placeholder = invites[phase] || invites.accueil; /* Applique */
  } /* Fin de majAide */
  function recevoir(etat) { /* Met à jour l'interface */
    const memeEpoch = S.epoch === etat.epoch, nouveaux = etat.messages.length > S.rendus; /* Pour décider de la lecture vocale */
    S.etat = etat; /* Mémorise l'état */
    if (!memeEpoch) { fil.innerHTML = ""; S.rendus = 0; S.epoch = etat.epoch; } /* Autre conversation : on repart de zéro */
    const avaitProvisoire = $$(".msg.tmp", fil).length > 0; /* Un message provisoire existe-t-il ? */
    $$(".msg.tmp", fil).forEach((n) => n.remove()); /* Le remplace par le vrai message */
    let dernier = null, resultat = null, rang = 0; /* Dernier élément ajouté, premier résultat ajouté et rang d'apparition */
    etat.messages.slice(S.rendus).forEach((m) => { /* Ajoute les nouveaux messages */
      const anime = memeEpoch && !(m.role === "user" && avaitProvisoire); /* Pas d'animation lors d'un changement de conversation */
      dernier = creerMessage(m, anime, m.role === "bot" && anime ? rang++ : 0); fil.appendChild(dernier); /* Crée et ajoute */
      if (m.kind === "resultat" && !resultat) resultat = dernier; /* Retient la synthèse : elle doit rester visible depuis son début */
    }); /* Fin des ajouts */
    S.rendus = etat.messages.length; /* Met à jour le compteur */
    const res = $$(".msg.kind-resultat", fil); res.forEach((n, i) => n.classList.toggle("ancien", i < res.length - 1)); /* Seul le dernier résultat garde ses détails */
    if (S.attente !== null && etat.ack === S.attente) { S.attente = null; clearTimeout(S.minuteur); } /* Accusé de réception reçu */
    majFrappe(); dessinerReponses(etat.reponses, etat.phase); majAide(etat.phase); /* Indicateur, réponses rapides, aide */
    $("#progres").style.width = Math.round((etat.progression || 0) * 100) + "%"; majBarreEtat(); /* Barre de progression */
    dessinerHistorique(etat.historique || []); majMenuDemos(etat.demos); /* Historique et démonstrations */
    injecter("accueil", "#accueil", etat.accueil); injecter("guide", "#guide", etat.guide); injecter("kb", "#kb", etat.kb); injecter("apropos", "#apropos", etat.apropos); /* Pages statiques */
    if (etat.tests && S.cache.tests !== etat.tests) { S.cache.tests = etat.tests; $("#tests-resultat").innerHTML = etat.tests; if (S.testsEnCours) { S.testsEnCours = false; $("#btn-tests").disabled = false; toast("Tests terminés", "ok"); } } /* Résultats des tests */
    if (resultat) requestAnimationFrame(() => resultat.scrollIntoView({ behavior: "smooth", block: "start" })); /* Un résultat s'affiche toujours depuis son début (l'urgence en premier) */
    else if (dernier) defiler(true); /* Sinon on descend en bas */
    if (etat.nonce !== S.nonce) { S.nonce = etat.nonce; if (S.tts && etat.a_lire && memeEpoch && nouveaux) parler(etat.a_lire); } /* Lit la nouvelle réponse à voix haute */
    if (!S.premier) { S.premier = true; const c = $("#chargement"); c.classList.add("fini"); setTimeout(() => c.remove(), 350); clearTimeout(S.delaiChargement); } /* Retire l'écran de chargement */
    Streamlit.hauteur(window.parent.innerHeight || 800); /* Taille du cadre */
  } /* Fin de recevoir */

  /* ===== Zone de saisie : champ qui grandit, envoi manuel ===== */
  function ajusterChamp() { /* Adapte la hauteur du champ et l'état du bouton d'envoi */
    champ.style.height = "auto"; champ.style.height = Math.min(champ.scrollHeight, 160) + "px"; /* Hauteur selon le contenu (limitée à 160 px) */
    btnEnvoyer.disabled = !champ.value.trim() || S.attente !== null; /* Envoi possible seulement avec du texte */
  } /* Fin de ajusterChamp */
  function soumettre() { /* Envoie le message saisi (action toujours manuelle) */
    const t = champ.value.trim(); /* Texte nettoyé */
    if (!t || S.attente !== null) return; /* Rien à envoyer */
    if (S.ecoute) arreterMicro(); /* Coupe la dictée si elle est en cours */
    champ.value = ""; ajusterChamp(); /* Vide le champ */
    envoyerMessage(t); /* Envoie */
  } /* Fin de soumettre */
  champ.addEventListener("input", ajusterChamp); /* Recalcule à chaque frappe */
  champ.addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.shiftKey && !tactile && !e.isComposing) { e.preventDefault(); soumettre(); } }); /* Entrée envoie ; Maj+Entrée saute une ligne */
  composer.addEventListener("submit", (e) => { e.preventDefault(); soumettre(); }); /* Bouton d'envoi */

  /* ===== Erreurs de saisie (micro, connexion) ===== */
  function montrerErreur(msg) { /* Affiche une erreur compréhensible */
    $("#erreur-texte").textContent = msg; $("#erreur-saisie").hidden = false; /* Texte et affichage */
    if (S.page !== "chat") toast(msg.split(".")[0] + ".", "erreur"); /* Hors conversation : notification */
    clearTimeout(montrerErreur.t); montrerErreur.t = setTimeout(effacerErreur, 10000); /* Disparition automatique */
  } /* Fin de montrerErreur */
  function effacerErreur() { $("#erreur-saisie").hidden = true; } /* Masque l'erreur */
  $("#btn-fermer-erreur").addEventListener("click", effacerErreur); /* Fermeture manuelle */

  /* ===== Dictée vocale : le texte reconnu alimente le champ, sans jamais envoyer ===== */
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition; /* API de reconnaissance vocale du navigateur */
  let rec = null, base = "", finals = "", erreurMicro = false, debutMicro = 0, chrono = null; /* Moteur, texte initial, texte dicté, erreur, début, minuteur */
  function majMicro() { /* Reflète l'état d'écoute dans l'interface */
    btnMicro.classList.toggle("actif", S.ecoute); composer.classList.toggle("ecoute", S.ecoute); /* Styles actifs */
    btnMicro.setAttribute("aria-pressed", String(S.ecoute)); /* Accessibilité */
    btnMicro.setAttribute("aria-label", S.ecoute ? "Arrêter la dictée" : "Dicter avec le micro"); btnMicro.title = S.ecoute ? "Arrêter la dictée" : "Dicter avec le micro"; /* Libellés */
    $("#micro-use").setAttribute("href", S.ecoute ? "#i-stop" : "#i-mic"); /* Icône micro ou arrêt */
    $("#etat-micro").hidden = !S.ecoute; $("#aide").hidden = S.ecoute; /* Indicateur d'écoute */
    clearInterval(chrono); /* Arrête l'ancien chronomètre */
    if (S.ecoute) { debutMicro = Date.now(); $("#micro-duree").textContent = "0:00"; chrono = setInterval(() => { const s = Math.floor((Date.now() - debutMicro) / 1000); $("#micro-duree").textContent = Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0"); }, 500); } /* Chronomètre d'écoute */
  } /* Fin de majMicro */
  function demarrerMicro() { /* Démarre l'écoute */
    effacerErreur(); /* Efface l'ancienne erreur */
    if (!SR) { montrerErreur("La dictée vocale n'est pas disponible sur ce navigateur ou cet appareil. Utilisez Chrome ou Edge, ou écrivez votre message."); return; } /* Navigateur non compatible */
    if (window.isSecureContext === false) { montrerErreur("La dictée vocale nécessite une connexion sécurisée (https ou localhost)."); return; } /* Contexte non sécurisé */
    try { window.speechSynthesis.cancel(); } catch (e) {} /* Coupe la lecture vocale en cours */
    rec = new SR(); rec.lang = "fr-FR"; rec.interimResults = true; rec.continuous = true; rec.maxAlternatives = 1; /* Réglages : français, résultats en direct */
    base = champ.value; if (base && !/\s$/.test(base)) base += " "; finals = ""; erreurMicro = false; /* Conserve le texte déjà saisi */
    rec.onstart = () => { S.ecoute = true; majMicro(); }; /* L'écoute commence */
    rec.onresult = (e) => { /* Du texte est reconnu */
      let provisoire = ""; /* Texte encore provisoire */
      for (let i = e.resultIndex; i < e.results.length; i++) { const t = e.results[i][0].transcript; if (e.results[i].isFinal) finals += t.trim() + " "; else provisoire += t; } /* Sépare final et provisoire */
      champ.value = (base + finals + provisoire).replace(/^\s+/, ""); ajusterChamp(); /* Écrit dans le champ existant */
    }; /* Fin de onresult */
    rec.onerror = (e) => { /* Une erreur survient */
      if (e.error === "aborted") return; /* Arrêt volontaire : pas d'erreur */
      erreurMicro = true; /* Note l'erreur */
      const msgs = { /* Messages explicites par type d'erreur */
        "not-allowed": "Accès au micro refusé. Autorisez le micro via l'icône de cadenas à gauche de l'adresse du navigateur, puis réessayez.", /* Permission refusée */
        "service-not-allowed": "Le navigateur bloque la dictée vocale. Autorisez le micro dans ses réglages, puis réessayez.", /* Service bloqué */
        "no-speech": "Aucune voix détectée. Rapprochez-vous du micro et réessayez.", /* Silence */
        "audio-capture": "Aucun micro détecté sur cet appareil.", /* Pas de micro */
        "network": "La dictée vocale nécessite une connexion Internet. Vous pouvez écrire votre message.", /* Réseau */
      }; /* Fin des messages */
      montrerErreur(msgs[e.error] || "La dictée a rencontré un problème (" + e.error + ")."); /* Affiche l'erreur */
    }; /* Fin de onerror */
    rec.onend = () => { /* L'écoute se termine */
      S.ecoute = false; majMicro(); /* Met à jour l'interface */
      if (finals.trim() && !erreurMicro) { /* Du texte a été dicté */
        toast("Dictée terminée : relisez, modifiez puis envoyez.", "ok"); /* Retour visuel */
        composer.classList.remove("flash"); void composer.offsetWidth; composer.classList.add("flash"); /* Animation de fin */
      } /* Fin du retour visuel */
      champ.focus(); const n = champ.value.length; try { champ.setSelectionRange(n, n); } catch (e) {} /* Place le curseur à la fin */
    }; /* Fin de onend */
    try { rec.start(); } catch (e) { montrerErreur("Impossible de démarrer la dictée. Réessayez dans un instant."); } /* Lance l'écoute */
  } /* Fin de demarrerMicro */
  function arreterMicro() { try { if (rec) rec.stop(); } catch (e) {} } /* Arrête l'écoute (le texte reconnu est conservé) */
  btnMicro.addEventListener("click", () => { S.ecoute ? arreterMicro() : demarrerMicro(); }); /* Bascule écoute, arrêt */
  $("#btn-arret").addEventListener("click", arreterMicro); /* Bouton « Arrêter » */

  /* ===== Lecture vocale des réponses (synthèse vocale du navigateur, locale) ===== */
  function parler(texte) { /* Lit un texte à voix haute */
    if (!("speechSynthesis" in window) || !texte) return; /* Non disponible */
    window.speechSynthesis.cancel(); /* Interrompt toute lecture */
    const voix = window.speechSynthesis.getVoices().find((v) => v.lang && v.lang.toLowerCase().startsWith("fr")); /* Voix française */
    texte.split(/(?<=[.!?])\s+/).filter(Boolean).forEach((morceau) => { /* Phrase par phrase (évite les coupures) */
      const u = new SpeechSynthesisUtterance(morceau); u.lang = "fr-FR"; if (voix) u.voice = voix; /* Réglages */
      window.speechSynthesis.speak(u); /* Lit la phrase */
    }); /* Fin des phrases */
  } /* Fin de parler */
  function majVoix() { /* Reflète l'état de la lecture vocale */
    $("#btn-voix").setAttribute("aria-pressed", String(S.tts)); /* Accessibilité */
    $("#voix-use").setAttribute("href", S.tts ? "#i-volume" : "#i-volume-off"); /* Icône */
  } /* Fin de majVoix */
  try { S.tts = localStorage.getItem("tts") === "1"; } catch (e) {} /* Lit la préférence */
  majVoix(); /* Applique */
  $("#btn-voix").addEventListener("click", () => { /* Bascule la lecture vocale */
    S.tts = !S.tts; majVoix(); /* Inverse l'état */
    try { localStorage.setItem("tts", S.tts ? "1" : "0"); } catch (e) {} /* Mémorise */
    if (S.tts) { parler("Lecture vocale activée."); toast("Lecture vocale activée", "ok"); } else { try { window.speechSynthesis.cancel(); } catch (e) {} toast("Lecture vocale désactivée", "info"); } /* Retour utilisateur */
  }); /* Fin du clic */

  /* ===== Menu des cas de démonstration ===== */
  function majMenuDemos(demos) { /* Remplit le menu une seule fois */
    const cle = JSON.stringify(demos); if (cle === S.cache.demos) return; S.cache.demos = cle; /* Évite de reconstruire inutilement */
    const menu = $("#menu-demo"); menu.innerHTML = '<div class="menu-titre">Cas de démonstration (ouverts dans une nouvelle conversation)</div>'; /* Titre du menu */
    demos.forEach((d) => { /* Une entrée par cas */
      const b = document.createElement("button"); b.type = "button"; b.setAttribute("role", "menuitem"); /* Entrée */
      b.innerHTML = '<span class="menu-txt"><strong></strong><span></span></span>'; b.querySelector("strong").textContent = d.id + " · " + d.titre; b.querySelector(".menu-txt span").textContent = d.desc; /* Textes insérés sans HTML */
      b.addEventListener("click", () => { fermerMenus(); lancerDemo(d.id); }); /* Charge le cas */
      menu.appendChild(b); /* Ajoute l'entrée */
    }); /* Fin des entrées */
  } /* Fin de majMenuDemos */
  function lancerDemo(id) { aller("chat"); envoyerEvenement({ type: "demo", id: id }, null); toast("Scénario " + id + " ouvert dans une nouvelle conversation", "ok"); } /* Lance un cas de démonstration */

  /* ===== Copie dans le presse-papiers ===== */
  async function copier(texte, message) { /* Copie un texte et prévient l'utilisateur */
    try { await navigator.clipboard.writeText(texte); } /* API moderne */
    catch (e) { const t = document.createElement("textarea"); t.value = texte; document.body.appendChild(t); t.select(); try { document.execCommand("copy"); } catch (x) {} t.remove(); } /* Repli pour les contextes restreints */
    toast(message, "ok"); /* Confirmation */
  } /* Fin de copier */

  /* ===== Filtres : base de connaissances et tests ===== */
  function filtrerKb(q) { /* Filtre les lignes de la base de connaissances */
    const n = normaliser(q.trim()); let vus = 0, total = 0; /* Requête normalisée et compteurs */
    $$('#kb [data-role="kb-lignes"]').forEach((corps) => { /* Pour chaque tableau */
      let visibles = 0; /* Lignes visibles de ce tableau */
      $$("tr", corps).forEach((tr) => { if (tr._n === undefined) tr._n = normaliser(tr.textContent); const ok = !n || tr._n.includes(n); tr.hidden = !ok; total++; if (ok) { vus++; visibles++; } }); /* Masque ou montre chaque ligne */
      const zone = corps.closest(".tbl-zone"); zone.hidden = visibles === 0; /* Masque un tableau sans résultat */
      if (zone.previousElementSibling && zone.previousElementSibling.tagName === "H2") zone.previousElementSibling.hidden = visibles === 0; /* Et son titre */
    }); /* Fin des tableaux */
    const vide = $('#kb [data-role="kb-vide"]'), compte = $('#kb [data-role="kb-compte"]'); /* Éléments d'état */
    if (vide) vide.hidden = vus > 0; /* État « aucun résultat » */
    if (compte) compte.textContent = n ? vus + (vus > 1 ? " résultats" : " résultat") + " sur " + total : total + " entrées"; /* Compteur */
  } /* Fin de filtrerKb */
  document.addEventListener("input", (e) => { if (e.target.matches('[data-role="kb-filtre"]')) filtrerKb(e.target.value); }); /* Recherche en direct */

  /* ===== Guide : suivi de lecture du sommaire ===== */
  $("#guide").addEventListener("scroll", () => { /* Met en avant la section lue */
    const secs = $$('#guide section[id^="guide-"]'); if (!secs.length) return; /* Rien à suivre */
    const haut = $("#guide").getBoundingClientRect().top + 90; /* Ligne de lecture */
    let actif = secs[0].id; secs.forEach((s) => { if (s.getBoundingClientRect().top <= haut) actif = s.id; }); /* Dernière section passée */
    $$("#guide .toc-lien").forEach((b) => b.classList.toggle("actif", b.dataset.scroll === actif)); /* Marque le lien */
  }); /* Fin du suivi */

  /* ===== Actions déléguées (contenu généré par Python) ===== */
  document.addEventListener("click", (e) => { /* Un seul écouteur pour tous les boutons générés */
    const t = e.target; /* Élément cliqué */
    const go = t.closest("[data-goto]"); if (go) { aller(go.dataset.goto); return; } /* Aller à une page */
    if (t.closest('[data-action="demarrer"]')) { aller("chat"); return; } /* Commencer une évaluation */
    const dm = t.closest("[data-demo]"); if (dm) { lancerDemo(dm.dataset.demo); return; } /* Lancer un scénario */
    const ex = t.closest("[data-exemple]"); if (ex) { preremplir(ex.dataset.exemple); toast("Phrase placée dans le champ : modifiez-la ou envoyez-la.", "info"); return; } /* Essayer une phrase */
    const sc = t.closest("[data-scroll]"); if (sc) { const cible = document.getElementById(sc.dataset.scroll); if (cible) cible.scrollIntoView({ behavior: "smooth", block: "start" }); return; } /* Sommaire du guide */
    const cm = t.closest('[data-action="copier-msg"]'); if (cm) { const c = cm.closest(".corps").cloneNode(true); c.querySelector(".msg-actions").remove(); copier(c.textContent.trim(), "Message copié"); return; } /* Copier un message */
    const lm = t.closest('[data-action="lire-msg"]'); if (lm) { const c = lm.closest(".corps").cloneNode(true); c.querySelector(".msg-actions").remove(); parler(c.textContent.trim()); return; } /* Écouter un message */
    const cs = t.closest('[data-action="copier-synthese"]'); if (cs) { /* Copier la synthèse d'orientation */
      const lignes = $$(".carte", cs.closest(".synthese")).map((c) => { const h = c.querySelector("h3"); const p = c.querySelector("p"); return (h ? h.textContent + " : " : "") + (p ? p.textContent : ""); }); /* Titre et texte de chaque carte */
      copier("Synthèse d'orientation (outil pédagogique, ni diagnostic ni probabilité de grossesse)\n\n" + lignes.join("\n\n"), "Synthèse copiée"); return; /* Copie */
    } /* Fin de la copie */
    const ft = t.closest("[data-filtre-tests]"); if (ft) { /* Filtre des tests */
      $$("[data-filtre-tests]").forEach((b) => b.setAttribute("aria-pressed", String(b === ft))); /* Bouton actif */
      $$('[data-role="tests-lignes"] tr').forEach((tr) => { tr.hidden = ft.dataset.filtreTests === "obl" && tr.dataset.obl === "0"; }); return; /* Filtre les lignes */
    } /* Fin du filtre */
    if (t.closest('[data-action="export-kb"]') && S.etat) { /* Export de la base de règles */
      const url = URL.createObjectURL(new Blob([S.etat.kb_json], { type: "application/json" })); /* Fichier en mémoire */
      const a = document.createElement("a"); a.href = url; a.download = "base_de_regles.json"; document.body.appendChild(a); a.click(); a.remove(); /* Déclenche le téléchargement */
      setTimeout(() => URL.revokeObjectURL(url), 1000); toast("Base de règles exportée", "ok"); /* Libère et informe */
    } /* Fin de l'export */
  }); /* Fin des actions déléguées */
  document.addEventListener("change", (e) => { /* Sélecteur du chaînage arrière */
    if (e.target.matches('select[data-role="but"]')) { /* Le sélecteur de but a changé */
      const zone = e.target.closest(".acc-corps"); /* Section qui le contient */
      $$(".but-bloc", zone).forEach((b) => { b.hidden = b.dataset.but !== e.target.value; }); /* N'affiche que le but choisi */
    } /* Fin du test du sélecteur */
  }); /* Fin de la gestion du changement */
  $("#btn-tests").addEventListener("click", () => { /* Lance les tests avec un squelette de chargement */
    if (S.testsEnCours) return; S.testsEnCours = true; $("#btn-tests").disabled = true; S.cache.tests = null; /* Verrouille le bouton */
    $("#tests-resultat").innerHTML = '<div class="squelette" aria-busy="true"></div><div class="squelette" aria-busy="true"></div>'; /* Squelettes */
    envoyerEvenement({ type: "tests" }, null); /* Demande l'exécution */
  }); /* Fin des tests */

  /* ===== Clavier ===== */
  document.addEventListener("keydown", (e) => { /* Raccourcis globaux */
    if (e.key === "Escape") { if (S.ecoute) arreterMicro(); fermerMenus(); ouvrirLateral(false); } /* Échap : arrête la dictée, ferme menus et tiroir */
    const frappe = /^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName) || e.target.isContentEditable; /* Est-on déjà dans un champ ? */
    if (e.key === "/" && !frappe && !e.ctrlKey && !e.metaKey && !e.altKey) { e.preventDefault(); aller("chat"); champ.focus(); } /* « / » : va écrire */
  }); /* Fin du clavier */

  /* ===== Démarrage : écoute des états envoyés par Streamlit ===== */
  $("#btn-recharger").addEventListener("click", () => { try { window.parent.location.reload(); } catch (e) { window.location.reload(); } }); /* Recharge la page */
  S.delaiChargement = setTimeout(() => { if (!S.premier) { $("#chargement-txt").hidden = true; $("#chargement-erreur").hidden = false; } }, 15000); /* Erreur si rien n'arrive en 15 s */
  window.addEventListener("resize", () => Streamlit.hauteur(window.parent.innerHeight || 800)); /* Suit la taille de la fenêtre */
  window.addEventListener("message", (ev) => { /* Messages du parent */
    const d = ev.data; /* Données reçues */
    if (!d || d.type !== "streamlit:render") return; /* Seuls les rendus nous intéressent */
    const etat = d.args && d.args.etat; /* État fourni par Python */
    if (etat) recevoir(etat); /* Met à jour l'interface */
  }); /* Fin de l'écoute */
  ajusterChamp(); majMicro(); majAide("accueil"); /* États initiaux */
  Streamlit.pret(); /* Annonce que le composant est prêt */
})(); /* Fin de la fonction isolée */
