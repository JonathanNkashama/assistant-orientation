# -*- coding: utf-8 -*-  # Encodage du fichier : UTF-8 pour les accents
"""
Scénarios de validation du système expert.
Source unique pour les tests automatiques ET les cas de démonstration de l'interface.
Les dates sont exprimées en « il y a N jours » (None = date inconnue).
"""  # Fin de la description du module
from __future__ import annotations  # Autorise les annotations de types modernes

from datetime import date, timedelta  # Dates et durées

import moteur as m  # Moteur du système expert

AUJOURDHUI = date(2026, 11, 25)  # date fixe : tests reproductibles  # Date de référence des tests
O, N, I = m.OUI, m.NON, m.INCONNU  # Abréviations : oui, non, inconnu
SANS_INCIDENT = dict(preservatif_dechire=N, preservatif_glisse=N, oubli_contraception=N, vomissement_pilule=N)  # Aucun incident déclaré


def _s(id_, titre, desc, saisie, attendu=(), interdits=(), obligatoire=False, erreur=False):  # Fabrique un scénario
    return dict(id=id_, titre=titre, desc=desc, saisie=saisie, attendu=list(attendu),  # Identité et données du scénario
                interdits=list(interdits), obligatoire=obligatoire, erreur_attendue=erreur)  # Conclusions interdites et drapeaux


