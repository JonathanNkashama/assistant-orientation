# -*- coding: utf-8 -*-  # Encodage du fichier : UTF-8 pour les accents
"""
Système expert d'aide à l'évaluation du risque de grossesse non désirée
======================================================================
Moteur d'IA symbolique : base de faits, base de règles, chaînage avant,
chaînage arrière, validation, explications et recommandations.

Principes de conception
- Aucune dépendance externe, aucun appel réseau, aucune IA générative.
- Logique à trois valeurs : un fait est VRAI, FAUX ou INCONNU (absent de la base).
  Une règle ne se déclenche que si TOUTES ses prémisses sont connues et satisfaites.
- Aucune probabilité de grossesse n'est calculée : le système oriente, il ne diagnostique pas.
- Aucune donnée n'est écrite sur disque : tout reste en mémoire le temps de la session.

Les règles sont des exemples de formalisation informatique : la base médicale
définitive doit être validée par un professionnel de santé.
"""  # Fin de la description du module
from __future__ import annotations  # Autorise les annotations de types modernes

import json  # Export et import de la base de règles en JSON
from dataclasses import dataclass, field  # Classes de données simples
from datetime import date, timedelta  # Dates et durées

OUI, NON, INCONNU = "OUI", "NON", "INCONNU"  # Les trois valeurs possibles d'une réponse
FENETRE_CE_JOURS = 5          # fenêtre de la contraception d'urgence (120 h)  # Paramètre médical n°1
FENETRE_PEP_JOURS = 3         # fenêtre du traitement post-exposition (72 h)  # Paramètre médical n°2
DELAI_TEST_FIABLE_JOURS = 21  # délai après rapport pour un test fiable  # Paramètre médical n°3
INCIDENTS = ("preservatif_dechire", "preservatif_glisse", "oubli_contraception", "vomissement_pilule")  # Les quatre incidents de contraception

# --------------------------------------------------------------------------- #
# 1. Vocabulaire : libellés lisibles de chaque fait  # Texte affiché pour chaque fait
# --------------------------------------------------------------------------- #
LIBELLES = {  # Dictionnaire fait -> phrase lisible
    # faits saisis  # Faits fournis par l'utilisatrice
    "rapport_a_risque": "Un rapport sexuel susceptible d'entraîner une grossesse a eu lieu",  # Rapport à risque
    "rapport_non_protege": "Le rapport a eu lieu sans aucune protection",  # Aucune protection
    "preservatif_dechire": "Le préservatif s'est déchiré",  # Préservatif déchiré
    "preservatif_glisse": "Le préservatif a glissé ou s'est retiré",  # Préservatif glissé
    "oubli_contraception": "Un oubli ou un retard de contraception est signalé",  # Oubli de contraception
    "vomissement_pilule": "Vomissements peu après la prise de la pilule",  # Vomissement après la pilule
    "rapport_recent": "Le rapport date de 5 jours ou moins",  # Rapport récent (calculé)
    "rapport_moins_72h": "Le rapport date de 3 jours ou moins",  # Rapport très récent (calculé)
    "retard_regles": "Un retard des règles est signalé",  # Retard de règles
    "cycle_irregulier": "Le cycle menstruel est irrégulier",  # Cycle irrégulier
    "ce_utilisee": "Une contraception d'urgence a été utilisée",  # Contraception d'urgence prise
    "ce_apres_72h": "La contraception d'urgence a été prise plus de 72 h après le rapport",  # Prise tardive
    "vomissement_apres_ce": "Vomissements après la contraception d'urgence",  # Vomissement après contraception d'urgence
    "test_realise": "Un test de grossesse a été réalisé",  # Test réalisé
    "test_grossesse_positif": "Le test de grossesse est positif",  # Test positif
    "test_grossesse_negatif": "Le test de grossesse est négatif",  # Test négatif
    "test_invalide": "Le test de grossesse est invalide",  # Test invalide
    "test_precoce": "Le test a été fait moins de 21 jours après le rapport",  # Test précoce (calculé)
    "douleur_abdominale_intense": "Douleur abdominale intense",  # Signe d'alerte 1
    "malaise": "Malaise",  # Signe d'alerte 2
    "saignements_abondants": "Saignements abondants",  # Signe d'alerte 3
    # informations manquantes  # Drapeaux « inconnu »
    "inconnu_rapport_a_risque": "Information inconnue : existence d'un rapport à risque",  # Rapport inconnu
    "inconnu_date_rapport": "Information inconnue : date du rapport",  # Date du rapport inconnue
    "inconnu_rapport_non_protege": "Information inconnue : usage d'une protection",  # Protection inconnue
    "inconnu_incident": "Information incomplète : incident de contraception",  # Incident inconnu
    "inconnu_date_test": "Information inconnue : date du test",  # Date du test inconnue
    "inconnu_test_statut": "Information inconnue : réalisation ou résultat du test",  # Statut du test inconnu
    # faits déduits  # Conclusions produites par les règles
    "incident_contraceptif": "Un incident contraceptif est identifié",  # Incident identifié
    "evaluation_risque_necessaire": "Une évaluation du risque d'exposition est nécessaire",  # Évaluation nécessaire
    "exposition_potentielle": "Une situation d'exposition potentielle est identifiée",  # Exposition potentielle
    "aucune_exposition_identifiee": "Aucune exposition identifiée d'après les réponses disponibles",  # Aucune exposition
    "orientation_rapide": "Orientation rapide vers un professionnel de santé ou un pharmacien",  # Orientation rapide
    "orientation_urgente": "Orientation urgente vers un service de santé",  # Orientation urgente
    "signe_alerte": "Un signe d'alerte médicale est signalé",  # Signe d'alerte présent
    "test_a_realiser": "Un test de grossesse doit être réalisé",  # Test à faire
    "test_a_renouveler": "Le test négatif est à renouveler (réalisé trop tôt)",  # Test à renouveler
    "test_a_refaire": "Le test invalide est à refaire",  # Test à refaire
    "retard_persistant_a_surveiller": "Le retard de règles persistant est à surveiller malgré un test négatif",  # Retard persistant
    "retard_a_interpreter": "Le retard est difficile à interpréter (cycle irrégulier)",  # Retard difficile à lire
    "consultation_medicale": "Consultation médicale nécessaire (confirmation et accompagnement)",  # Consultation médicale
    "complication_a_eliminer": "Une complication doit être écartée en urgence",  # Complication à écarter
    "ce_a_verifier": "L'efficacité de la contraception d'urgence est à vérifier",  # Contraception d'urgence à vérifier
    "suivi_apres_ce": "Un suivi après contraception d'urgence est nécessaire",  # Suivi après contraception d'urgence
    "risque_ist": "Un risque d'infection sexuellement transmissible est à évaluer",  # Risque d'IST
    "pep_a_evoquer": "Un traitement post-exposition (VIH) est à évoquer rapidement",  # Traitement post-exposition
    "informations_insuffisantes": "Les informations sont insuffisantes pour conclure",  # Informations insuffisantes
}  # Fin du vocabulaire

