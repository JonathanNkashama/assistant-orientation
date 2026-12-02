# -*- coding: utf-8 -*-  # Encodage du fichier : UTF-8 pour les accents
"""
Assistant conversationnel du système expert.

Compréhension du langage : 100 % symbolique (expressions régulières et lexiques),
sans IA générative. Le texte libre (écrit ou dicté) est converti en FAITS ; le
gestionnaire de dialogue ne pose ensuite que les questions encore utiles ; puis
le moteur d'inférence (moteur.py) raisonne.
"""  # Fin de la description du module
from __future__ import annotations  # Autorise les annotations de types modernes

import re  # Expressions régulières pour repérer les mots-clés
import unicodedata  # Normalisation des accents
from datetime import date, timedelta  # Dates et durées

import moteur as m  # Moteur d'inférence du système expert

OUI, NON, INCONNU = m.OUI, m.NON, m.INCONNU  # Valeurs de réponse partagées avec le moteur
SYMP = ("douleur_abdominale_intense", "malaise", "saignements_abondants")  # Les trois signes d'alerte


def norm(t: str) -> str:  # Met un texte sous une forme comparable
    t = unicodedata.normalize("NFD", t.lower().replace("’", "'"))  # Minuscules, apostrophe droite, décomposition des accents
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")  # Supprime les accents (marques combinantes)
    return re.sub(r"\s+", " ", t).strip()  # Réduit les espaces multiples et rogne


# --------------------------------------------------------------------------- #
# 1. Lexiques  # Listes de mots et motifs reconnus
# --------------------------------------------------------------------------- #
NOMBRES = {"un": 1, "une": 1, "deux": 2, "trois": 3, "quatre": 4, "cinq": 5, "six": 6, "sept": 7, "huit": 8, "neuf": 9,  # Nombres écrits en lettres (1 à 9)
           "dix": 10, "onze": 11, "douze": 12, "quinze": 15, "vingt": 20, "trente": 30}  # Nombres écrits en lettres (10 à 30)
_NUM = r"(\d+|" + "|".join(NOMBRES) + r")"  # Motif : un nombre en chiffres ou en lettres
JOURS_SEM = {"lundi": 0, "mardi": 1, "mercredi": 2, "jeudi": 3, "vendredi": 4, "samedi": 5, "dimanche": 6}  # Jours de la semaine (0 = lundi)
INCONNU_RE = (r"\b(je ne sais pas|je sais pas|sais pas|ne sais plus|aucune idee|pas sur|pas sure|pas certain|pas certaine|"  # Expressions de doute (1/2)
              r"je ne me souviens pas|ne me souviens plus|jsp|peut-etre|je ne connais pas)\b")  # Expressions de doute (2/2)
OUI_RE = r"\b(oui|ouais|yes|yep|exact|exactement|tout a fait|bien sur|absolument|affirmatif|c'est ca|evidemment|certainement)\b"  # Façons de dire oui
NON_RE = r"\b(non|nan|pas du tout|jamais|aucun|aucune|nope|negatif|pas eu|pas de)\b"  # Façons de dire non

RAPPORT_RE = (r"rapport|relation(?:s)? sexuelle|fait l'amour|fait l amour|couche avec|\bsexe\b|coit|penetration|"  # Mots évoquant un rapport (1/2)
              r"preservatif|capote|condom|sans protection")  # Mots évoquant un rapport (2/2)
NON_RAPPORT_RE = r"(?:pas|aucun|jamais)[^.,]{0,12}(?:rapport|relation)s?\b"  # Négation d'un rapport
NON_PROTEGE_RE = (r"sans (?:aucune |de )?(?:protection|capote|preservatif|condom|contraception)|non[- ]protege|aucune protection|"  # Rapport sans protection (1/2)
                  r"pas de (?:protection|capote|preservatif|condom)|pas (?:mis|utilise)e? (?:de |la |le |une |un )?(?:protection|capote|preservatif|condom)")  # Rapport sans protection (2/2)
PROTEGE_RE = r"avec (?:un |une |le |la |de la )?(?:protection|capote|preservatif|condom)|rapport protege"  # Rapport protégé
DECHIRE_RE = r"dechir|craqu|rupture|a casse|s'est casse|eclate|perce|fendu"  # Préservatif déchiré
GLISSE_RE = r"glisse|reste (?:dedans|a l'interieur)|s'est retire|est tombe"  # Préservatif glissé
OUBLI_RE = (r"oubli\w*[^.]{0,30}(?:pilule|patch|injection|anneau|contracepti|comprime)|pas pris (?:ma|la|mon) (?:pilule|comprime)|"  # Oubli de contraception (1/2)
            r"(?:pilule|injection|patch)[^.]{0,20}(?:en retard|oubliee?)|(?:retard|decale)[^.]{0,15}(?:pilule|injection|patch)")  # Oubli de contraception (2/2)