SCENARIOS = [  # Liste de tous les scénarios
    # ---- 6 scénarios obligatoires du cahier des charges ----  # Scénarios imposés
    _s("S1", "Protection correcte, sans incident", "Rapport protégé il y a 10 jours, aucun incident, pas de retard.",  # S1 : identité
       dict(rapport_a_risque=O, rapport_il_y_a=10, rapport_non_protege=N, **SANS_INCIDENT, retard_regles=N, test_statut="AUCUN"),  # S1 : données
       ["aucune_exposition_identifiee"], ["exposition_potentielle", "orientation_rapide", "informations_insuffisantes"], True),  # S1 : attendus et interdits
    _s("S2", "Rupture du préservatif", "Préservatif déchiré il y a 2 jours.",  # S2 : identité
       dict(rapport_a_risque=O, rapport_il_y_a=2, rapport_non_protege=N, **{**SANS_INCIDENT, "preservatif_dechire": O}, retard_regles=N, test_statut="AUCUN"),  # S2 : données
       ["incident_contraceptif", "evaluation_risque_necessaire", "exposition_potentielle", "orientation_rapide", "risque_ist", "pep_a_evoquer"],  # S2 : attendus
       ["aucune_exposition_identifiee"], True),  # S2 : interdits
    _s("S3", "Rapport non protégé récent", "Rapport sans aucune protection il y a 1 jour.",  # S3 : identité
       dict(rapport_a_risque=O, rapport_il_y_a=1, rapport_non_protege=O, retard_regles=N, test_statut="AUCUN"),  # S3 : données
       ["exposition_potentielle", "orientation_rapide", "pep_a_evoquer"], ["aucune_exposition_identifiee"], True),  # S3 : attendus et interdits
    _s("S4", "Retard des règles sans test", "Rapport non protégé il y a 30 jours, règles en retard, aucun test.",  # S4 : identité
       dict(rapport_a_risque=O, rapport_il_y_a=30, rapport_non_protege=O, retard_regles=O, cycle_regulier=O, test_statut="AUCUN"),  # S4 : données
       ["test_a_realiser", "exposition_potentielle"], ["orientation_rapide", "pep_a_evoquer"], True),  # S4 : attendus et interdits
    _s("S5", "Test de grossesse positif", "Test positif réalisé hier, règles en retard.",  # S5 : identité
       dict(rapport_a_risque=O, rapport_il_y_a=25, rapport_non_protege=O, retard_regles=O, test_statut="POSITIF", test_il_y_a=1),  # S5 : données
       ["consultation_medicale"], ["test_a_realiser", "aucune_exposition_identifiee"], True),  # S5 : attendus et interdits
    _s("S6", "Informations insuffisantes", "Date du rapport inconnue, contraception inconnue.",  # S6 : identité
       dict(rapport_a_risque=O, rapport_il_y_a=None, rapport_non_protege=I, retard_regles=I, test_statut=I),  # S6 : données
       ["informations_insuffisantes"],  # S6 : attendus
       ["aucune_exposition_identifiee", "exposition_potentielle", "orientation_rapide", "test_a_realiser"], True),  # S6 : interdits
    # ---- cas supplémentaires ----  # Scénarios ajoutés
    _s("S7", "Rupture ancienne (plus de 5 jours)", "Préservatif déchiré il y a 9 jours, pas de retard, pas de test.",  # S7 : identité
       dict(rapport_a_risque=O, rapport_il_y_a=9, rapport_non_protege=N, **{**SANS_INCIDENT, "preservatif_dechire": O}, retard_regles=N, test_statut="AUCUN"),  # S7 : données
       ["exposition_potentielle", "test_a_realiser"], ["orientation_rapide", "pep_a_evoquer"]),  # S7 : attendus et interdits
    _s("S8", "Oubli de pilule", "Pilule oubliée, rapport il y a 3 jours.",  # S8 : identité
       dict(rapport_a_risque=O, rapport_il_y_a=3, rapport_non_protege=N, **{**SANS_INCIDENT, "oubli_contraception": O}, retard_regles=N, test_statut="AUCUN"),  # S8 : données
       ["incident_contraceptif", "exposition_potentielle", "orientation_rapide"], ["risque_ist", "pep_a_evoquer"]),  # S8 : attendus et interdits
    _s("S9", "Contraception d'urgence prise tardivement", "Pilule d'urgence prise 72 à 120 h après le rapport, avec vomissements.",  # S9 : identité
       dict(rapport_a_risque=O, rapport_il_y_a=4, rapport_non_protege=O, ce_utilisee=O, ce_delai="72_120H", vomissement_apres_ce=O, retard_regles=N, test_statut="AUCUN"),  # S9 : données
       ["ce_a_verifier", "suivi_apres_ce", "orientation_rapide"]),  # S9 : attendus
    _s("S10", "Test négatif trop précoce", "Test négatif 2 jours après un rapport non protégé.",  # S10 : identité
       dict(rapport_a_risque=O, rapport_il_y_a=12, rapport_non_protege=O, retard_regles=N, test_statut="NEGATIF", test_il_y_a=10),  # S10 : données
       ["test_a_renouveler"], ["consultation_medicale", "retard_persistant_a_surveiller"]),  # S10 : attendus et interdits
    _s("S11", "Test négatif avec retard persistant", "Test négatif fiable (37 jours après), règles toujours absentes.",  # S11 : identité
       dict(rapport_a_risque=O, rapport_il_y_a=40, rapport_non_protege=O, retard_regles=O, cycle_regulier=O, test_statut="NEGATIF", test_il_y_a=3),  # S11 : données
       ["retard_persistant_a_surveiller"], ["test_a_renouveler", "consultation_medicale"]),  # S11 : attendus et interdits
    _s("S12", "Test positif avec douleurs", "Test positif et douleur abdominale intense.",  # S12 : identité
       dict(rapport_a_risque=O, rapport_il_y_a=30, rapport_non_protege=O, retard_regles=O, test_statut="POSITIF", test_il_y_a=1, douleur_abdominale_intense=True),  # S12 : données
       ["orientation_urgente", "complication_a_eliminer", "consultation_medicale"]),  # S12 : attendus
    _s("S13", "Signe d'alerte isolé", "Aucun rapport, mais saignements abondants.",  # S13 : identité
       dict(rapport_a_risque=N, retard_regles=N, test_statut="AUCUN", saignements_abondants=True),  # S13 : données
       ["orientation_urgente", "aucune_exposition_identifiee"]),  # S13 : attendus
    _s("S14", "Incident de contraception inconnu", "Préservatif : on ignore s'il s'est déchiré.",  # S14 : identité
       dict(rapport_a_risque=O, rapport_il_y_a=20, rapport_non_protege=N, **{**SANS_INCIDENT, "preservatif_dechire": I}, retard_regles=N, test_statut="AUCUN"),  # S14 : données
       ["informations_insuffisantes"], ["aucune_exposition_identifiee", "exposition_potentielle"]),  # S14 : attendus et interdits
    _s("S15", "Test invalide", "Le test affiche un résultat invalide.",  # S15 : identité
       dict(rapport_a_risque=O, rapport_il_y_a=22, rapport_non_protege=O, retard_regles=O, test_statut="INVALIDE", test_il_y_a=1),  # S15 : données
       ["test_a_refaire"], ["consultation_medicale"]),  # S15 : attendus et interdits
    _s("S16", "Cycle irrégulier et retard", "Cycle irrégulier, retard, aucun test.",  # S16 : identité
       dict(rapport_a_risque=O, rapport_il_y_a=35, rapport_non_protege=O, retard_regles=O, cycle_regulier=N, test_statut="AUCUN"),  # S16 : données
       ["retard_a_interpreter", "test_a_realiser"]),  # S16 : attendus
    _s("S17", "Préservatif glissé, urgence prise à temps", "Glissement il y a 3 jours, pilule d'urgence prise dans les 72 h.",  # S17 : identité
       dict(rapport_a_risque=O, rapport_il_y_a=3, rapport_non_protege=N, **{**SANS_INCIDENT, "preservatif_glisse": O}, ce_utilisee=O, ce_delai="MOINS_72H", vomissement_apres_ce=N, retard_regles=N, test_statut="AUCUN"),  # S17 : données
       ["incident_contraceptif", "risque_ist", "pep_a_evoquer", "suivi_apres_ce"], ["ce_a_verifier"]),  # S17 : attendus et interdits
    _s("S18", "Test négatif sans date", "Test négatif dont on ignore la date.",  # S18 : identité
       dict(rapport_a_risque=O, rapport_il_y_a=15, rapport_non_protege=O, retard_regles=N, test_statut="NEGATIF", test_il_y_a=None),  # S18 : données
       ["informations_insuffisantes", "exposition_potentielle"], ["test_a_renouveler"]),  # S18 : attendus et interdits
    _s("S19", "Aucune relation, aucun symptôme", "Aucun rapport à risque, pas de retard.",  # S19 : identité
       dict(rapport_a_risque=N, retard_regles=N, test_statut="AUCUN"),  # S19 : données
       ["aucune_exposition_identifiee"], ["exposition_potentielle", "orientation_urgente", "test_a_realiser"]),  # S19 : attendus et interdits
    _s("S20", "Réponses contradictoires (date future)", "Le système doit refuser d'analyser une date de rapport dans le futur.",  # S20 : identité
       dict(rapport_a_risque=O, rapport_il_y_a=-2, rapport_non_protege=O), erreur=True),  # S20 : données et erreur attendue
    _s("S21", "Réponses contradictoires (aucun rapport mais incident)", "Aucun rapport déclaré mais préservatif déchiré.",  # S21 : identité
       dict(rapport_a_risque=N, preservatif_dechire=O), erreur=True),  # S21 : données et erreur attendue
]  # Fin de la liste


