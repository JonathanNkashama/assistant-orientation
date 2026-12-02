# -*- coding: utf-8 -*-  # Encodage du fichier : UTF-8 pour les accents
"""
Pont entre Python et le composant d'interface.

Ce module ne dépend pas de Streamlit : il construit l'état envoyé au composant et applique
les événements reçus. Il est donc testable seul (voir test_pont.py) et réutilisable.
La « session » est un dictionnaire (st.session_state dans l'application).

Historique des conversations : il vit UNIQUEMENT dans la session (mémoire du serveur).
Rien n'est écrit sur disque ; fermer l'onglet efface tout (exigence de confidentialité du sujet).
"""  # Fin de la description du module
from __future__ import annotations  # Autorise les annotations de types modernes

import assistant as a  # Assistant conversationnel (dialogue et compréhension)
import rendu as r  # Génération du HTML de l'interface
import scenarios as sc  # Scénarios de démonstration et de test

MAX_CONVERSATIONS = 30  # Nombre maximal de conversations gardées en mémoire (les plus anciennes sont écartées)
SUGGESTIONS = ["Le préservatif s'est déchiré hier soir", "Rapport sans protection ce matin", "Mes règles ont du retard",  # Suggestions d'accueil (1/2)
               "J'ai fait un test positif", "Je préfère répondre aux questions"]  # Suggestions d'accueil (2/2)


# --------------------------------------------------------------------------- #
# Historique des conversations (en mémoire de session uniquement)  # Gestion multi-conversations
# --------------------------------------------------------------------------- #
def _nouvelle(sess) -> a.Dialogue:  # Crée une conversation vierge et la rend courante
    sess["conv_seq"] = sess.get("conv_seq", 0) + 1  # Compteur d'identifiants croissant
    conv = {"id": sess["conv_seq"], "dlg": a.Dialogue()}  # Nouvelle conversation identifiée
    sess.setdefault("convs", []).append(conv)  # Ajoute à la liste de la session
    sess["conv_id"] = conv["id"]  # Elle devient la conversation courante
    convs = sess["convs"]  # Liste en cours
    while len(convs) > MAX_CONVERSATIONS:  # Trop de conversations gardées
        convs.pop(next(i for i, c in enumerate(convs) if c["id"] != sess["conv_id"]))  # Écarte la plus ancienne (jamais la courante)
    return conv["dlg"]  # Dialogue prêt à l'emploi


def _adopter(dlg: a.Dialogue, sess) -> None:  # Enregistre un dialogue fourni de l'extérieur si la session est vide
    if not sess.get("convs"):  # Session sans historique (cas des tests ou d'un appel direct)
        sess["conv_seq"], sess["convs"], sess["conv_id"] = 1, [{"id": 1, "dlg": dlg}], 1  # Le dialogue devient la conversation n°1


def dialogue_courant(sess) -> a.Dialogue:  # Renvoie la conversation courante (en crée une au besoin)
    convs = sess.get("convs")  # Liste des conversations
    if not convs: return _nouvelle(sess)  # Première visite : conversation vierge
    courante = next((c for c in convs if c["id"] == sess.get("conv_id")), convs[-1])  # Conversation courante ou la plus récente
    sess["conv_id"] = courante["id"]  # Corrige l'identifiant si nécessaire
    return courante["dlg"]  # Dialogue courant


def historique(sess) -> list:  # Décrit la liste des conversations pour la barre latérale
    out = []  # Éléments à afficher
    for c in reversed(sess.get("convs", [])):  # Plus récente d'abord
        d = c["dlg"]  # Dialogue concerné
        if not d.contenu() and c["id"] != sess.get("conv_id"): continue  # Les conversations vides non courantes sont masquées
        niveau = d.res.recos[0]["niveau"] if d.res is not None and not d.res.bloque and d.res.recos else None  # Niveau d'orientation du dernier résultat
        out.append({"id": c["id"], "titre": d.titre(), "n": sum(1 for x in d.messages if x["role"] == "user"),  # Identité, titre, nombre de messages
                    "niveau": niveau, "courante": c["id"] == sess.get("conv_id")})  # Niveau et indicateur de conversation courante
    return out  # Liste prête à sérialiser


# --------------------------------------------------------------------------- #
# État envoyé à l'interface  # Tout ce que le composant affiche
# --------------------------------------------------------------------------- #
def reponses_courantes(dlg: a.Dialogue) -> dict:  # Décrit la barre de réponses rapides à afficher
    if len(dlg.messages) == 1:  # Conversation vierge : on propose des suggestions
        return {"mode": "suggestions", "options": SUGGESTIONS}  # Suggestions d'accueil
    ch = dlg.chips()  # Réponses rapides de la question en cours
    if ch == "multi":  # Question sur les symptômes
        return {"mode": "multi", "options": [l for l, _ in a.SYMP_OPTIONS]}  # Choix multiple
    if ch:  # Question à boutons
        return {"mode": "choix", "options": [l for l, _ in ch]}  # Choix unique
    return {"mode": "aucun", "options": []}  # Pas de boutons