OBJECTIFS = {  # Buts proposables au chaînage arrière
    "orientation_urgente": "Une orientation urgente vers un professionnel de santé est-elle nécessaire ?",  # But 1
    "orientation_rapide": "Un conseil rapide (contraception d'urgence) est-il nécessaire ?",  # But 2
    "exposition_potentielle": "Une situation d'exposition potentielle existe-t-elle ?",  # But 3
    "test_a_realiser": "Un test de grossesse doit-il être réalisé ?",  # But 4
    "consultation_medicale": "Une consultation médicale est-elle nécessaire ?",  # But 5
    "aucune_exposition_identifiee": "Aucune exposition n'est-elle identifiée ?",  # But 6
    "informations_insuffisantes": "Les informations sont-elles insuffisantes pour conclure ?",  # But 7
}  # Fin des buts


def _phrase(litteral: str) -> str:  # Transforme un littéral en phrase lisible
    fait = litteral.lstrip("!")  # Retire le « ! » de négation
    lib = LIBELLES.get(fait, fait)  # Libellé du fait
    return f"NON ({lib})" if litteral.startswith("!") else lib  # Ajoute « NON » si le littéral est négatif


# --------------------------------------------------------------------------- #
# 2. Base de faits (trois valeurs : vrai / faux / inconnu)  # Mémoire de travail
# --------------------------------------------------------------------------- #
class ContradictionError(Exception):  # Erreur de contradiction logique
    """Levée lorsqu'on tente de poser un fait avec deux valeurs opposées."""  # Rôle de l'erreur


@dataclass  # Classe de données
class BaseFaits:  # Base de faits du système expert
    valeurs: dict = field(default_factory=dict)   # fait -> True / False  # Valeurs connues
    origine: dict = field(default_factory=dict)   # fait -> "saisie" | "calcul" | "Rx"  # Provenance de chaque fait
    inconnus: set = field(default_factory=set)    # faits dont la réponse est « inconnu »  # Faits inconnus

    def poser(self, fait: str, valeur: bool, origine: str = "saisie") -> None:  # Ajoute un fait
        if fait in self.valeurs and self.valeurs[fait] != valeur:  # Valeur opposée déjà présente
            raise ContradictionError(f"Contradiction sur « {LIBELLES.get(fait, fait)} »")  # Contradiction détectée
        self.valeurs.setdefault(fait, valeur)  # Enregistre la valeur si absente
        self.origine.setdefault(fait, origine)  # Enregistre la provenance si absente

    def valeur(self, fait: str):  # Lit la valeur d'un fait
        """True / False / None (inconnu). Les drapeaux « inconnu_* » absents valent False."""  # Contrat
        v = self.valeurs.get(fait)  # Valeur connue ou None
        if v is None and fait.startswith("inconnu_"):  # Drapeau d'inconnu absent
            return False  # Il vaut faux
        return v  # Valeur lue

    def copie(self) -> "BaseFaits":  # Duplique la base
        return BaseFaits(dict(self.valeurs), dict(self.origine), set(self.inconnus))  # Copie indépendante


def valeur_litteral(base: BaseFaits, litteral: str):  # Évalue un littéral dans la base
    """Évalue un littéral : True, False ou None (non évaluable car inconnu)."""  # Contrat
    fait, attendu = (litteral[1:], False) if litteral.startswith("!") else (litteral, True)  # Fait et valeur attendue
    v = base.valeur(fait)  # Valeur réelle du fait
    return None if v is None else (v == attendu)  # None si inconnu, sinon comparaison


# --------------------------------------------------------------------------- #
# 3. Base de règles de production SI ... ALORS ...  # Connaissances du domaine
#    Un préfixe « ! » exige que le fait soit CONNU et FAUX (réponse NON).
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)  # Classe de données non modifiable
class Regle:  # Une règle de production
    id: str  # Identifiant (R1, R2, ...)
    si: tuple  # Prémisses (littéraux)
    alors: str  # Conclusion
    note: str = ""  # Commentaire pédagogique

    def formule(self) -> str:  # Écrit la règle en français
        return f"SI {' ET '.join(_phrase(l) for l in self.si)} ALORS {LIBELLES.get(self.alors, self.alors)}"  # Formule SI ... ALORS ...