def vers_saisie(sc: dict, today: date = AUJOURDHUI) -> dict:  # Convertit un scénario en saisie du moteur
    """Convertit un scénario (décalages en jours) en saisie du moteur (dates)."""  # Contrat
    s = dict(sc["saisie"])  # Copie des données
    for cle_off, cle in (("rapport_il_y_a", "date_rapport"), ("test_il_y_a", "date_test"), ("regles_il_y_a", "date_regles")):  # Trois décalages possibles
        if cle_off in s:  # Si ce décalage est présent
            off = s.pop(cle_off)  # Le retire de la saisie
            s[cle] = None if off is None else today - timedelta(days=off)  # Le convertit en date
    return s  # Saisie prête pour le moteur


def executer_tests() -> list:  # Exécute tous les scénarios
    """Exécute tous les scénarios. Vérifie : conclusions attendues/interdites, cohérence avant/arrière."""  # Contrat
    lignes = []  # Résultats ligne par ligne
    for sc in SCENARIOS:  # Pour chaque scénario
        res = m.analyser(vers_saisie(sc), AUJOURDHUI)  # Lance l'analyse
        if sc["erreur_attendue"]:  # Scénario censé être refusé
            ok = res.bloque  # Réussi si l'analyse est bloquée
            lignes.append(dict(id=sc["id"], titre=sc["titre"], obligatoire=sc["obligatoire"], ok=ok, manque=[],  # Ligne de résultat (1/3)
                               presents=[], coherent=True, derives=[], regles=0,  # Ligne de résultat (2/3)
                               detail="Refus d'analyser : " + " ".join(res.erreurs) if ok else "L'analyse n'a pas été bloquée"))  # Ligne de résultat (3/3)
            continue  # Scénario suivant
        derives = res.derives()  # Faits déduits
        manque = [f for f in sc["attendu"] if f not in derives]  # Conclusions attendues absentes
        presents = [f for f in sc["interdits"] if f in derives]  # Conclusions interdites présentes
        incoh = [f for f in m.FAITS_DEDUITS  # Incohérences entre chaînage avant et arrière
                 if (f in derives) != (m.demontrer(f, res.base_saisie)[0].statut == m.PROUVE)]  # Compare les deux mécanismes
        ok = not res.bloque and not manque and not presents and not incoh  # Réussi si tout est conforme
        lignes.append(dict(id=sc["id"], titre=sc["titre"], obligatoire=sc["obligatoire"], ok=ok, manque=manque,  # Ligne de résultat (1/2)
                           presents=presents, coherent=not incoh, derives=sorted(derives), regles=len(res.trace), detail=""))  # Ligne de résultat (2/2)
    return lignes  # Tous les résultats