SANS_INCIDENT_RE = r"sans incident|aucun incident|pas de probleme|tout s'est bien passe|rien de special"  # Aucun incident
CE_RE = (r"pilule du lendemain|pilule d'urgence|contraception d'urgence|contraceptif d'urgence|norlevo|ellaone|ella one|"  # Contraception d'urgence (1/2)
         r"postinor|levonorgestrel|ulipristal|plan b|pilule de secours")  # Contraception d'urgence (2/2)
NON_CE_RE = r"(?:pas|jamais|aucune)[^.]{0,25}(?:lendemain|d'urgence|norlevo|ellaone|postinor)"  # Pas de contraception d'urgence
RETARD_RE = (r"retard[^.]{0,20}regles?|regles?[^.]{0,20}retard|pas (?:encore )?(?:eu|vu|recu) (?:mes |de |les )?regles|"  # Retard de règles (1/4)
             r"regles?[^.]{0,15}(?:ne sont|n'est|ne viennent|ne vient) pas|regles?[^.]{0,15}n'?(?:ont|a) pas (?:commence|debute|ete)|"  # Retard de règles (2/4)
             r"regles? (?:sont |est )?absentes?|absence de regles|toujours pas (?:mes )?regles|pas de regles|aucune regle|"  # Retard de règles (3/4)
             r"(?:manque|manquent)[^.]{0,10}regles")  # Retard de règles (4/4)
NON_RETARD_RE = r"pas (?:de |en )retard|regles? (?:normales?|a l'heure|regulieres?)|j'ai eu mes regles"  # Règles à l'heure
IRREG_RE = r"irregulier|pas regulier|cycle (?:est )?(?:desordonne|imprevisible)"  # Cycle irrégulier
REG_RE = r"cycle (?:est )?(?:toujours )?(?:bien )?regulier|regles? (?:sont )?(?:toujours )?regulieres|cycle normal"  # Cycle régulier
AUCUN_TEST_RE = r"pas (?:encore )?(?:fait|passe|realise|pris)[^.]{0,15}test|aucun test|sans test|pas de test|jamais fait de test"  # Aucun test réalisé
DOULEUR_RE = (r"(?:douleur|mal)s?[^.]{0,30}(?:intense|forte?s?|atroce|insupportable|violente|aigue|terrible)|"  # Douleur intense (1/2)
              r"(?:intense|forte|atroce|violente)s? (?:douleur|mal)|mal au ventre[^.]{0,20}(?:intense|fort|terrible|atroce)|crampes? (?:intenses?|fortes?)")  # Douleur intense (2/2)
MALAISE_RE = r"malaise|evanoui|perdu connaissance|perte de connaissance|syncope|tourne de l'oeil"  # Malaise ou évanouissement
SAIGN_RE = (r"(?:saignements?|sang|hemorragie)[^.]{0,30}(?:abondant|importan|beaucoup|fort|massi|intense)|"  # Saignements abondants (1/2)
            r"(?:abondants?|importants?|forts?) saignements?|hemorragie|saigne beaucoup|perds? beaucoup de sang")  # Saignements abondants (2/2)
NEG_SYMP_RE = r"aucun (?:de ces )?(?:symptome|signe)|pas de symptome|rien de (?:tout )?ca|aucun de ces"  # Aucun symptôme


def _s(p, n): return re.search(p, n) is not None  # Vrai si le motif p apparaît dans le texte n
def _n(x): return int(x) if x.isdigit() else NOMBRES[x]  # Convertit un nombre (chiffres ou lettres) en entier


# --------------------------------------------------------------------------- #
# 2. Compréhension : délais, oui/non, extraction de faits  # Du texte vers les faits
# --------------------------------------------------------------------------- #
def parse_delai(texte: str, today: date):  # Lit un délai exprimé en langage naturel
    """Retourne (trouvé, nombre de jours | None). None = « je ne sais pas »."""  # Contrat de la fonction
    n = norm(texte)  # Texte normalisé
    if _s(INCONNU_RE, n): return True, None  # « Je ne sais pas » : délai inconnu
    if _s(r"avant[- ]hier", n): return True, 2  # Avant-hier = 2 jours
    if _s(r"\bhier\b", n): return True, 1  # Hier = 1 jour
    if _s(r"aujourd'hui|ce matin|cette nuit|ce soir|cet apres-midi|tout a l'heure|\bce jour\b", n): return True, 0  # Aujourd'hui = 0 jour
    mm = re.search(rf"{_NUM}\s*(?:h|heures?)\b", n)  # Cherche un nombre d'heures
    if mm: return True, _n(mm.group(1)) // 24  # Heures converties en jours entiers
    mm = re.search(rf"{_NUM}\s*(jours?|j|semaines?|sem|mois)\b", n)  # Cherche un nombre de jours, semaines ou mois
    if mm:  # Si trouvé
        v, u = _n(mm.group(1)), mm.group(2)  # Quantité et unité
        return True, v * (7 if u.startswith("sem") else 30 if u == "mois" else 1)  # Conversion en jours
    if _s(r"semaine derniere|semaine passee", n): return True, 7  # La semaine dernière = 7 jours
    if _s(r"mois dernier|mois passe", n): return True, 30  # Le mois dernier = 30 jours
    for nom, idx in JOURS_SEM.items():  # Parcourt les noms de jours
        if _s(rf"\b{nom}\b", n): return True, (today.weekday() - idx) % 7 or 7  # Dernière occurrence de ce jour
    if re.fullmatch(r"\d{1,3}", n): return True, int(n)  # Un nombre seul = un nombre de jours
    return False, None  # Aucun délai compris