def _r(id_, si, alors, note=""):  # Raccourci de création d'une règle
    return Regle(id_, tuple(si), alors, note)  # Règle construite


REGLES = [  # Liste de toutes les règles
    # --- règles pédagogiques du cahier des charges (R1 à R7) ---  # Règles du sujet
    _r("R1", ["rapport_a_risque", "rapport_non_protege"], "exposition_potentielle", "Rapport non protégé signalé."),  # R1 : rapport non protégé
    _r("R2", ["preservatif_dechire"], "incident_contraceptif", "Préservatif déchiré."),  # R2 : préservatif déchiré
    _r("R3", ["incident_contraceptif", "rapport_a_risque"], "evaluation_risque_necessaire", "Un incident exige d'évaluer l'exposition."),  # R3 : évaluation
    _r("R4", ["exposition_potentielle", "rapport_recent"], "orientation_rapide", "Fenêtre de contraception d'urgence (5 jours)."),  # R4 : orientation rapide
    _r("R5", ["retard_regles", "!test_realise"], "test_a_realiser", "Retard des règles sans test."),  # R5 : retard sans test
    _r("R6", ["test_grossesse_positif"], "consultation_medicale", "Un test positif se confirme médicalement."),  # R6 : test positif
    _r("R7", ["test_grossesse_negatif", "test_precoce"], "test_a_renouveler", "Un test trop précoce peut être faussement négatif."),  # R7 : test trop précoce
    # --- règles complémentaires : autres incidents et exposition ---  # Compléments
    _r("R8", ["preservatif_glisse"], "incident_contraceptif", "Préservatif glissé ou retiré."),  # R8 : préservatif glissé
    _r("R9", ["oubli_contraception"], "incident_contraceptif", "Oubli ou retard de pilule, patch, injection."),  # R9 : oubli
    _r("R10", ["vomissement_pilule"], "incident_contraceptif", "Vomissements : absorption de la pilule incertaine."),  # R10 : vomissement
    _r("R11", ["evaluation_risque_necessaire"], "exposition_potentielle", "L'évaluation conclut à une exposition potentielle."),  # R11 : exposition via incident
    _r("R12", ["rapport_a_risque", "!rapport_non_protege", "!preservatif_dechire", "!preservatif_glisse",  # R12 : aucune exposition (1/2)
               "!oubli_contraception", "!vomissement_pilule"], "aucune_exposition_identifiee",  # R12 (2/3)
       "Toutes les réponses sont connues et sans incident. Ce n'est jamais une garantie."),  # R12 (3/3)
    _r("R13", ["!rapport_a_risque"], "aucune_exposition_identifiee", "Aucun rapport à risque déclaré."),  # R13 : aucun rapport
    # --- tests de grossesse ---  # Règles sur les tests
    _r("R14", ["retard_regles", "inconnu_test_statut"], "test_a_realiser", "Retard sans information sur le test."),  # R14
    _r("R15", ["exposition_potentielle", "!test_realise"], "test_a_realiser", "Exposition potentielle : planifier un test."),  # R15
    _r("R16", ["test_grossesse_negatif", "retard_regles"], "retard_persistant_a_surveiller", "Test négatif mais règles absentes."),  # R16
    _r("R17", ["test_invalide"], "test_a_refaire", "Un test invalide ne conclut rien."),  # R17
    _r("R18", ["retard_regles", "cycle_irregulier"], "retard_a_interpreter", "Cycle irrégulier : retard moins informatif."),  # R18
    # --- signes d'alerte ---  # Règles d'urgence
    _r("R19", ["douleur_abdominale_intense"], "signe_alerte", "Signe d'alerte."),  # R19 : douleur
    _r("R20", ["malaise"], "signe_alerte", "Signe d'alerte."),  # R20 : malaise
    _r("R21", ["saignements_abondants"], "signe_alerte", "Signe d'alerte."),  # R21 : saignements
    _r("R22", ["signe_alerte"], "orientation_urgente", "Un signe d'alerte impose une prise en charge urgente."),  # R22 : urgence
    _r("R23", ["test_grossesse_positif", "signe_alerte"], "complication_a_eliminer", "Test positif et douleurs ou saignements : écarter une complication."),  # R23
    # --- contraception d'urgence ---  # Règles sur la contraception d'urgence
    _r("R24", ["ce_utilisee", "ce_apres_72h"], "ce_a_verifier", "Efficacité réduite si prise tardive."),  # R24
    _r("R25", ["ce_utilisee", "vomissement_apres_ce"], "ce_a_verifier", "Une dose vomie peut devoir être renouvelée."),  # R25
    _r("R26", ["ce_utilisee", "exposition_potentielle"], "suivi_apres_ce", "Aucune méthode d'urgence n'est efficace à 100 %."),  # R26
    # --- infections sexuellement transmissibles ---  # Règles sur les IST
    _r("R27", ["rapport_a_risque", "rapport_non_protege"], "risque_ist", "Rapport sans protection."),  # R27
    _r("R28", ["rapport_a_risque", "preservatif_dechire"], "risque_ist", "Rupture du préservatif."),  # R28
    _r("R29", ["rapport_a_risque", "preservatif_glisse"], "risque_ist", "Glissement du préservatif."),  # R29
    _r("R30", ["risque_ist", "rapport_moins_72h"], "pep_a_evoquer", "Le traitement post-exposition doit être débuté vite."),  # R30
    # --- informations insuffisantes : on refuse de conclure ---  # Règles de prudence
    _r("R31", ["inconnu_rapport_a_risque"], "informations_insuffisantes", "Existence du rapport inconnue."),  # R31
    _r("R32", ["rapport_a_risque", "inconnu_date_rapport"], "informations_insuffisantes", "Date du rapport inconnue."),  # R32
    _r("R33", ["rapport_a_risque", "inconnu_rapport_non_protege"], "informations_insuffisantes", "Protection inconnue."),  # R33
    _r("R34", ["rapport_a_risque", "!rapport_non_protege", "inconnu_incident"], "informations_insuffisantes", "Informations contraceptives incomplètes."),  # R34
    _r("R35", ["test_grossesse_negatif", "inconnu_date_test"], "informations_insuffisantes", "Date du test inconnue : fiabilité non évaluable."),  # R35
]  # Fin de la base de règles
FAITS_DEDUITS = sorted({r.alors for r in REGLES})  # Liste des faits que les règles peuvent déduire
EXCLUSIONS = [("exposition_potentielle", "aucune_exposition_identifiee"),  # Couples de faits incompatibles (1/2)
              ("test_grossesse_positif", "test_grossesse_negatif")]  # Couples de faits incompatibles (2/2)


