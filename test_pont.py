# -*- coding: utf-8 -*-  # Encodage du fichier : UTF-8 pour les accents
"""Tests du pont Python / interface : `python test_pont.py`."""  # Mode d'emploi
import html as _html  # Pour comparer le texte affiché (apostrophes échappées)
import re  # Détection d'emojis

import assistant as a  # Assistant conversationnel
import pont  # Pont vers le composant
import rendu  # Pages HTML générées

EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF\u2B50\u2705\u274C\u26A0]")  # Motif d'emojis courants


def test_etat_initial_sans_emoji():  # L'état initial est complet et sans emoji
    sess = {}  # Session vide
    dlg = pont.dialogue_courant(sess)  # Conversation courante (créée à la demande)
    etat = pont.construire_etat(dlg, sess)  # État envoyé à l'interface
    assert etat["reponses"]["mode"] == "suggestions" and len(etat["messages"]) == 1  # Suggestions d'accueil
    assert not EMOJI.search(str(etat))  # Aucun emoji dans tout l'état (HTML compris)
    assert etat["accueil"] and etat["guide"] and etat["kb"] and etat["apropos"]  # Toutes les pages sont fournies


def test_evenements():  # Les événements pilotent la conversation
    sess = {}  # Session vide
    dlg = pont.dialogue_courant(sess)  # Conversation courante
    pont.traiter_evenement(dlg, {"type": "message", "texte": "hier on a fait l'amour sans capote"}, sess)  # Message libre
    assert dlg.saisie["rapport_non_protege"] == "OUI"  # Fait compris
    pont.traiter_evenement(dlg, {"type": "demo", "id": "S2"}, sess)  # Cas de démonstration : ouvre une NOUVELLE conversation
    dlg2 = pont.dialogue_courant(sess)  # Conversation courante après le cas
    assert dlg2 is not dlg and dlg.saisie["rapport_non_protege"] == "OUI"  # L'ancienne conversation n'est pas écrasée
    etat = pont.construire_etat(dlg2, sess)  # Nouvel état
    assert any(m["kind"] == "resultat" and "carte" in m["html"] for m in etat["messages"])  # Résultat affiché
    assert "svg" in etat["messages"][-2]["html"] and "details-zone" in etat["messages"][-2]["html"]  # Graphe et détails présents
    pont.traiter_evenement(dlg2, {"type": "tests"}, sess)  # Exécution des tests
    assert "21 sur 21" in pont.construire_etat(dlg2, sess)["tests"]  # Tous les tests passent
    pont.traiter_evenement(dlg2, {"type": "reset"}, sess)  # Réinitialisation de la conversation courante
    assert len(dlg2.messages) == 1 and dlg2.epoch > 1  # Conversation réinitialisée


def test_historique():  # Nouvelle conversation, réouverture, suppression, effacement
    sess = {}  # Session vide
    d1 = pont.dialogue_courant(sess)  # Première conversation
    pont.traiter_evenement(d1, {"type": "nouvelle"}, sess)  # Conversation vide : rien ne doit être créé
    assert len(sess["convs"]) == 1  # Pas de conversation vide en doublon
    pont.traiter_evenement(d1, {"type": "message", "texte": "mes règles ont du retard"}, sess)  # Contenu réel
    pont.traiter_evenement(d1, {"type": "nouvelle"}, sess)  # Nouvelle conversation
    d2 = pont.dialogue_courant(sess)  # Conversation courante
    assert d2 is not d1 and len(sess["convs"]) == 2  # Deux conversations
    h = pont.historique(sess)  # Liste de la barre latérale
    assert [x["courante"] for x in h] == [True, False] and h[1]["titre"].startswith("mes règles")  # Courante en tête, titre dérivé du message
    id1 = h[1]["id"]  # Identifiant de l'ancienne conversation
    epoque_avant = pont.construire_etat(d2, sess)["epoch"]  # Époque affichée avant la bascule
    pont.traiter_evenement(d2, {"type": "ouvrir", "conv": id1}, sess)  # Rouvre l'ancienne
    assert pont.dialogue_courant(sess) is d1  # Elle redevient courante
    assert pont.construire_etat(d1, sess)["epoch"] != epoque_avant  # L'interface sait qu'il faut tout redessiner
    pont.traiter_evenement(d1, {"type": "supprimer", "conv": id1}, sess)  # Supprime la courante
    assert pont.dialogue_courant(sess) is d2 and len(sess["convs"]) == 1  # Bascule sur la restante
    pont.traiter_evenement(d2, {"type": "tout_effacer"}, sess)  # Efface tout
    assert len(sess["convs"]) == 1 and not pont.dialogue_courant(sess).contenu()  # Repart d'une conversation vierge


def test_limite_historique():  # L'historique en mémoire reste borné
    sess = {}  # Session vide
    for i in range(pont.MAX_CONVERSATIONS + 5):  # Plus de conversations que la limite
        d = pont.dialogue_courant(sess)  # Conversation courante
        pont.traiter_evenement(d, {"type": "message", "texte": f"message {i}"}, sess)  # Lui donne du contenu
        pont.traiter_evenement(d, {"type": "nouvelle"}, sess)  # En ouvre une nouvelle
    assert len(sess["convs"]) <= pont.MAX_CONVERSATIONS  # Jamais au-delà de la limite


def test_html_echappe():  # Le texte de l'utilisateur est échappé (sécurité)
    sess = {}  # Session vide
    dlg = pont.dialogue_courant(sess)  # Conversation courante
    pont.traiter_evenement(dlg, {"type": "message", "texte": "<script>alert(1)</script>"}, sess)  # Message malveillant
    html = " ".join(m["html"] for m in pont.construire_etat(dlg, sess)["messages"])  # HTML produit
    assert "<script>" not in html  # Aucune balise script injectée


def test_pages_guide_et_accueil():  # Le guide et l'accueil contiennent leurs éléments essentiels
    g = rendu.html_guide()  # Page Guide d'utilisation
    assert "Guide d'utilisation" in _html.unescape(g) and g.count('data-scroll="guide-') == len(rendu.GUIDE_TOC)  # Titre et sommaire complet
    assert all(f'id="guide-{k}"' in g for k, _ in rendu.GUIDE_TOC)  # Chaque entrée du sommaire a sa section
    assert "data-exemple" in g and "Glossaire" in g  # Exemples cliquables et glossaire
    acc = rendu.html_accueil()  # Page d'accueil
    assert acc.count("data-demo=") == 6 and "data-action=\"demarrer\"" in acc  # Six scénarios obligatoires et bouton de démarrage
    assert not EMOJI.search(g + acc + rendu.html_kb() + rendu.html_apropos())  # Aucun emoji dans les pages


def test_synthese_alerte_et_echelle():  # Les urgences sont visibles et la jauge est accessible
    sess = {}  # Session vide
    dlg = pont.dialogue_courant(sess)  # Conversation courante
    pont.traiter_evenement(dlg, {"type": "demo", "id": "S12"}, sess)  # Test positif avec douleurs : urgence
    html = pont.construire_etat(pont.dialogue_courant(sess), sess)["messages"][-2]["html"]  # Résultat
    assert 'role="alert"' in html and "badge-urgence" in html and "5 sur 5" in html  # Alerte annoncée, niveau maximal
    assert "ni un diagnostic" in html  # Rappel non diagnostique présent


if __name__ == "__main__":  # Exécution directe en ligne de commande
    for nom, f in list(globals().items()):  # Parcourt les objets du module
        if nom.startswith("test_"):  # Garde les tests
            f(); print("OK", nom)  # Exécute et affiche