def parse_tri(texte: str):  # Lit une réponse oui / non / je ne sais pas
    n = norm(texte)  # Texte normalisé
    cand = [(mm.start(), v) for v, p in ((INCONNU, INCONNU_RE), (OUI, OUI_RE), (NON, NON_RE)) for mm in [re.search(p, n)] if mm]  # Candidats avec leur position
    return min(cand)[1] if cand else None  # Retient la réponse apparue en premier


def parse_test(texte: str):  # Lit le statut d'un test de grossesse
    n = norm(texte)  # Texte normalisé
    if _s(INCONNU_RE, n): return True, "INCONNU"  # Statut inconnu
    if _s(r"invalide|illisible|pas lisible|erreur", n): return True, "INVALIDE"  # Test invalide
    if _s(r"negatif|pas positif", n): return True, "NEGATIF"  # Test négatif
    if _s(r"positif|deux barres|2 barres", n): return True, "POSITIF"  # Test positif
    if _s(r"\baucun\b|\bnon\b|pas (?:encore )?(?:fait|passe)|\brien\b|pas de test", n): return True, "AUCUN"  # Aucun test
    return False, None  # Rien compris


def parse_ce_delai(texte: str):  # Lit le délai de prise de la contraception d'urgence
    n = norm(texte)  # Texte normalisé
    if _s(INCONNU_RE, n): return True, None  # Délai inconnu
    if _s(r"entre 72 et 120|72 ?(?:a|-) ?120", n): return True, "72_120H"  # Entre 72 et 120 heures
    if _s(r"plus de 120|plus de 5 jours", n): return True, "PLUS_120H"  # Plus de 120 heures
    if _s(r"moins de 72|moins de 3 jours|dans les (?:24|48|72)", n): return True, "MOINS_72H"  # Moins de 72 heures
    mm = re.search(rf"{_NUM}\s*(?:h|heures?)\b", n)  # Nombre d'heures
    if mm:  # Si trouvé
        h = _n(mm.group(1))  # Nombre d'heures
        return True, "MOINS_72H" if h <= 72 else "72_120H" if h <= 120 else "PLUS_120H"  # Classe selon les heures
    mm = re.search(rf"{_NUM}\s*jours?\b", n)  # Nombre de jours
    if mm:  # Si trouvé
        j = _n(mm.group(1))  # Nombre de jours
        return True, "MOINS_72H" if j <= 3 else "72_120H" if j <= 5 else "PLUS_120H"  # Classe selon les jours
    return False, None  # Rien compris