def exporter_base_regles(chemin: str) -> None:  # Écrit la base de règles dans un fichier JSON
    """Écrit la base de connaissances dans un fichier JSON (relecture par un professionnel de santé)."""  # Contrat
    data = {"avertissement": "Exemples de formalisation, à valider par un professionnel de santé.",  # Avertissement médical
            "regles": [{"id": r.id, "si": list(r.si), "alors": r.alors, "note": r.note, "formule": r.formule()} for r in REGLES],  # Règles
            "faits": LIBELLES}  # Vocabulaire
    with open(chemin, "w", encoding="utf-8") as f:  # Ouvre le fichier en écriture
        json.dump(data, f, ensure_ascii=False, indent=2)  # Écrit le JSON lisible


def charger_base_regles(chemin: str) -> list:  # Relit une base de règles depuis un JSON
    """Recharge une base de règles depuis un fichier JSON."""  # Contrat
    with open(chemin, encoding="utf-8") as f:  # Ouvre le fichier
        return [Regle(r["id"], tuple(r["si"]), r["alors"], r.get("note", "")) for r in json.load(f)["regles"]]  # Reconstruit les règles


# --------------------------------------------------------------------------- #
# 4. Module de validation : cohérence des réponses  # Contrôle des incohérences
# --------------------------------------------------------------------------- #
def valider(s: dict, today: date):  # Vérifie la saisie
    err, avert = [], []  # Erreurs bloquantes et avertissements
    dr, dt, dg = s.get("date_rapport"), s.get("date_test"), s.get("date_regles")  # Trois dates éventuelles
    if dr and dr > today: err.append("La date du rapport ne peut pas être dans le futur.")  # Rapport dans le futur
    if dt and dt > today: err.append("La date du test ne peut pas être dans le futur.")  # Test dans le futur
    if dg and dg > today: err.append("La date des dernières règles ne peut pas être dans le futur.")  # Règles dans le futur
    if dr and dt and dt < dr: err.append("Le test ne peut pas avoir été réalisé avant le rapport.")  # Test avant le rapport
    if s.get("rapport_a_risque") == NON:  # Aucun rapport déclaré
        if s.get("rapport_non_protege") == OUI:  # Mais rapport non protégé
            err.append("Contradiction : aucun rapport à risque n'est déclaré, mais un rapport sans protection est indiqué.")  # Contradiction
        if any(s.get(k) == OUI for k in INCIDENTS):  # Mais incident indiqué
            err.append("Contradiction : aucun rapport à risque n'est déclaré, mais un incident contraceptif est indiqué.")  # Contradiction
        if s.get("ce_utilisee") == OUI:  # Mais contraception d'urgence prise
            avert.append("Une contraception d'urgence est indiquée alors qu'aucun rapport à risque n'est déclaré : vérifiez vos réponses.")  # Avertissement
    if s.get("rapport_non_protege") == OUI and any(s.get(k) == OUI for k in INCIDENTS):  # Sans protection mais incident de protection
        avert.append("Un incident de contraception est indiqué alors que le rapport est déclaré sans aucune protection : vérifiez vos réponses.")  # Avertissement
    if dr and 60 < (today - dr).days:  # Rapport très ancien
        avert.append("Le rapport date de plus de 60 jours : les conseils de contraception d'urgence ne s'appliquent plus.")  # Avertissement
    return err, avert  # Résultat de la validation


# --------------------------------------------------------------------------- #
# 5. Collecte -> base de faits (discrétisation des dates et des réponses)  # Préparation des faits
# --------------------------------------------------------------------------- #
def _tri(base: BaseFaits, fait: str, val) -> None:  # Convertit une réponse oui/non/inconnu en fait
    if val == OUI: base.poser(fait, True)  # OUI : fait vrai
    elif val == NON: base.poser(fait, False)  # NON : fait faux
    elif val == INCONNU:  # INCONNU : information manquante
        base.inconnus.add(fait)  # Note le fait comme inconnu
        base.poser("inconnu_" + fait, True)  # Pose le drapeau « inconnu_ »


