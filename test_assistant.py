# -*- coding: utf-8 -*-  # Encodage du fichier : UTF-8 pour les accents
"""Tests de la compréhension du langage et du dialogue : `python test_assistant.py`."""  # Mode d'emploi
from datetime import date, timedelta  # Dates et durées

import assistant as a  # Assistant conversationnel
import moteur as m  # Moteur du système expert

T = date(2026, 11, 25)  # Date fixe de référence (un mercredi)
d = lambda j: T - timedelta(days=j)  # Date correspondant à « il y a j jours »
OUI, NON = m.OUI, m.NON  # Abréviations des réponses

CAS = [  # Phrases de test et faits attendus
    ("sans capote ce matin", {"rapport_a_risque": OUI, "rapport_non_protege": OUI, "date_rapport": d(0)}),  # Cas 1
    ("la capote a craqué avant-hier", {"preservatif_dechire": OUI, "rapport_non_protege": NON, "date_rapport": d(2)}),  # Cas 2
    ("j'ai oublié ma pilule et on a fait l'amour il y a trois jours", {"oubli_contraception": OUI, "rapport_a_risque": OUI, "date_rapport": d(3)}),  # Cas 3
    ("j'ai pris la pilule du lendemain mais j'ai vomi", {"ce_utilisee": OUI, "vomissement_apres_ce": OUI}),  # Cas 4
    ("mes règles n'ont pas commencé, cycle irrégulier", {"retard_regles": OUI, "cycle_regulier": NON}),  # Cas 5
    ("test négatif il y a 2 jours", {"test_statut": "NEGATIF", "date_test": d(2)}),  # Cas 6
    ("j'ai des saignements abondants", {"saignements_abondants": True}),  # Cas 7
    ("pas de rapport", {"rapport_a_risque": NON}),  # Cas 8
    ("mes règles ont 5 jours de retard", {"retard_regles": OUI}),  # Cas 9
    ("hier soir le préservatif s'est déchiré", {"preservatif_dechire": OUI, "date_rapport": d(1)}),  # Cas 10
    ("je n'ai pas fait de test", {"test_statut": "AUCUN"}),  # Cas 11
    ("Mes règles ne sont pas en retard", {"retard_regles": NON}),  # Cas 12
]  # Fin des cas


def test_extraction():  # Vérifie l'extraction de faits
    for texte, attendu in CAS:  # Pour chaque phrase
        out = a.extraire(texte, T)  # Extrait les faits
        for k, v in attendu.items():  # Pour chaque fait attendu
            assert out.get(k) == v, (texte, k, out.get(k), v)  # Doit correspondre
    assert "date_regles" not in a.extraire("mes règles ont 5 jours de retard", T)  # « 5 jours de retard » n'est pas une date
    assert a.parse_delai("dimanche", T) == (True, 3)        # le 25/11/2026 est un mercredi  # Dernier dimanche = 3 jours
    assert a.parse_tri("je ne sais pas") == m.INCONNU and a.parse_tri("oui bien sûr") == OUI and a.parse_tri("non") == NON  # Réponses oui/non


def test_conversation_texte():  # Vérifie une conversation écrite complète
    dlg = a.Dialogue(T)  # Nouvelle conversation
    dlg.recevoir("Bonjour, hier soir le préservatif s'est déchiré et mes règles ont du retard. Je n'ai pas fait de test.")  # Premier message libre
    s = dlg.saisie  # Faits compris
    assert s["rapport_a_risque"] == OUI and s["date_rapport"] == d(1) and s["preservatif_dechire"] == OUI and s["retard_regles"] == OUI  # Faits attendus
    assert dlg.question["cle"] == "ce_utilisee"              # les autres incidents ne sont pas redemandés  # Prochaine question
    for reponse in ["non", "oui", "il y a 4 semaines", "non"]:  # Réponses successives
        dlg.recevoir(reponse)  # Envoie la réponse
    assert dlg.phase == "resultat" and not dlg.res.bloque  # Le résultat est produit
    der = dlg.res.derives()  # Faits déduits
    assert {"orientation_rapide", "exposition_potentielle", "test_a_realiser"} <= der  # Conclusions attendues


def test_alerte_et_correction():  # Vérifie l'alerte et la robustesse
    dlg = a.Dialogue(T)  # Nouvelle conversation
    dlg.recevoir("j'ai des saignements abondants")  # Signe d'alerte
    assert any(msg["kind"] == "alerte" for msg in dlg.messages)  # Une alerte est affichée
    dlg.recevoir("je ne comprends rien aux boutons zzz")     # texte incompréhensible : pas d'avancée silencieuse  # Message incompréhensible
    assert dlg.phase in ("questions", "accueil")  # Le dialogue n'a pas sauté d'étape


def test_boutons_et_symptomes():  # Vérifie les réponses par boutons
    dlg = a.Dialogue(T)  # Nouvelle conversation
    dlg.recevoir("question")  # Demande le mode questions
    dlg.repondre("Oui"); dlg.repondre("Hier"); dlg.repondre("Oui")      # rapport, date, sans protection  # Trois premières réponses
    for _ in range(2):  # Deux questions suivantes
        if dlg.question["cle"] in ("ce_utilisee", "retard_regles"): dlg.repondre("Non")  # Répond « non »
    while dlg.question and dlg.question["type"] != "symptomes":  # Jusqu'aux symptômes
        ch = dlg.chips()  # Boutons disponibles
        dlg.repondre("Aucun test" if dlg.question["cle"] == "test_statut" else ch[1][0] if dlg.question["type"] == "tri" else ch[-1][0])  # Choisit une réponse
    dlg.repondre_symptomes([])  # Aucun symptôme
    assert dlg.phase == "resultat" and "exposition_potentielle" in dlg.res.derives()  # Résultat attendu


def test_correction_apres_resultat():  # Vérifie la correction après le résultat
    dlg = a.Dialogue(T)  # Nouvelle conversation
    dlg.recevoir("hier on a fait l'amour sans capote")  # Premier message
    for r in ["non", "non", "je ne sais pas", "aucun test", "non"]: dlg.recevoir(r)  # Réponses jusqu'au résultat
    assert dlg.phase == "resultat" and "orientation_rapide" in dlg.res.derives()  # Orientation rapide au départ
    dlg.recevoir("en fait c'était il y a 10 jours")  # Correction de la date
    assert dlg.saisie["date_rapport"] == d(10) and "orientation_rapide" not in dlg.res.derives()  # L'orientation rapide disparaît


if __name__ == "__main__":  # Exécution directe en ligne de commande
    for nom, f in list(globals().items()):  # Parcourt les objets du module
        if nom.startswith("test_"):  # Garde les tests
            f(); print("OK", nom)  # Exécute et affiche