def extraire(texte: str, today: date, contexte: dict = None) -> dict:  # Texte libre -> faits
    """Texte libre -> faits (même format que la saisie du moteur). Ne produit jamais « inconnu »."""  # Contrat
    n, out = norm(texte), {}  # Texte normalisé et faits extraits
    # rapport et protection  # Bloc 1
    if _s(NON_RAPPORT_RE, n): out["rapport_a_risque"] = NON  # Aucun rapport déclaré
    elif _s(RAPPORT_RE, n) or _s(DECHIRE_RE, n) and _s(r"capote|preservatif|condom", n): out["rapport_a_risque"] = OUI  # Rapport évoqué
    if _s(NON_PROTEGE_RE, n): out["rapport_non_protege"] = OUI  # Rapport sans protection
    elif _s(PROTEGE_RE, n) and out.get("rapport_a_risque") != NON: out["rapport_non_protege"] = NON  # Rapport protégé
    # incidents  # Bloc 2
    if _s(DECHIRE_RE, n) and _s(r"capote|preservatif|condom", n): out["preservatif_dechire"] = OUI  # Préservatif déchiré
    if _s(GLISSE_RE, n) and _s(r"capote|preservatif|condom", n): out["preservatif_glisse"] = OUI  # Préservatif glissé
    if _s(OUBLI_RE, n): out["oubli_contraception"] = OUI  # Oubli de contraception
    if _s(r"vomi|vomissement", n):  # Vomissements mentionnés
        if _s(CE_RE, n): out["vomissement_apres_ce"] = OUI  # Après la contraception d'urgence
        elif _s(r"pilule", n): out["vomissement_pilule"] = OUI  # Après la pilule habituelle
    if _s(SANS_INCIDENT_RE, n) and not any(out.get(k) == OUI for k in m.INCIDENTS):  # Aucun incident déclaré
        for k in m.INCIDENTS: out[k] = NON  # Tous les incidents à NON
    if any(out.get(k) == OUI for k in ("preservatif_dechire", "preservatif_glisse")) and "rapport_non_protege" not in out:  # Incident de préservatif
        out["rapport_non_protege"] = NON  # Le préservatif était donc utilisé
    if any(out.get(k) == OUI for k in m.INCIDENTS): out["rapport_a_risque"] = OUI  # Un incident implique un rapport
    # contraception d'urgence  # Bloc 3
    if _s(NON_CE_RE, n): out["ce_utilisee"] = NON  # Pas de contraception d'urgence
    elif _s(CE_RE, n): out["ce_utilisee"] = OUI  # Contraception d'urgence prise
    # règles et cycle  # Bloc 4
    if _s(NON_RETARD_RE, n) and not _s(RETARD_RE, n.replace("pas en retard", "")): out["retard_regles"] = NON  # Règles à l'heure
    elif _s(RETARD_RE, n): out["retard_regles"] = OUI  # Règles en retard
    if _s(IRREG_RE, n): out["cycle_regulier"] = NON  # Cycle irrégulier
    elif _s(REG_RE, n): out["cycle_regulier"] = OUI  # Cycle régulier
    # test de grossesse  # Bloc 5
    if _s(AUCUN_TEST_RE, n): out["test_statut"] = "AUCUN"  # Aucun test
    elif "test" in n:  # Un test est mentionné
        ok, v = parse_test(n)  # Lit son statut
        if ok and v not in ("AUCUN", "INCONNU"): out["test_statut"] = v  # Retient positif, négatif ou invalide
    # signes d'alerte  # Bloc 6
    if _s(NEG_SYMP_RE, n):  # Aucun symptôme déclaré
        for k in SYMP: out[k] = False  # Tous les signes à faux
    if _s(DOULEUR_RE, n): out["douleur_abdominale_intense"] = True  # Douleur intense
    if _s(MALAISE_RE, n): out["malaise"] = True  # Malaise
    if _s(SAIGN_RE, n): out["saignements_abondants"] = True  # Saignements abondants
    # dates, rattachées au sujet de chaque proposition  # Bloc 7
    for seg in re.split(r"[.!?;\n,]| et | mais | puis | alors ", n):  # Découpe en propositions
        ok, j = parse_delai(seg, today)  # Cherche un délai dans la proposition
        if not ok or j is None or "retard" in seg or _s(r"pilule|lendemain|urgence", seg):  # Ignore les cas ambigus
            continue  # Passe à la proposition suivante
        if "test" in seg: cle = "date_test"  # Le délai concerne le test
        elif "regle" in seg: cle = "date_regles"  # Le délai concerne les règles
        elif out.get("rapport_a_risque") == OUI or (contexte or {}).get("rapport_a_risque") == OUI or _s(RAPPORT_RE, seg): cle = "date_rapport"  # Le délai concerne le rapport
        else: continue  # Sujet inconnu : on ignore
        out.setdefault(cle, today - timedelta(days=j))  # Enregistre la date sans écraser
    return out  # Faits extraits


_DESC = {("rapport_a_risque", OUI): "un rapport sexuel a eu lieu", ("rapport_a_risque", NON): "aucun rapport à risque",  # Phrases de confirmation (1/6)
         ("rapport_non_protege", OUI): "rapport sans protection", ("rapport_non_protege", NON): "une protection était utilisée",  # (2/6)
         ("preservatif_dechire", OUI): "préservatif déchiré", ("preservatif_glisse", OUI): "préservatif glissé",  # (3/6)
         ("oubli_contraception", OUI): "oubli de contraception", ("vomissement_pilule", OUI): "vomissements après la pilule",  # (4/6)
         ("ce_utilisee", OUI): "contraception d'urgence prise", ("ce_utilisee", NON): "pas de contraception d'urgence",  # (5/6)
         ("vomissement_apres_ce", OUI): "vomissements après la contraception d'urgence",  # (6/6)
         ("retard_regles", OUI): "règles en retard", ("retard_regles", NON): "règles sans retard",  # Règles
         ("cycle_regulier", NON): "cycle irrégulier", ("cycle_regulier", OUI): "cycle régulier",  # Cycle
         ("douleur_abdominale_intense", True): "douleur abdominale intense", ("malaise", True): "malaise",  # Signes d'alerte (1/2)
         ("saignements_abondants", True): "saignements abondants"}  # Signes d'alerte (2/2)
_TESTS = {"POSITIF": "test positif", "NEGATIF": "test négatif", "INVALIDE": "test invalide", "AUCUN": "aucun test"}  # Phrases pour les tests


def _il_y_a(j: int) -> str:  # Formule un délai en français
    return "aujourd'hui" if j == 0 else "hier" if j == 1 else f"il y a {j} jours"  # Aujourd'hui, hier ou « il y a N jours »