def construire_base_faits(s: dict, today: date):  # Transforme la saisie en base de faits
    b, notes, ctx = BaseFaits(), [], {"aujourdhui": today}  # Base, notes d'information et contexte
    rap = s.get("rapport_a_risque", INCONNU)  # Réponse sur le rapport
    _tri(b, "rapport_a_risque", rap)  # Enregistre le fait
    dr = s.get("date_rapport")  # Date du rapport
    if rap == OUI:  # Seulement s'il y a eu un rapport
        if dr is None:  # Date inconnue
            b.poser("inconnu_date_rapport", True); b.inconnus.add("date_rapport")  # Drapeau d'inconnu
        else:  # Date connue
            j = (today - dr).days  # Jours écoulés
            ctx["jours_rapport"], ctx["date_test_conseille"] = j, dr + timedelta(days=DELAI_TEST_FIABLE_JOURS)  # Contexte pour les recommandations
            b.poser("rapport_recent", j <= FENETRE_CE_JOURS, "calcul")  # Rapport dans la fenêtre de 5 jours ?
            b.poser("rapport_moins_72h", j <= FENETRE_PEP_JOURS, "calcul")  # Rapport dans la fenêtre de 72 h ?
        prot = s.get("rapport_non_protege", INCONNU)  # Réponse sur la protection
        _tri(b, "rapport_non_protege", prot)  # Enregistre le fait
        if prot == NON:  # Une protection était utilisée
            valeurs = {k: s.get(k, INCONNU) for k in INCIDENTS}  # Réponses sur les incidents
            for k, v in valeurs.items(): _tri(b, k, v)  # Enregistre chaque incident
            if INCONNU in valeurs.values() and OUI not in valeurs.values():  # Incident incertain et aucun confirmé
                b.poser("inconnu_incident", True)  # Drapeau d'information incomplète
        _tri(b, "ce_utilisee", s.get("ce_utilisee", NON))  # Contraception d'urgence (NON par défaut)
        if s.get("ce_utilisee") == OUI:  # Si elle a été prise
            delai = s.get("ce_delai")  # Délai de prise
            if delai: b.poser("ce_apres_72h", delai != "MOINS_72H")  # Prise tardive ou non
            _tri(b, "vomissement_apres_ce", s.get("vomissement_apres_ce", INCONNU))  # Vomissements après la prise
    _tri(b, "retard_regles", s.get("retard_regles", INCONNU))  # Retard de règles
    if s.get("cycle_regulier") in (OUI, NON):  # Régularité du cycle connue
        b.poser("cycle_irregulier", s["cycle_regulier"] == NON)  # Cycle irrégulier si « non régulier »
    dg = s.get("date_regles")  # Date des dernières règles
    if dg and s.get("retard_regles") != OUI and (today - dg).days > 35:  # Règles anciennes sans retard déclaré
        notes.append(f"Vos dernières règles datent de {(today - dg).days} jours : au-delà de 35 jours, un retard est possible.")  # Note d'information
    st_ = s.get("test_statut", INCONNU)  # Statut du test
    if st_ == "AUCUN":  # Aucun test
        b.poser("test_realise", False)  # Test non réalisé
    elif st_ in ("POSITIF", "NEGATIF", "INVALIDE"):  # Test réalisé
        b.poser("test_realise", True)  # Test réalisé
        b.poser("test_grossesse_positif", st_ == "POSITIF")  # Positif ou non
        b.poser("test_grossesse_negatif", st_ == "NEGATIF")  # Négatif ou non
        b.poser("test_invalide", st_ == "INVALIDE")  # Invalide ou non
        if st_ == "NEGATIF" and rap == OUI:  # Test négatif après un rapport
            dt = s.get("date_test")  # Date du test
            if dt is None:  # Date inconnue
                b.poser("inconnu_date_test", True)  # Drapeau d'inconnu
            elif dr is not None:  # Les deux dates sont connues
                b.poser("test_precoce", (dt - dr).days < DELAI_TEST_FIABLE_JOURS, "calcul")  # Test trop précoce ?
    else:  # Statut inconnu
        b.poser("inconnu_test_statut", True); b.inconnus.add("test_statut")  # Drapeau d'inconnu
    for k in ("douleur_abdominale_intense", "malaise", "saignements_abondants"):  # Signes d'alerte
        if k in s: b.poser(k, bool(s[k]))  # Enregistre chaque signe renseigné
    return b, notes, ctx  # Base, notes et contexte


# --------------------------------------------------------------------------- #
# 6. Moteur d'inférence : chaînage AVANT (guidé par les données)  # Des faits vers les conclusions
# --------------------------------------------------------------------------- #
@dataclass  # Classe de données
class Declenchement:  # Trace du déclenchement d'une règle
    regle: Regle  # La règle déclenchée
    cycle: int  # Numéro du cycle d'inférence
    nouveau: bool  # Vrai si elle a produit un nouveau fait


def chainage_avant(regles, faits_saisis: BaseFaits):  # Applique les règles jusqu'au point fixe
    """Applique les règles jusqu'au point fixe. Retourne (base finale, trace, statistiques, conflits)."""  # Contrat
    base, trace, conflits, declenchees = faits_saisis.copie(), [], [], set()  # Base de travail, trace, conflits, règles déjà utilisées
    stats = {"cycles": 0, "evaluations": 0}  # Compteurs de performance
    change = True  # Indique qu'un nouveau fait est apparu
    while change:  # Tant que la base évolue
        change = False  # Réinitialise l'indicateur
        stats["cycles"] += 1  # Nouveau cycle
        for r in regles:  # Parcourt les règles
            if r.id in declenchees:  # Règle déjà utilisée
                continue  # On la saute
            stats["evaluations"] += 1  # Compte l'évaluation
            if all(valeur_litteral(base, l) is True for l in r.si):  # Toutes les prémisses sont vraies
                declenchees.add(r.id)  # Marque la règle utilisée
                if base.valeurs.get(r.alors) is False:  # La conclusion contredit un fait écarté
                    conflits.append(f"{r.id} conclut « {LIBELLES[r.alors]} » alors que ce fait est écarté")  # Note le conflit
                    continue  # Ne déduit rien
                nouveau = r.alors not in base.valeurs  # La conclusion est-elle nouvelle ?
                trace.append(Declenchement(r, stats["cycles"], nouveau))  # Enregistre le déclenchement
                if nouveau:  # Nouveau fait
                    base.poser(r.alors, True, r.id)  # Ajoute la conclusion
                    change = True  # Un autre cycle sera nécessaire
    stats["declenchees"] = len(trace)  # Nombre de règles déclenchées
    return base, trace, stats, conflits  # Résultats du chaînage avant