def construire_etat(dlg: a.Dialogue, sess) -> dict:  # Assemble l'état complet envoyé au composant
    dernier = max((i for i, x in enumerate(dlg.messages) if x["kind"] == "resultat"), default=-1)  # Indice du dernier résultat
    cache = sess.setdefault("cache_html", {})  # Cache des HTML lourds (graphe, preuves)
    messages = []  # Messages prêts à afficher
    for i, msg in enumerate(dlg.messages):  # Pour chaque message
        if msg["kind"] == "resultat":  # Message de résultat
            cle = (id(msg["res"]), i == dernier)  # Clé de cache : objet et mode (complet ou compact)
            if cle not in cache:  # Pas encore calculé
                cache[cle] = (msg["res"], r.html_resultat(msg["res"], complet=(i == dernier)))  # Calcule et garde une référence
            html_msg = cache[cle][1]  # HTML du résultat
        else:  # Message simple
            html_msg = r.message_html(msg)  # HTML du message
        messages.append({"role": msg["role"], "kind": msg["kind"], "html": html_msg})  # Message sérialisable
    pct = 1.0 if dlg.phase == "resultat" else a.progression(dlg.saisie) if dlg.phase == "questions" else 0.0  # Progression 0 à 1
    a_lire = ""  # Texte à lire à voix haute
    for msg in reversed(dlg.messages):  # Remonte depuis le dernier message
        if msg["role"] == "user": break  # S'arrête au dernier message utilisateur
        a_lire = msg["parle"] + " " + a_lire  # Ajoute les réponses de l'assistant
    cid = sess.get("conv_id", 0)  # Identifiant de la conversation courante
    demos = [{"id": s["id"], "titre": s["titre"], "desc": s["desc"], "obligatoire": s["obligatoire"]}  # Cas de démonstration (1/2)
             for s in sc.SCENARIOS if not s["erreur_attendue"]]  # Cas de démonstration (2/2)
    return {"epoch": f"{cid}-{dlg.epoch}", "ack": sess.get("evt_id"), "messages": messages,  # Conversation (épochée par conversation) et accusé
            "reponses": reponses_courantes(dlg), "progression": pct, "phase": dlg.phase,  # Réponses rapides, progression, phase
            "a_lire": a_lire.strip(), "nonce": f"{cid}-{dlg.epoch}-{len(dlg.messages)}",  # Lecture vocale et identifiant de nouveauté
            "historique": historique(sess), "conv": cid,  # Conversations précédentes et conversation courante
            "demos": demos,  # Cas de démonstration
            "accueil": r.html_accueil(), "guide": r.html_guide(),  # Pages Accueil et Guide d'utilisation
            "kb": r.html_kb(), "kb_json": r.kb_json(), "apropos": r.html_apropos(),  # Pages secondaires
            "tests": sess.get("tests_html")}  # Résultats de tests (ou None)


# --------------------------------------------------------------------------- #
# Événements venus de l'interface  # Actions de l'utilisateur
# --------------------------------------------------------------------------- #
def traiter_evenement(dlg: a.Dialogue, evt: dict, sess) -> None:  # Applique un événement venu du composant
    _adopter(dlg, sess)  # Garantit que le dialogue fourni figure dans la session
    t = evt.get("type")  # Type de l'événement
    if t == "message": dlg.recevoir(evt.get("texte", ""))  # Message écrit (ou dicté puis envoyé), ou suggestion
    elif t == "chip": dlg.repondre(evt.get("label", ""))  # Réponse par bouton
    elif t == "symptomes": dlg.repondre_symptomes(evt.get("labels", []))  # Réponse multiple sur les symptômes
    elif t == "demo":  # Cas de démonstration
        scn = next((s for s in sc.SCENARIOS if s["id"] == evt.get("id")), None)  # Retrouve le scénario
        if scn:  # Scénario trouvé
            cible = _nouvelle(sess) if dlg.contenu() else dlg  # Ne jamais écraser une conversation en cours : on en ouvre une nouvelle
            cible.charger_saisie(sc.vers_saisie(scn, cible.today), f"{scn['id']} · {scn['titre']}")  # Charge et analyse
    elif t == "nouvelle":  # Nouvelle conversation : l'actuelle reste dans l'historique
        if dlg.contenu(): _nouvelle(sess)  # Crée la nouvelle seulement si l'actuelle contient quelque chose
    elif t == "ouvrir":  # Rouvre une conversation précédente
        if any(c["id"] == evt.get("conv") for c in sess["convs"]): sess["conv_id"] = evt["conv"]  # Change de conversation courante
    elif t == "supprimer":  # Supprime une conversation
        sess["convs"] = [c for c in sess["convs"] if c["id"] != evt.get("conv")]  # Retire la conversation demandée
        if not any(c["id"] == sess.get("conv_id") for c in sess["convs"]):  # La courante a disparu
            if sess["convs"]: sess["conv_id"] = sess["convs"][-1]["id"]  # Bascule sur la plus récente restante
            else: _nouvelle(sess)  # Ou repart d'une conversation vierge
    elif t == "tout_effacer":  # Efface tout l'historique
        sess["convs"] = []  # Vide la liste
        sess.pop("cache_html", None)  # Libère aussi le cache de rendu
        _nouvelle(sess)  # Repart d'une conversation vierge
    elif t == "reset": dlg.reset()  # Réinitialise la conversation courante (compatibilité)
    elif t == "tests": sess["tests_html"] = r.html_tests(sc.executer_tests())  # Exécute les tests et garde le HTML