def decrire(faits: dict, today: date) -> list:  # Décrit les faits compris en phrases courtes
    out = []  # Liste des phrases
    for k, v in faits.items():  # Parcourt chaque fait
        if k == "date_rapport" and v: out.append(f"rapport : {_il_y_a((today - v).days)}")  # Date du rapport
        elif k == "date_regles" and v: out.append(f"dernières règles : {_il_y_a((today - v).days)}")  # Date des règles
        elif k == "date_test" and v: out.append(f"test : {_il_y_a((today - v).days)}")  # Date du test
        elif k == "test_statut" and v in _TESTS: out.append(_TESTS[v])  # Statut du test
        elif (k, v) in _DESC: out.append(_DESC[(k, v)])  # Autres faits décrits
    return out  # Phrases obtenues


# --------------------------------------------------------------------------- #
# 3. Questions du dialogue (ordre = ordre logique, applicabilité dynamique)  # Scénario de questions
# --------------------------------------------------------------------------- #
TRI = [("Oui", OUI), ("Non", NON), ("Je ne sais pas", INCONNU)]  # Boutons oui / non / inconnu
D_RAPPORT = [("Aujourd'hui", 0), ("Hier", 1), ("Il y a 2 jours", 2), ("Il y a 3 jours", 3), ("Il y a 4 jours", 4),  # Boutons de date du rapport (1/2)
             ("Il y a 5 jours", 5), ("Il y a 1 semaine", 7), ("Plus de 2 semaines", 15), ("Je ne sais pas", None)]  # Boutons de date du rapport (2/2)
D_REGLES = [("Il y a 1 semaine", 7), ("Il y a 2 semaines", 14), ("Il y a 3 semaines", 21), ("Il y a 4 semaines", 28),  # Boutons de date des règles (1/2)
            ("Il y a 5 semaines", 35), ("6 semaines ou plus", 45), ("Je ne sais pas", None)]  # Boutons de date des règles (2/2)
D_TEST = [("Aujourd'hui", 0), ("Hier", 1), ("Il y a 2 jours", 2), ("Il y a 3 jours", 3), ("Il y a 1 semaine", 7),  # Boutons de date du test (1/2)
          ("Il y a 2 semaines", 14), ("Je ne sais pas", None)]  # Boutons de date du test (2/2)
C_TEST = [("Aucun test", "AUCUN"), ("Positif", "POSITIF"), ("Négatif", "NEGATIF"), ("Invalide", "INVALIDE"), ("Je ne sais pas", "INCONNU")]  # Boutons du statut du test
C_CE = [("Moins de 72 h", "MOINS_72H"), ("Entre 72 et 120 h", "72_120H"), ("Plus de 120 h", "PLUS_120H"), ("Je ne sais pas", None)]  # Boutons du délai de contraception d'urgence
SYMP_OPTIONS = [("Douleur abdominale intense", "douleur_abdominale_intense"), ("Malaise ou évanouissement", "malaise"),  # Choix de symptômes (1/2)
                ("Saignements abondants", "saignements_abondants")]  # Choix de symptômes (2/2)


def _q(cle, type_, texte, pourquoi, options=None):  # Fabrique une description de question
    return dict(cle=cle, type=type_, texte=texte, pourquoi=pourquoi, options=options)  # Dictionnaire de la question


QUESTIONS = [  # Liste ordonnée des questions
    _q("rapport_a_risque", "tri", "Un rapport sexuel susceptible d'entraîner une grossesse a-t-il eu lieu ?",  # Question 1
       "Sans rapport à risque, il n'y a pas d'exposition à évaluer."),  # Sa justification
    _q("date_rapport", "date", "Quand a eu lieu le dernier rapport ?",  # Question 2
       "Certaines mesures, comme la contraception d'urgence, ne sont possibles que pendant un nombre limité de jours.", D_RAPPORT),  # Sa justification
    _q("rapport_non_protege", "tri", "Ce rapport a-t-il eu lieu **sans aucune protection** (ni préservatif, ni contraception) ?",  # Question 3
       "C'est le premier critère d'exposition."),  # Sa justification
    _q("preservatif_dechire", "tri", "Le préservatif s'est-il **déchiré** ?", "Une rupture est un incident de contraception."),  # Question 4
    _q("preservatif_glisse", "tri", "Le préservatif a-t-il **glissé** ou s'est-il retiré pendant le rapport ?", "Un glissement est un incident de contraception."),  # Question 5
    _q("oubli_contraception", "tri", "Y a-t-il eu un **oubli ou un retard** de pilule, de patch ou d'injection ?", "Un oubli réduit l'efficacité de la contraception."),  # Question 6
    _q("vomissement_pilule", "tri", "Avez-vous **vomi dans les 3 heures** suivant la prise de votre pilule ?", "Des vomissements peuvent empêcher l'absorption de la pilule."),  # Question 7
    _q("ce_utilisee", "tri", "Avez-vous pris une **contraception d'urgence** (pilule du lendemain) ?", "Cela change les conseils de suivi."),  # Question 8
    _q("ce_delai", "choix", "Combien de temps après le rapport l'avez-vous prise ?", "Une prise tardive peut être moins efficace.", C_CE),  # Question 9
    _q("vomissement_apres_ce", "tri", "Avez-vous **vomi** après l'avoir prise ?", "Une dose vomie peut devoir être renouvelée."),  # Question 10
    _q("retard_regles", "tri", "Vos règles ont-elles du **retard** ?", "Un retard est un signe qui justifie un test de grossesse."),  # Question 11
    _q("cycle_regulier", "tri", "Votre cycle est-il habituellement **régulier** ?", "Avec un cycle irrégulier, un retard est plus difficile à interpréter."),  # Question 12
    _q("date_regles", "date", "Quand ont commencé vos **dernières règles** ?", "Cela aide à situer un éventuel retard.", D_REGLES),  # Question 13
    _q("test_statut", "choix", "Avez-vous fait un **test de grossesse** ?", "Le résultat et la date du test changent les recommandations.", C_TEST),  # Question 14
    _q("date_test", "date", "Quand avez-vous fait ce test ?", "Un test fait trop tôt après le rapport peut être faussement négatif.", D_TEST),  # Question 15
    _q("symptomes", "symptomes", "Dernière question : ressentez-vous actuellement l'un de ces signes ?",  # Question 16
       "Ces signes nécessitent une prise en charge médicale urgente."),  # Sa justification
]  # Fin de la liste