# --------------------------------------------------------------------------- #
# 7. Moteur d'inférence : chaînage ARRIÈRE (guidé par le but)  # D'un but vers les faits
# --------------------------------------------------------------------------- #
PROUVE, NON_PROUVE, INDETERMINE = "PROUVE", "NON_PROUVE", "INDETERMINE"  # Trois verdicts possibles


@dataclass  # Classe de données
class Preuve:  # Nœud de l'arbre de démonstration
    litteral: str  # But ou fait examiné
    statut: str  # PROUVE, NON_PROUVE ou INDETERMINE
    nature: str                                  # fait_saisi | fait_inconnu | deduit | cycle  # Type de nœud
    essais: list = field(default_factory=list)   # [(Regle, statut, [Preuve])]  # Règles essayées


class Demonstrateur:  # Moteur de démonstration à rebours
    def __init__(self, regles, base: BaseFaits):  # Prépare le démonstrateur
        self.base, self.memo = base, {}  # Base de faits et mémoire des preuves
        self.regles_de = {}  # Index conclusion -> règles
        for r in regles:  # Parcourt les règles
            self.regles_de.setdefault(r.alors, []).append(r)  # Indexe par conclusion
        self.stats = {"regles_examinees": 0, "faits_consultes": 0, "profondeur": 0}  # Compteurs de performance

    def prouver(self, litteral: str, pile=()) -> Preuve:  # Tente de démontrer un littéral
        if litteral in self.memo:  # Déjà démontré
            return self.memo[litteral]  # Réutilise la preuve
        fait, attendu = litteral.lstrip("!"), not litteral.startswith("!")  # Fait et valeur attendue
        self.stats["profondeur"] = max(self.stats["profondeur"], len(pile))  # Met à jour la profondeur maximale
        if fait in self.regles_de:                      # fait déductible : on cherche les règles qui le concluent  # Fait déductible
            if fait in pile:  # Boucle détectée
                return Preuve(litteral, NON_PROUVE, "cycle")  # On coupe la boucle
            essais = []  # Règles essayées
            for r in self.regles_de[fait]:  # Pour chaque règle concluant ce fait
                self.stats["regles_examinees"] += 1  # Compte la règle
                sous = []  # Preuves des prémisses
                for l in r.si:  # Pour chaque prémisse
                    p = self.prouver(l, pile + (fait,))  # Démontre la prémisse
                    sous.append(p)  # Garde la preuve
                    if p.statut == NON_PROUVE:           # prémisse réfutée : inutile d'aller plus loin  # Court-circuit
                        break  # Arrête l'examen de cette règle
                if len(sous) == len(r.si) and all(p.statut == PROUVE for p in sous): st = PROUVE  # Toutes les prémisses prouvées
                elif any(p.statut == NON_PROUVE for p in sous): st = NON_PROUVE  # Une prémisse réfutée
                else: st = INDETERMINE  # Information manquante
                essais.append((r, st, sous))  # Enregistre l'essai
            sts = [e[1] for e in essais]  # Statuts des règles essayées
            statut = PROUVE if PROUVE in sts else (NON_PROUVE if all(x == NON_PROUVE for x in sts) else INDETERMINE)  # Verdict global
            res = Preuve(litteral, statut, "deduit", essais)  # Nœud déduit
        else:                                            # fait de base : on consulte la base de faits  # Fait de base
            self.stats["faits_consultes"] += 1  # Compte la consultation
            v = self.base.valeur(fait)  # Lit la valeur
            if v is None: res = Preuve(litteral, INDETERMINE, "fait_inconnu")  # Fait inconnu
            else: res = Preuve(litteral, PROUVE if v == attendu else NON_PROUVE, "fait_saisi")  # Fait connu
        self.memo[litteral] = res  # Mémorise la preuve
        return res  # Retourne la preuve


def demontrer(but: str, base_saisie: BaseFaits, regles=None):  # Point d'entrée du chaînage arrière
    """Chaînage arrière : tente de démontrer `but` à partir des seuls faits saisis."""  # Contrat
    d = Demonstrateur(regles or REGLES, base_saisie)  # Crée le démonstrateur
    return d.prouver(but), d.stats  # Preuve et statistiques


def informations_manquantes(preuve: Preuve) -> list:  # Liste les faits inconnus bloquants
    """Faits de base inconnus qui empêchent la démonstration."""  # Contrat
    vus, res = set(), []  # Faits déjà listés et résultat

    def parcourir(p):  # Parcours récursif de l'arbre
        if p.statut != INDETERMINE: return  # Seuls les nœuds indéterminés comptent
        if p.nature == "fait_inconnu":  # Fait de base inconnu
            f = p.litteral.lstrip("!")  # Nom du fait
            if f not in vus: vus.add(f); res.append(f)  # Ajoute sans doublon
        for _, st, sous in p.essais:  # Parcourt les règles essayées
            if st == INDETERMINE:  # Règle indéterminée
                for q in sous: parcourir(q)  # Descend dans ses prémisses
    parcourir(preuve)  # Lance le parcours
    return res  # Faits manquants


# --------------------------------------------------------------------------- #
# 8. Module d'explication  # Justification des conclusions
# --------------------------------------------------------------------------- #
def expliquer(trace) -> list:  # Décrit chaque règle déclenchée
    out = []  # Liste des explications
    for d in trace:  # Pour chaque déclenchement
        r = d.regle  # La règle
        out.append({"regle": r.id, "cycle": d.cycle, "nouveau": d.nouveau,  # Identifiant, cycle, nouveauté
                    "situation": [("NON : " if l.startswith("!") else "") + LIBELLES.get(l.lstrip("!"), l) for l in r.si],  # Situation constatée
                    "conclusion": LIBELLES.get(r.alors, r.alors), "note": r.note})  # Conclusion et commentaire
    return out  # Explications


# --------------------------------------------------------------------------- #
# 9. Module de recommandations  # Orientations proposées
# --------------------------------------------------------------------------- #
def _fmt(d): return d.strftime("%d/%m/%Y")  # Formate une date en jj/mm/aaaa


def _t_test(c):  # Texte de la recommandation « test de grossesse »
    t = ("Un test urinaire est généralement fiable dès le premier jour de retard des règles ou, à défaut, "  # Début du texte (1/2)
         "environ 3 semaines (21 jours) après le rapport.")  # Début du texte (2/2)
    d = c.get("date_test_conseille")  # Date conseillée
    if d:  # Si elle est connue
        t += f" Pour ce rapport : à partir du {_fmt(d)}." if d >= c["aujourdhui"] else " Ce délai est déjà écoulé : vous pouvez le faire dès maintenant."  # Précise la date
    return t + " Un test positif doit ensuite être confirmé par un professionnel de santé."  # Rappel de confirmation


def _t_info(c):  # Texte de la recommandation « informations insuffisantes »
    noms = {"inconnu_rapport_a_risque": "l'existence d'un rapport sexuel à risque", "inconnu_date_rapport": "la date du rapport",  # Noms lisibles (1/2)
            "inconnu_rapport_non_protege": "l'usage (ou non) d'une protection",  # Noms lisibles (2/3)
            "inconnu_incident": "la présence d'un incident (rupture, glissement, oubli, vomissements)",  # Noms lisibles (3/4)
            "inconnu_date_test": "la date de réalisation du test"}  # Noms lisibles (4/4)
    manque = [noms[k] for k in noms if c["base"].valeurs.get(k)]  # Informations réellement manquantes
    liste = ", ".join(manque) if manque else "certaines réponses"  # Liste en texte
    return (f"Le système ne peut pas conclure de façon fiable : il manque {liste}. Précisez ces éléments, "  # Phrase finale (1/2)
            "ou, en cas de doute ou d'inquiétude, demandez conseil à un professionnel de santé ou à un pharmacien.")  # Phrase finale (2/2)


RECOS = [  # Table : fait déduit -> recommandation (niveau, titre, texte)
    ("orientation_urgente", "urgence", "Orientation urgente : signes d'alerte",  # Recommandation 1
     lambda c: "Une douleur abdominale intense, un malaise ou des saignements abondants nécessitent une prise en charge médicale urgente. Rendez-vous sans attendre dans un service d'urgence ou au centre de santé le plus proche."),  # Texte 1
    ("complication_a_eliminer", "urgence", "Test positif avec douleurs ou saignements",  # Recommandation 2
     lambda c: "Dans ce contexte, une consultation médicale urgente est nécessaire pour écarter une complication (par exemple une grossesse extra-utérine)."),  # Texte 2
    ("orientation_rapide", "rapide", "Conseil rapide sur la contraception d'urgence",  # Recommandation 3
     lambda c: "Le rapport date de 5 jours ou moins. Consultez rapidement un professionnel de santé ou un pharmacien : une contraception d'urgence (pilule d'urgence ou, dans certains cas, dispositif intra-utérin au cuivre) peut être possible. Elle est d'autant plus efficace qu'elle est prise tôt."),  # Texte 3
    ("pep_a_evoquer", "rapide", "Prévention du VIH et des IST",  # Recommandation 4
     lambda c: "Le rapport date de 3 jours ou moins. Mentionnez au professionnel de santé le risque d'infection : un traitement post-exposition au VIH ne peut être débuté que dans les 72 premières heures."),  # Texte 4
    ("consultation_medicale", "rapide", "Test positif : consultation médicale",  # Recommandation 5
     lambda c: "Consultez un professionnel de santé pour confirmer le résultat et être accompagnée dans la suite. Ce résultat n'est pas un diagnostic : seul un professionnel peut confirmer une grossesse."),  # Texte 5
    ("ce_a_verifier", "rapide", "Contraception d'urgence à vérifier",  # Recommandation 6
     lambda c: "Une prise tardive ou des vomissements peuvent réduire l'efficacité de la contraception d'urgence. Demandez conseil à un professionnel de santé : une nouvelle prise ou une autre méthode peut être nécessaire."),  # Texte 6
    ("exposition_potentielle", "attention", "Exposition potentielle : évaluation nécessaire",  # Recommandation 7
     lambda c: "Les réponses indiquent une situation à risque. Un professionnel de santé peut évaluer la situation et proposer des mesures adaptées. Le système n'estime aucune probabilité de grossesse."),  # Texte 7
    ("test_a_realiser", "attention", "Test de grossesse conseillé", _t_test),  # Recommandation 8 (texte dynamique)
    ("test_a_renouveler", "attention", "Test négatif à renouveler",  # Recommandation 9
     lambda c: "Un test réalisé moins de 21 jours après le rapport peut être faussement négatif. Renouvelez-le au moment indiqué par la notice ou conseillé par un professionnel de santé."),  # Texte 9
    ("retard_persistant_a_surveiller", "attention", "Retard de règles persistant malgré un test négatif",  # Recommandation 10
     lambda c: "Si les règles ne reviennent pas, renouvelez le test dans 3 à 7 jours et consultez un professionnel de santé : un retard peut avoir d'autres causes."),  # Texte 10
    ("test_a_refaire", "attention", "Test invalide : à refaire",  # Recommandation 11
     lambda c: "Un test invalide ne permet aucune conclusion. Refaites-le avec un nouveau test en suivant la notice."),  # Texte 11
    ("suivi_apres_ce", "attention", "Suivi après contraception d'urgence",  # Recommandation 12
     lambda c: "Aucune méthode d'urgence n'est efficace à 100 %. Faites un test de grossesse si les règles ont plus de 7 jours de retard ou environ 3 semaines après le rapport."),  # Texte 12
    ("retard_a_interpreter", "info", "Retard difficile à interpréter",  # Recommandation 13
     lambda c: "Avec un cycle irrégulier, un retard est moins informatif : un test de grossesse et un avis professionnel restent utiles."),  # Texte 13
    ("risque_ist", "attention", "Dépistage des IST",  # Recommandation 14
     lambda c: "Un rapport sans protection ou avec incident expose aussi aux infections sexuellement transmissibles : un dépistage est conseillé."),  # Texte 14
    ("informations_insuffisantes", "info", "Informations insuffisantes pour conclure", _t_info),  # Recommandation 15 (texte dynamique)
    ("aucune_exposition_identifiee", "ok", "Aucune exposition identifiée",  # Recommandation 16
     lambda c: "D'après vos réponses, aucune situation d'exposition n'est identifiée. Ce n'est pas une garantie : aucune méthode n'est efficace à 100 % et ce système ne confirme ni n'exclut une grossesse. En cas de doute, consultez un professionnel de santé."),  # Texte 16
]  # Fin des recommandations
ORDRE_NIVEAUX = {"urgence": 0, "rapide": 1, "attention": 2, "info": 3, "ok": 4}  # Priorité d'affichage des niveaux
SIGNES_ALERTE = ("douleur abdominale intense", "malaise ou évanouissement", "saignements abondants")  # Signes à toujours rappeler