def _applicable(cle, s):  # Dit si une question a encore un sens selon les réponses déjà données
    rap, prot = s.get("rapport_a_risque"), s.get("rapport_non_protege")  # Réponses clés
    if cle in ("date_rapport", "rapport_non_protege", "ce_utilisee"): return rap == OUI  # Seulement s'il y a eu un rapport
    if cle in m.INCIDENTS: return rap == OUI and prot == NON and not any(s.get(k) == OUI for k in m.INCIDENTS)  # Incidents : rapport protégé et aucun incident déjà connu
    if cle in ("ce_delai", "vomissement_apres_ce"): return rap == OUI and s.get("ce_utilisee") == OUI  # Seulement si contraception d'urgence prise
    if cle == "cycle_regulier": return s.get("retard_regles") == OUI  # Seulement en cas de retard
    if cle == "date_test": return s.get("test_statut") in ("POSITIF", "NEGATIF", "INVALIDE")  # Seulement si un test a été fait
    return True  # Les autres questions s'appliquent toujours


def _repondu(q, s): return SYMP[0] in s if q["cle"] == "symptomes" else q["cle"] in s  # Vrai si la question a déjà reçu une réponse


def prochaine_question(s):  # Trouve la prochaine question utile
    return next((q for q in QUESTIONS if _applicable(q["cle"], s) and not _repondu(q, s)), None)  # Première question applicable sans réponse


def progression(s) -> float:  # Mesure l'avancement du questionnaire (0 à 1)
    app = [q for q in QUESTIONS if _applicable(q["cle"], s)]  # Questions applicables
    return sum(_repondu(q, s) for q in app) / max(len(app), 1)  # Part de questions répondues


# --------------------------------------------------------------------------- #
# 4. Gestionnaire de dialogue  # Conduite de la conversation
# --------------------------------------------------------------------------- #
ACCUEIL = ("Bonjour, je suis votre assistant d'orientation. **Racontez-moi votre situation avec vos propres mots**, à l'écrit ou à la voix : "  # Message d'accueil (1/2)
           "je repère l'essentiel, puis je ne vous poserai que les questions utiles. Vous pouvez aussi simplement répondre aux questions une par une.")  # Message d'accueil (2/2)
ALERTE = ("**Ce que vous décrivez peut nécessiter une prise en charge urgente.** Une douleur abdominale intense, un malaise ou des saignements "  # Message d'alerte (1/2)
          "abondants imposent de vous rendre sans attendre dans un service d'urgence ou un centre de santé. Je poursuis l'analyse, "  # Message d'alerte (2/3)
          "mais n'attendez pas ma conclusion pour consulter.")  # Message d'alerte (3/3)


def en_clair(t: str) -> str:  # Version lisible à voix haute d'un texte
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t.replace("**", "").replace("•", ""))).strip()  # Retire gras, puces et balises