def recommandations(base: BaseFaits, ctx: dict, trace) -> list:  # Construit la liste des recommandations
    ctx = dict(ctx, base=base)  # Ajoute la base au contexte
    out = []  # Recommandations retenues
    for fait, niveau, titre, texte in RECOS:  # Parcourt la table
        if base.valeurs.get(fait) is not True:  # Fait non déduit
            continue  # On l'ignore
        if fait == "aucune_exposition_identifiee" and base.valeurs.get("test_grossesse_positif"):  # Incohérent avec un test positif
            continue  # On l'ignore
        out.append({"fait": fait, "niveau": niveau, "titre": titre, "texte": texte(ctx),  # Recommandation
                    "regles": [d.regle.id for d in trace if d.regle.alors == fait]})  # Règles qui l'ont produite
    out.sort(key=lambda r: ORDRE_NIVEAUX[r["niveau"]])  # Trie par urgence
    return out  # Recommandations triées


# --------------------------------------------------------------------------- #
# 10. Pipeline complet  # Enchaînement de toutes les étapes
# --------------------------------------------------------------------------- #
@dataclass  # Classe de données
class Resultat:  # Résultat complet d'une analyse
    bloque: bool = False  # Vrai si l'analyse est refusée
    erreurs: list = field(default_factory=list)  # Erreurs bloquantes
    avertissements: list = field(default_factory=list)  # Avertissements
    notes: list = field(default_factory=list)  # Notes d'information
    base_saisie: BaseFaits = None  # Faits de départ
    base_finale: BaseFaits = None  # Faits après inférence
    trace: list = field(default_factory=list)  # Règles déclenchées
    stats: dict = field(default_factory=dict)  # Statistiques du chaînage avant
    recos: list = field(default_factory=list)  # Recommandations
    contexte: dict = field(default_factory=dict)  # Contexte (dates)

    def derives(self) -> set:  # Ensemble des faits déduits
        if not self.base_finale: return set()  # Rien si pas de base
        return {f for f, v in self.base_finale.valeurs.items()  # Faits vrais
                if v and self.base_finale.origine[f] not in ("saisie", "calcul")}  # Dont l'origine est une règle


def detecter_contradictions(base: BaseFaits) -> list:  # Cherche des faits incompatibles
    return [f"« {LIBELLES[a]} » et « {LIBELLES[b]} » sont déduits simultanément"  # Message de contradiction
            for a, b in EXCLUSIONS if base.valeurs.get(a) and base.valeurs.get(b)]  # Pour chaque couple incompatible


def analyser(saisie: dict, aujourdhui: date = None, regles=None) -> Resultat:  # Analyse complète
    today, regles = aujourdhui or date.today(), regles or REGLES  # Date du jour et règles à utiliser
    err, avert = valider(saisie, today)  # Valide la saisie
    if err:  # Erreurs bloquantes
        return Resultat(True, err, avert)  # Analyse refusée
    base, notes, ctx = construire_base_faits(saisie, today)  # Construit la base de faits
    finale, trace, stats, conflits = chainage_avant(regles, base)  # Chaînage avant
    conflits += detecter_contradictions(finale)  # Ajoute les contradictions logiques
    if conflits:  # Contradiction détectée
        return Resultat(True, ["Contradiction logique détectée : " + c for c in conflits], avert)  # Analyse refusée
    return Resultat(False, [], avert, notes, base, finale, trace, stats,  # Résultat valide
                    recommandations(finale, ctx, trace), ctx)  # Avec les recommandations