class Dialogue:  # Une conversation avec l'utilisateur
    def __init__(self, today: date = None):  # Crée la conversation
        self.today = today or date.today()  # Date du jour de référence
        self.epoch = 0  # Compteur de conversations (sert à l'interface pour savoir quand tout redessiner)
        self.reset()  # Démarre une conversation vierge

    # -- état ---------------------------------------------------------------- #  # Gestion de l'état
    def reset(self):  # Efface tout et recommence
        self.epoch += 1  # Nouvelle conversation
        self.saisie, self.question, self.phase = {}, None, "accueil"  # Faits, question en cours, phase
        self.titre_demo = None  # Titre du cas de démonstration chargé (None si conversation libre)
        self.res, self.alertes, self.messages = None, set(), []  # Résultat, alertes déjà données, messages
        self.bot(ACCUEIL)  # Premier message de l'assistant

    def bot(self, texte, kind="texte", parle=None):  # Ajoute un message de l'assistant
        self.messages.append(dict(role="bot", kind=kind, texte=texte, parle=parle or en_clair(texte)))  # Message avec version parlée

    def user(self, texte):  # Ajoute un message de l'utilisateur
        self.messages.append(dict(role="user", kind="texte", texte=texte, parle=""))  # Message utilisateur

    def _date(self, j): return None if j is None else self.today - timedelta(days=j)  # Convertit « il y a j jours » en date

    def chips(self):  # Donne les réponses rapides de la question en cours
        q = self.question  # Question courante
        if not q or self.phase != "questions": return None  # Aucune réponse rapide hors questionnaire
        return TRI if q["type"] == "tri" else "multi" if q["type"] == "symptomes" else q["options"]  # Oui/non, choix multiple ou options

    def contenu(self) -> bool:  # Dit si la conversation contient autre chose que l'accueil
        return bool(self.titre_demo) or any(x["role"] == "user" for x in self.messages)  # Un message utilisateur ou un cas chargé

    def titre(self) -> str:  # Titre court pour la liste des conversations précédentes
        if self.titre_demo: return self.titre_demo  # Cas de démonstration : son propre titre
        for x in self.messages:  # Parcourt les messages dans l'ordre
            if x["role"] == "user":  # Premier message de l'utilisateur
                t = re.sub(r"\s+", " ", x["texte"]).strip()  # Espaces normalisés
                return t if len(t) <= 44 else t[:43].rstrip() + "…"  # Tronqué avec points de suspension
        return "Nouvelle conversation"  # Conversation encore vierge

    # -- entrées ------------------------------------------------------------- #  # Réception des messages
    def recevoir(self, texte: str):  # Traite un message écrit ou dicté
        texte = (texte or "").strip()  # Nettoie le texte
        if not texte: return  # Ignore un message vide
        self.user(texte)  # Enregistre le message
        n = norm(texte)  # Version normalisée
        if re.fullmatch(r"(recommencer|reinitialiser|nouvelle (?:evaluation|conversation)|reset)[ !.]*", n):  # Commande de remise à zéro
            self.reset(); return  # Recommence
        if re.fullmatch(r"(bonjour|salut|bonsoir|coucou|hello|hey)[ !.]*", n):  # Simple salutation
            self.bot("Bonjour ! Décrivez-moi ce qui vous amène, ou dites « questions » pour que je vous guide pas à pas.")  # Invitation
            return  # Fin
        if re.fullmatch(r"(merci|merci beaucoup|ok merci)[ !.]*", n):  # Remerciement
            self.bot("Avec plaisir. Prenez soin de vous, et n'hésitez pas à consulter un professionnel de santé si vous avez un doute.")  # Réponse polie
            return  # Fin
        if self.question and re.fullmatch(r"(pourquoi|pourquoi cette question|a quoi ca sert)[ ?]*", n):  # Demande de justification
            self.bot(self.question["pourquoi"] + "\n\n" + self.question["texte"]); return  # Explique puis repose la question
        if self.phase == "questions" and re.fullmatch(r"(analyser|analyse|terminer|stop|ca suffit|resultat)[ !.]*", n):  # Demande d'arrêter les questions
            self._analyser(); return  # Lance l'analyse
        direct = self._reponse_directe(texte)  # Tente de lire une réponse à la question en cours
        extr = extraire(texte, self.today, self.saisie if self.phase == "resultat" else None)  # Extrait aussi les faits du texte libre
        if direct is not None and (len(n.split()) <= 8 or not extr):  # Réponse courte et directe
            extra = {k: v for k, v in extr.items() if k not in self.saisie and k not in direct}  # Faits supplémentaires nouveaux
            self._traiter(direct, extra, texte_ok=True)  # Applique la réponse et les extras
        else:  # Texte libre
            self._traiter({}, extr, texte_ok=bool(extr) or self.phase == "accueil", premier=self.phase == "accueil")  # Applique les faits extraits

    def repondre(self, libelle: str):  # Réponse donnée par un bouton
        """Réponse par bouton (chip)."""  # Contrat
        q, ch = self.question, self.chips()  # Question et boutons actuels
        if not q or not isinstance(ch, list): return  # Rien à faire sans boutons
        val = next((v for l, v in ch if l == libelle), "?")  # Valeur associée au bouton
        if val == "?": return  # Bouton inconnu
        self.user(libelle)  # Affiche la réponse comme message
        if q["type"] == "date": val = self._date(val)  # Convertit en date
        self._traiter({q["cle"]: val}, {}, texte_ok=True)  # Applique la réponse

    def repondre_symptomes(self, selection):  # Réponse multiple sur les symptômes
        self.user(", ".join(selection) if selection else "Aucun de ces signes")  # Affiche le choix
        cles = {c for l, c in SYMP_OPTIONS if l in selection}  # Symptômes cochés
        self._traiter({k: (k in cles) for k in SYMP}, {}, texte_ok=True)  # Applique oui/non pour chaque symptôme

    def charger_saisie(self, saisie: dict, titre: str):  # Charge un cas de démonstration
        self.reset()  # Nouvelle conversation
        self.titre_demo = titre  # Retient le titre pour l'historique des conversations
        self.bot(f"Cas de démonstration chargé : **{titre}**.")  # Annonce le cas
        self.saisie = dict(saisie)  # Injecte les faits du scénario
        self._analyser()  # Lance directement l'analyse

    # -- compréhension de la réponse à la question en cours ------------------- #  # Lecture des réponses
    def _reponse_directe(self, texte):  # Lit le texte comme réponse à la question posée
        q = self.question  # Question courante
        if not q or self.phase != "questions": return None  # Pas de question en cours
        t, c = q["type"], q["cle"]  # Type et clé de la question
        if t == "tri":  # Question oui / non
            v = parse_tri(texte)  # Lit oui, non ou inconnu
            return None if v is None else {c: v}  # Résultat éventuel
        if t == "date":  # Question de date
            ok, j = parse_delai(texte, self.today)  # Lit le délai
            return {c: self._date(j)} if ok else None  # Résultat éventuel
        if t == "choix":  # Question à choix
            ok, v = parse_test(texte) if c == "test_statut" else parse_ce_delai(texte)  # Lit le choix
            return {c: v} if ok else None  # Résultat éventuel
        ex = extraire(texte, self.today)  # Question sur les symptômes : extrait
        if any(ex.get(k) for k in SYMP): return {k: bool(ex.get(k)) for k in SYMP}  # Au moins un signe cité
        if _s(r"\b(non|aucun|aucune|rien|pas de|ras)\b", norm(texte)): return {k: False for k in SYMP}  # Aucun signe
        return None  # Non compris

    # -- cœur du dialogue ------------------------------------------------------ #  # Logique centrale
    def _traiter(self, direct, extra, texte_ok, premier=False):  # Applique les nouveaux faits
        self.saisie.update(direct)  # Enregistre la réponse directe
        self.saisie.update(extra)  # Enregistre les faits supplémentaires
        if extra:  # Si des faits ont été extraits
            self.bot("J'ai bien noté : " + " ; ".join(decrire(extra, self.today)) + ".")  # Confirme ce qui a été compris
        actifs = {k for k in SYMP if self.saisie.get(k) is True}  # Signes d'alerte présents
        if actifs - self.alertes:  # Nouveau signe d'alerte
            self.alertes |= actifs  # Mémorise l'alerte
            self.bot(ALERTE, kind="alerte")  # Affiche l'alerte immédiate
        if not texte_ok and not direct:  # Rien compris
            rappel = f"\n\n{self.question['texte']}" if self.question and self.phase == "questions" else ""  # Rappel de la question
            self.bot("Je n'ai pas bien compris. Vous pouvez répondre avec les boutons, ou reformuler simplement." + rappel  # Cas : en questionnaire
                     if self.phase == "questions" else  # Sinon
                     "Je n'ai pas relevé de nouvelle information. Dites-moi ce qui est à corriger, par exemple « en fait, c'était hier », ou lancez une nouvelle évaluation."  # Cas : après résultat
                     if self.phase == "resultat" else "Je n'ai pas bien compris, pouvez-vous reformuler ?")  # Cas : accueil
            return  # On s'arrête là
        if premier and not extra:  # Premier message sans fait détecté
            self.bot("Merci de m'en parler, je comprends que ce soit une source d'inquiétude. Je vais vous poser quelques questions précises.")  # Message d'empathie
        self._suite()  # Passe à la suite

    def _suite(self):  # Pose la prochaine question ou analyse
        q = prochaine_question(self.saisie)  # Prochaine question utile
        if q:  # Il en reste une
            self.phase, self.question = "questions", q  # Mode questionnaire
            self.bot(q["texte"])  # Pose la question
        else:  # Plus de questions
            self._analyser()  # Lance l'analyse

    def _analyser(self):  # Appelle le moteur et présente le résultat
        self.question = None  # Plus de question en cours
        res = m.analyser(dict(self.saisie), self.today)  # Raisonnement du système expert
        self.res, self.phase = res, "resultat"  # Mémorise le résultat
        if res.bloque:  # Incohérence détectée
            self.bot("Je relève une incohérence dans les informations : " + " ".join(res.erreurs) +  # Explique les erreurs
                     "\n\nPouvez-vous me dire ce qu'il faut corriger ?")  # Demande une correction
            return  # Fin
        self.bot("Merci, j'ai ce qu'il me faut. Voici mon analyse.")  # Introduction du résultat
        parle = " ".join(f"{r['titre']}. {r['texte']}" for r in res.recos) or "Aucune conclusion ne peut être tirée."  # Version parlée du résultat
        self.bot("", kind="resultat", parle=parle)  # Message spécial portant le résultat
        self.messages[-1]["res"] = res  # Attache le résultat à ce message
        self.bot("Si une information est inexacte, dites-le-moi (par exemple « en fait, c'était avant-hier ») et je relance l'analyse.")  # Invite à corriger
