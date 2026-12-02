# -*- coding: utf-8 -*-  # Encodage du fichier : UTF-8 pour les accents
"""
Rendu HTML de l'interface : transforme les objets du moteur en blocs HTML propres.

Aucune emoji : toutes les icônes sont des symboles vectoriels (jeu Lucide) définis une seule
fois dans le « sprite » de composant_chat/index.html et appelés ici avec <use href="#i-nom">.
"""  # Fin de la description du module
from __future__ import annotations  # Autorise les annotations de types modernes

import html  # Échappement des caractères spéciaux (sécurité XSS)
import json  # Export de la base de règles
import re  # Mise en forme du texte (gras)
import textwrap  # Découpe des libellés longs en lignes
from functools import lru_cache  # Mémorisation des pages statiques (calculées une seule fois)

import moteur as m  # Moteur du système expert
import scenarios as sc  # Scénarios de test (pages Accueil, Tests et À propos)

NIVEAUX = {"urgence": "Urgent", "rapide": "Avis rapide conseillé", "attention": "À planifier",  # Libellés des niveaux (1/2)
           "info": "À compléter", "ok": "Aucune exposition identifiée"}  # Libellés des niveaux (2/2)
ICONE_NIVEAU = {"urgence": "alert", "rapide": "clock", "attention": "activity", "info": "info", "ok": "check-circle"}  # Icône de chaque niveau


def ic(nom: str, cls: str = "") -> str:  # Génère une icône vectorielle
    return f'<svg class="ic {cls}" aria-hidden="true"><use href="#i-{nom}"/></svg>'  # Référence au sprite SVG


def fmt(t: str) -> str:  # Met en forme un texte du bot (gras et paragraphes)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", html.escape(t))  # **gras** devient <strong>
    return "".join(f"<p>{p.replace(chr(10), '<br>')}</p>" for p in t.split("\n\n") if p.strip())  # Un <p> par paragraphe


def message_html(msg: dict) -> str:  # Génère le HTML d'un message simple
    if msg["role"] == "user":  # Message de l'utilisateur
        return "<p>" + html.escape(msg["texte"]).replace("\n", "<br>") + "</p>"  # Texte échappé
    if msg["kind"] == "alerte":  # Message d'alerte médicale
        return f'<div class="callout callout-urgence" role="alert">{ic("alert")}<div>{fmt(msg["texte"])}</div></div>'  # Bloc d'alerte
    return fmt(msg["texte"])  # Message de l'assistant


# --------------------------------------------------------------------------- #
# Résultat : cartes de recommandation  # Bloc principal d'un résultat
# --------------------------------------------------------------------------- #
ECHELLE = ["ok", "info", "attention", "rapide", "urgence"]  # Niveaux d'orientation, du plus calme au plus pressant


def echelle(niveau: str) -> str:  # Jauge à cinq segments : niveau d'ORIENTATION (jamais une probabilité)
    rang = ECHELLE.index(niveau) + 1  # Rang du niveau (1 à 5)
    segs = "".join(f'<li class="seg{" on" if i < rang else ""}"></li>' for i in range(5))  # Segments allumés jusqu'au niveau
    return f'<ol class="echelle echelle-{niveau}" role="img" aria-label="Niveau d\'orientation : {NIVEAUX[niveau]} ({rang} sur 5)">{segs}</ol>'  # Jauge accessible


def cartes(res) -> str:  # Synthèse d'orientation d'un résultat
    niveau = res.recos[0]["niveau"] if res.recos else "info"  # Niveau le plus élevé
    h = (f'<section class="synthese synthese-{niveau}" aria-label="Synthèse d\'orientation">'  # Ouverture de la synthèse
         f'<header class="synthese-tete"><div><p class="synthese-titre">Synthèse d\'orientation</p>'  # Titre de la synthèse
         f'<span class="badge badge-{niveau}">{ic(ICONE_NIVEAU[niveau])}{NIVEAUX[niveau]}</span></div>{echelle(niveau)}</header>')  # Pastille et jauge
    for r in res.recos:  # Pour chaque recommandation
        regles = "".join(f'<span class="regle" title="Règle {i}">{i}</span>' for i in r["regles"])  # Pastilles des règles
        alerte = ' role="alert"' if r["niveau"] == "urgence" else ""  # Les urgences sont annoncées par les lecteurs d'écran
        h += (f'<article class="carte carte-{r["niveau"]}"{alerte}><div class="carte-ic">{ic(ICONE_NIVEAU[r["niveau"]])}</div>'  # Icône de la carte
              f'<div class="carte-corps"><h3>{html.escape(r["titre"])}</h3><p>{html.escape(r["texte"])}</p>'  # Titre et texte
              f'<div class="regles">{regles}</div></div></article>')  # Règles à l'origine
    if not res.recos:  # Aucune recommandation
        h += f'<article class="carte carte-info"><div class="carte-ic">{ic("info")}</div><div class="carte-corps"><p>Aucune conclusion ne peut être tirée des informations fournies.</p></div></article>'  # Carte neutre
    for n in res.notes:  # Notes d'information
        h += f'<article class="carte carte-info"><div class="carte-ic">{ic("info")}</div><div class="carte-corps"><p>{html.escape(n)}</p></div></article>'  # Carte de note
    for w in res.avertissements:  # Avertissements
        h += f'<article class="carte carte-rapide"><div class="carte-ic">{ic("alert")}</div><div class="carte-corps"><p>{html.escape(w)}</p></div></article>'  # Carte d'avertissement
    h += (f'<footer class="synthese-pied"><p>{ic("shield")}Orientation informatique : ce n\'est ni un diagnostic, ni une probabilité de grossesse.</p>'  # Rappel permanent
          f'<button class="btn btn-discret" type="button" data-action="copier-synthese">{ic("copy")}<span>Copier la synthèse</span></button></footer></section>')  # Copie
    return h  # HTML de la synthèse


def accordeon(titre: str, corps: str) -> str:  # Section repliable
    return (f'<details class="acc"><summary><span>{html.escape(titre)}</span>{ic("chevron", "acc-chevron")}</summary>'  # En-tête cliquable
            f'<div class="acc-corps">{corps}</div></details>')  # Contenu


def explication(res) -> str:  # Règles déclenchées, expliquées
    h = ""  # Contenu HTML
    for e in m.expliquer(res.trace):  # Pour chaque règle déclenchée
        sit = "".join(f"<li>{html.escape(x)}</li>" for x in e["situation"])  # Situation constatée
        deja = "" if e["nouveau"] else " · conclusion déjà établie"  # Mention de redondance
        h += (f'<div class="regle-bloc"><div class="regle-tete"><span class="regle">{e["regle"]}</span>'  # Identifiant de la règle
              f'<span class="discret">cycle {e["cycle"]}{deja}</span></div>'  # Cycle d'inférence
              f'<p class="etiquette">Situation constatée</p><ul>{sit}</ul>'  # Situation
              f'<p class="etiquette">Conclusion</p><p>{html.escape(e["conclusion"])}</p></div>')  # Conclusion
    return h  # HTML des explications


def faits_html(res) -> str:  # Faits retenus (vrais, écartés, inconnus)
    b = res.base_saisie  # Base de faits de départ
    vrais = [f for f, v in b.valeurs.items() if v and b.origine[f] in ("saisie", "calcul") and not f.startswith("inconnu_")]  # Faits vrais
    faux = [f for f, v in b.valeurs.items() if v is False and b.origine[f] in ("saisie", "calcul")]  # Faits écartés
    h = "".join(f'<span class="pastille pastille-ok">{html.escape(m.LIBELLES.get(f, f))}</span>' for f in vrais)  # Pastilles vertes
    h += "".join(f'<span class="pastille pastille-non">{html.escape(m.LIBELLES.get(f, f))} : non</span>' for f in faux)  # Pastilles rouges
    h += "".join(f'<span class="pastille pastille-inc">{html.escape(m.LIBELLES.get(f, f))} : inconnu</span>' for f in sorted(b.inconnus))  # Pastilles orange
    h = h or '<span class="pastille">Aucun fait</span>'  # Cas vide
    return h + '<p class="discret">Vert : vrai. Rouge : écarté (réponse non). Orange : inconnu. Une information inconnue ne déclenche jamais de règle.</p>'  # Légende


# --------------------------------------------------------------------------- #
# Graphe d'inférence en SVG (mise en page par niveaux, sans bibliothèque externe)  # Chaînage avant visualisé
# --------------------------------------------------------------------------- #
def graphe_svg(res) -> str:  # Dessine le graphe faits -> règles -> conclusions
    if not res.trace: return ""  # Rien à dessiner sans règle
    base, noeuds, aretes = res.base_finale, {}, []  # Base finale, nœuds et arêtes
    for d in res.trace:  # Pour chaque règle déclenchée
        r = d.regle  # La règle
        noeuds[r.id] = {"label": r.id, "kind": "regle"}  # Nœud de la règle
        for l in r.si:  # Pour chaque prémisse
            f = l.lstrip("!")  # Nom du fait
            deduit = base.origine.get(f, "saisie") not in ("saisie", "calcul")  # Fait déduit ou saisi ?
            noeuds.setdefault(f, {"label": m.LIBELLES.get(f, f), "kind": "deduit" if deduit else "saisi"})  # Nœud du fait
            aretes.append((f, r.id, l.startswith("!")))  # Arête fait -> règle
        noeuds.setdefault(r.alors, {"label": m.LIBELLES.get(r.alors, r.alors), "kind": "deduit"})  # Nœud de la conclusion
        aretes.append((r.id, r.alors, False))  # Arête règle -> conclusion
    niv = {k: 0 for k in noeuds}  # Niveau de chaque nœud
    for _ in range(len(noeuds) + 1):  # Relaxation (longest path)
        for s, t, _neg in aretes:  # Pour chaque arête
            niv[t] = max(niv[t], niv[s] + 1)  # Un nœud est au moins un niveau après sa source
    COL, PAD, LH = 270, 16, 16  # Largeur de colonne, marge, hauteur de ligne de texte
    geo, hauteurs = {}, {}  # Géométrie des nœuds et hauteur cumulée par niveau
    for k, n in noeuds.items():  # Pour chaque nœud
        lignes = [n["label"]] if n["kind"] == "regle" else textwrap.wrap(n["label"], 27) or [n["label"]]  # Lignes de texte
        w = 56 if n["kind"] == "regle" else 220  # Largeur du nœud
        h = 30 if n["kind"] == "regle" else LH * len(lignes) + 16  # Hauteur du nœud
        y = hauteurs.get(niv[k], PAD)  # Ordonnée courante du niveau
        geo[k] = (niv[k] * COL + PAD + (220 - w) // 2, y, w, h, lignes)  # Position et taille
        hauteurs[niv[k]] = y + h + 14  # Prochaine ordonnée du niveau
    W = (max(niv.values()) + 1) * COL + PAD  # Largeur totale
    H = max(hauteurs.values()) + PAD  # Hauteur totale
    svg = [f'<svg class="graphe" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Graphe d\'inférence">']  # Ouverture du SVG
    for s, t, neg in aretes:  # Dessine d'abord les arêtes
        x1, y1 = geo[s][0] + geo[s][2], geo[s][1] + geo[s][3] / 2  # Sortie à droite de la source
        x2, y2 = geo[t][0], geo[t][1] + geo[t][3] / 2  # Entrée à gauche de la cible
        dx = max((x2 - x1) / 2, 24)  # Courbure de la liaison
        svg.append(f'<path class="g-arete{" g-neg" if neg else ""}" d="M{x1:.0f},{y1:.0f} C{x1 + dx:.0f},{y1:.0f} {x2 - dx:.0f},{y2:.0f} {x2:.0f},{y2:.0f}"/>')  # Courbe de Bézier
    for k, n in noeuds.items():  # Puis les nœuds
        x, y, w, h, lignes = geo[k]  # Géométrie du nœud
        svg.append(f'<g class="g-noeud g-{n["kind"]}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{8 if n["kind"] != "regle" else 15}"/>')  # Rectangle
        top = y + h / 2 - LH * (len(lignes) - 1) / 2 + 4  # Ordonnée de la première ligne de texte
        for i, ligne in enumerate(lignes):  # Pour chaque ligne
            svg.append(f'<text x="{x + w / 2:.0f}" y="{top + i * LH:.0f}" text-anchor="middle">{html.escape(ligne)}</text>')  # Ligne centrée
        svg.append("</g>")  # Fin du nœud
    svg.append("</svg>")  # Fermeture du SVG
    stats = res.stats  # Statistiques du chaînage avant
    legende = (f'<p class="discret">{stats["cycles"]} cycles · {stats["evaluations"]} règles évaluées · '  # Statistiques (1/2)
               f'{stats["declenchees"]} déclenchées. Gris : faits saisis. Teinté : faits déduits. Foncé : règles.</p>')  # Statistiques (2/2)
    return '<div class="graphe-zone">' + "".join(svg) + "</div>" + legende  # Zone défilable + légende


# --------------------------------------------------------------------------- #
# Démonstration par chaînage arrière  # Preuves à rebours
# --------------------------------------------------------------------------- #
def _arbre(p) -> str:  # Rend un nœud de preuve en liste imbriquée
    cls = {m.PROUVE: "st-ok", m.NON_PROUVE: "st-non", m.INDETERMINE: "st-inc"}[p.statut]  # Classe de couleur
    icone = {m.PROUVE: "check-circle", m.NON_PROUVE: "x-circle", m.INDETERMINE: "help"}[p.statut]  # Icône du statut
    fait = p.litteral.lstrip("!")  # Nom du fait
    lib = html.escape(("NON : " if p.litteral.startswith("!") else "") + m.LIBELLES.get(fait, fait))  # Libellé
    if p.nature != "deduit":  # Feuille de l'arbre
        suffixe = {"fait_saisi": "fait de la base", "fait_inconnu": "information inconnue", "cycle": "cycle évité"}[p.nature]  # Nature
        return f'<li><span class="{cls}">{ic(icone)}{lib}</span> <span class="discret">({suffixe})</span></li>'  # Feuille
    h = f'<li><span class="{cls}">{ic(icone)}{lib}</span> <span class="discret">(à déduire)</span><ul>'  # Nœud déduit
    for r, st, sous in p.essais:  # Pour chaque règle essayée
        etat = {m.PROUVE: "applicable", m.NON_PROUVE: "réfutée", m.INDETERMINE: "indéterminée"}[st]  # Libellé d'état
        cl = {m.PROUVE: "st-ok", m.NON_PROUVE: "st-non", m.INDETERMINE: "st-inc"}[st]  # Classe d'état
        h += f'<li><span class="regle">{r.id}</span> <span class="{cl}">{etat}</span><ul>' + "".join(_arbre(q) for q in sous) + "</ul></li>"  # Règle et ses prémisses
    return h + "</ul></li>"  # Fermeture du nœud


def preuves_html(res) -> str:  # Sélecteur de but + une démonstration par but
    options = "".join(f'<option value="{k}">{html.escape(v)}</option>' for k, v in m.OBJECTIFS.items())  # Options du sélecteur
    h = f'<label class="champ"><span>But à démontrer</span><select class="select" data-role="but">{options}</select></label>'  # Sélecteur
    for i, but in enumerate(m.OBJECTIFS):  # Pour chaque but
        preuve, st = m.demontrer(but, res.base_saisie)  # Démonstration à rebours
        verdict = {m.PROUVE: ("ok", "But démontré"), m.NON_PROUVE: ("non", "Non démontré : toutes les règles sont réfutées"),  # Verdicts (1/2)
                   m.INDETERMINE: ("inc", "Indéterminé : des informations manquent")}[preuve.statut]  # Verdicts (2/2)
        manq = m.informations_manquantes(preuve)  # Informations manquantes
        manq_html = ('<p><strong>Informations qui permettraient de conclure :</strong> '  # Liste des manques (1/2)
                     + " · ".join(html.escape(m.LIBELLES.get(f, f)) for f in manq) + "</p>") if manq else ""  # Liste des manques (2/2)
        h += (f'<div class="but-bloc" data-but="{but}"{"" if i == 0 else " hidden"}>'  # Bloc de ce but (visible pour le premier)
              f'<p><span class="pastille pastille-{verdict[0]}">{verdict[1]}</span> '  # Verdict
              f'<span class="discret">{st["regles_examinees"]} règles examinées · {st["faits_consultes"]} faits consultés · profondeur {st["profondeur"]}</span></p>'  # Statistiques
              f'<ul class="arbre">{_arbre(preuve)}</ul>{manq_html}</div>')  # Arbre et manques
    return h  # HTML des preuves


def html_resultat(res, complet: bool = True) -> str:  # Résultat complet d'une analyse
    h = f'<div class="resultat">{cartes(res)}</div>'  # Cartes de recommandations
    if complet and not res.bloque:  # Détails seulement pour le dernier résultat
        h += ('<div class="details-zone">'  # Zone des détails
              + accordeon("Pourquoi ces conclusions : les règles déclenchées", explication(res))  # Règles déclenchées
              + accordeon("Ce que j'ai retenu de votre situation", faits_html(res))  # Faits retenus
              + accordeon("Graphe d'inférence (chaînage avant)", graphe_svg(res))  # Graphe
              + accordeon("Démonstration à rebours (chaînage arrière)", preuves_html(res))  # Chaînage arrière
              + "</div>")  # Fin de la zone
    return h  # HTML du résultat


# --------------------------------------------------------------------------- #
# Pages secondaires  # Accueil, guide, base de connaissances, tests, à propos
# --------------------------------------------------------------------------- #
def _tete(titre: str, desc: str, actions: str = "") -> str:  # En-tête commun des pages
    return (f'<header class="page-tete"><div><h1>{html.escape(titre)}</h1><p class="chapeau">{desc}</p></div>'  # Titre et chapeau
            f'{"<div class=page-actions>" + actions + "</div>" if actions else ""}</header>')  # Actions éventuelles


def kb_json() -> str:  # Base de connaissances en JSON
    d = {"regles": [{"id": r.id, "si": list(r.si), "alors": r.alors, "note": r.note} for r in m.REGLES], "faits": m.LIBELLES}  # Données exportables
    return json.dumps(d, ensure_ascii=False, indent=2)  # JSON lisible


# ----- Accueil ----- #
def _maillon(prem: list, regle: str, concl: str) -> str:  # Une ligne « faits -> règle -> conclusion » de l'exemple d'accueil
    p = "".join(f'<span class="pastille pastille-fait">{html.escape(m.LIBELLES[f])}</span>' for f in prem)  # Faits de départ
    return (f'<li class="maillon"><div class="maillon-faits">{p}</div>'  # Faits
            f'<div class="maillon-regle"><span class="regle">{regle}</span></div>'  # Règle appliquée
            f'<div class="maillon-concl">{ic("check")}<span>{html.escape(m.LIBELLES[concl])}</span></div></li>')  # Conclusion


@lru_cache(maxsize=1)  # Page statique : calculée une seule fois
def html_accueil() -> str:  # Page « Accueil »
    regles = {r.id: r for r in m.REGLES}  # Index des règles par identifiant
    chaine = (_maillon(["preservatif_dechire"], "R2", regles["R2"].alors)  # Étape 1 : rupture -> incident
              + _maillon(["incident_contraceptif", "rapport_a_risque"], "R3", regles["R3"].alors)  # Étape 2 : incident -> évaluation
              + _maillon(["evaluation_risque_necessaire"], "R11", regles["R11"].alors)  # Étape 3 : évaluation -> exposition
              + _maillon(["exposition_potentielle", "rapport_recent"], "R4", regles["R4"].alors))  # Étape 4 : exposition récente -> orientation rapide
    obl = [x for x in sc.SCENARIOS if x["obligatoire"]]  # Les six scénarios du cahier des charges
    scn = "".join(f'<button class="scn" type="button" data-demo="{x["id"]}"><span class="regle">{x["id"]}</span>'  # Identifiant du scénario
                  f'<span class="scn-txt"><strong>{html.escape(x["titre"])}</strong><span>{html.escape(x["desc"])}</span></span>{ic("chevron-right")}</button>' for x in obl)  # Titre et description
    return (  # Assemble le HTML de la page
        '<section class="hero"><div class="hero-texte">'  # Bloc d'ouverture
        '<h1 class="hero-titre">Évaluer une situation à risque et savoir vers qui se tourner.</h1>'  # Titre principal
        '<p class="hero-sous">Décrivez ce qui s\'est passé avec vos propres mots, à l\'écrit ou à la voix. Le système applique des règles explicites, '  # Sous-titre (1/2)
        'justifie chaque conclusion et vous oriente sans jamais poser de diagnostic.</p>'  # Sous-titre (2/2)
        f'<div class="hero-actions"><button class="btn btn-primaire btn-grand" type="button" data-action="demarrer">{ic("chat")}<span>Commencer une évaluation</span></button>'  # Appel à l'action principal
        f'<button class="btn btn-grand" type="button" data-goto="guide">{ic("life-buoy")}<span>Lire le guide d\'utilisation</span></button></div>'  # Appel secondaire
        f'<ul class="garanties"><li>{ic("check")}Raisonnement 100 % local</li><li>{ic("check")}Aucune donnée enregistrée</li><li>{ic("check")}Sans IA générative</li></ul></div>'  # Garanties vérifiables
        f'<aside class="hero-preuve" aria-label="Exemple de raisonnement"><div class="preuve-tete">{ic("git-branch")}<div><strong>Exemple de raisonnement</strong>'  # En-tête de l\'exemple
        '<span>Chaînage avant sur un préservatif déchiré, rapport de moins de 5 jours</span></div></div>'  # Légende de l'exemple
        f'<ol class="chaine">{chaine}</ol></aside></section>'  # Chaîne d'inférence
        f'<p class="chiffres">{len(m.REGLES)} règles de production · chaînage avant et chaînage arrière · {len(sc.SCENARIOS)} scénarios de validation</p>'  # Ligne de chiffres réels
        '<section class="sect"><h2>Comment ça fonctionne</h2><ol class="trois">'  # Trois temps
        f'<li><span class="trois-ic">{ic("chat")}</span><h3>Décrivez</h3><p>Écrivez ou dictez votre situation. Le texte est converti en faits par des règles de lecture, sans IA générative.</p></li>'  # Temps 1
        f'<li><span class="trois-ic">{ic("help")}</span><h3>Précisez</h3><p>Seules les questions encore utiles vous sont posées. « Je ne sais pas » est toujours une réponse acceptée.</p></li>'  # Temps 2
        f'<li><span class="trois-ic">{ic("shield")}</span><h3>Comprenez</h3><p>Vous obtenez une orientation, les règles déclenchées et la démonstration complète de chaque conclusion.</p></li></ol></section>'  # Temps 3
        '<section class="sect"><h2>Garde-fous</h2><div class="deux">'  # Garde-fous
        f'<div class="bloc"><h3>{ic("check-circle", "st-ok")}Ce que fait le système</h3><ul class="liste-ic"><li>Il repère une exposition potentielle et le niveau d\'urgence de l\'orientation.</li>'  # Fait (1/3)
        '<li>Il signale clairement les informations manquantes plutôt que de conclure au hasard.</li>'  # Fait (2/3)
        '<li>Il détecte les réponses contradictoires et refuse de raisonner dessus.</li></ul></div>'  # Fait (3/3)
        f'<div class="bloc"><h3>{ic("x-circle", "st-non")}Ce qu\'il ne fait pas</h3><ul class="liste-ic"><li>Il ne pose aucun diagnostic et ne confirme jamais une grossesse.</li>'  # Ne fait pas (1/3)
        '<li>Il ne calcule aucune probabilité de grossesse.</li>'  # Ne fait pas (2/3)
        '<li>Il ne remplace ni un médecin, ni un pharmacien, ni une sage-femme.</li></ul></div></div></section>'  # Ne fait pas (3/3)
        f'<section class="sect"><div class="bloc-alerte" role="note"><span class="bloc-alerte-ic">{ic("alert")}</span><div>'  # Bloc d'alerte
        '<h2>Signes d\'alerte : consultez en urgence</h2>'  # Titre de l'alerte
        '<p>Une <strong>douleur abdominale intense</strong>, un <strong>malaise</strong> ou des <strong>saignements abondants</strong> '  # Texte de l'alerte (1/2)
        'nécessitent une prise en charge médicale immédiate. N\'attendez pas la fin d\'une évaluation : rendez-vous dans un service d\'urgence ou au centre de santé le plus proche.</p></div></div></section>'  # Texte de l'alerte (2/2)
        f'<section class="sect"><h2>Parcourir les six scénarios du cahier des charges</h2><p class="discret">Chaque scénario ouvre une nouvelle conversation déjà analysée, sans écraser la vôtre.</p><div class="scn-grille">{scn}</div></section>')  # Scénarios (dernière section de l'accueil)


# ----- Guide d'utilisation ----- #
GUIDE_TOC = [("demarrer", "Démarrer"), ("decrire", "Décrire sa situation"), ("questions", "Répondre aux questions"), ("voix", "Utiliser la voix"),  # Sommaire (1/3)
             ("resultat", "Lire la synthèse"), ("corriger", "Corriger une information"), ("historique", "Conversations et confidentialité"),  # Sommaire (2/3)
             ("apparence", "Apparence et accessibilité"), ("clavier", "Raccourcis clavier"), ("depannage", "Dépannage"),  # Sommaire (3/4)
             ("glossaire", "Glossaire"), ("limites", "Limites et urgences")]  # Sommaire (4/4)
EXEMPLES = ["Le préservatif s'est déchiré hier soir", "Rapport sans protection ce matin",  # Phrases d'essai (1/2)
            "Mes règles ont du retard et je n'ai pas fait de test", "J'ai fait un test positif il y a deux jours"]  # Phrases d'essai (2/2)
NIVEAUX_TEXTE = {"urgence": "Un signe d'alerte est signalé. Consultez sans attendre un service d'urgence.",  # Sens des niveaux (1/3)
                 "rapide": "Un délai compte (contraception d'urgence, prévention des infections, test positif). Contactez rapidement un professionnel de santé ou un pharmacien.",  # Sens des niveaux (2/3)
                 "attention": "Une démarche est conseillée sans urgence : test de grossesse, dépistage, suivi.",  # Sens des niveaux (3/5)
                 "info": "Il manque des informations pour conclure. Complétez-les ou demandez conseil.",  # Sens des niveaux (4/5)
                 "ok": "D'après vos réponses, aucune exposition n'est identifiée. Ce n'est jamais une garantie."}  # Sens des niveaux (5/5)
FAQ = [("Le micro ne fonctionne pas", "Utilisez Chrome ou Edge, avec une connexion Internet : la dictée repose sur le service du navigateur. La page doit être en https (ou en localhost). "  # FAQ micro (1/2)
        "Si le navigateur a refusé l'accès, cliquez sur le cadenas à gauche de l'adresse, autorisez le micro, puis réessayez. Vous pouvez toujours écrire votre message."),  # FAQ micro (2/2)
       ("Le système répond « informations insuffisantes »", "C'est voulu : une information inconnue ne déclenche jamais de règle. Le message précise ce qui manque. "  # FAQ insuffisant (1/2)
        "Complétez-le en écrivant par exemple « en fait, c'était hier », ou demandez conseil à un professionnel de santé."),  # FAQ insuffisant (2/2)
       ("Un message d'incohérence apparaît", "Deux réponses se contredisent (par exemple aucun rapport déclaré mais un préservatif déchiré, ou une date dans le futur). "  # FAQ incohérence (1/2)
        "Le système refuse de raisonner sur des données contradictoires : corrigez l'information concernée et l'analyse repart."),  # FAQ incohérence (2/2)
       ("Le serveur ne répond pas", "Votre message est replacé dans le champ de saisie. Vérifiez votre connexion, attendez quelques secondes puis renvoyez-le. Si le problème persiste, rechargez la page."),  # FAQ serveur
       ("Je ne retrouve plus ma conversation", "Les conversations sont gardées uniquement le temps de la session, dans la barre latérale. Recharger la page ou fermer l'onglet les efface définitivement, par conception.")]  # FAQ historique


def _kbd(*touches) -> str:  # Représente une combinaison de touches
    return " + ".join(f"<kbd>{html.escape(t)}</kbd>" for t in touches)  # Une balise <kbd> par touche


@lru_cache(maxsize=1)  # Page statique : calculée une seule fois
def html_guide() -> str:  # Page « Guide d'utilisation »
    toc = "".join(f'<button type="button" class="toc-lien" data-scroll="guide-{k}">{html.escape(t)}</button>' for k, t in GUIDE_TOC)  # Boutons du sommaire
    ex = "".join(f'<li><button type="button" class="exemple" data-exemple="{html.escape(e, quote=True)}"><span>{html.escape(e)}</span><em>Essayer</em></button></li>' for e in EXEMPLES)  # Phrases à essayer
    niv = "".join(f'<li><span class="badge badge-{k}">{ic(ICONE_NIVEAU[k])}{NIVEAUX[k]}</span><span>{html.escape(NIVEAUX_TEXTE[k])}</span></li>' for k in reversed(ECHELLE))  # Légende des niveaux
    faq = "".join(accordeon(q, f"<p>{html.escape(r)}</p>") for q, r in FAQ)  # Questions fréquentes
    gloss = [("Fait", "Une information vraie, fausse ou inconnue sur votre situation (par exemple « préservatif déchiré »)."),  # Glossaire (1/5)
             ("Règle de production", "Une règle SI … ALORS … écrite à l'avance. Elle ne se déclenche que si toutes ses conditions sont connues et satisfaites."),  # Glossaire (2/5)
             ("Base de faits, base de règles", "La mémoire de travail (vos faits) et la connaissance du domaine (les règles). Elles sont séparées."),  # Glossaire (3/5)
             ("Chaînage avant", "Raisonnement qui part des faits connus et applique les règles pour en déduire toutes les conclusions possibles."),  # Glossaire (4/5)
             ("Chaînage arrière", "Raisonnement qui part d'un but à vérifier et cherche les règles et les faits qui permettent de le démontrer."),  # Glossaire (5/7)
             ("Inconnu", "Réponse « je ne sais pas » : elle ne déclenche aucune règle et fait signaler l'insuffisance d'information."),  # Glossaire (6/7)
             ("Contradiction", "Deux faits incompatibles. Le système la détecte et refuse de conclure tant qu'elle n'est pas corrigée.")]  # Glossaire (7/7)
    gl = "".join(f"<dt>{html.escape(t)}</dt><dd>{html.escape(d)}</dd>" for t, d in gloss)  # Liste de définitions
    touches = [(_kbd("Entrée"), "Envoyer le message (ordinateur)"), (_kbd("Maj", "Entrée"), "Aller à la ligne"),  # Raccourcis (1/2)
               (_kbd("/"), "Placer le curseur dans le champ de saisie"), (_kbd("Échap"), "Arrêter la dictée, fermer un menu ou le panneau latéral")]  # Raccourcis (2/2)
    kb = "".join(f"<tr><td>{k}</td><td>{html.escape(d)}</td></tr>" for k, d in touches)  # Lignes du tableau
    return (  # Assemble le HTML de la page
        f'<div class="guide"><nav class="toc" aria-label="Sommaire du guide">{toc}</nav><div class="prose">'  # Disposition : sommaire + contenu
        + _tete("Guide d'utilisation", "Tout ce qu'il faut savoir pour utiliser l'assistant, lire ses résultats et en comprendre les limites.")  # En-tête
        + f'<section id="guide-demarrer"><h2>Démarrer en trois étapes</h2><ol class="pas"><li><strong>Ouvrez la conversation</strong><span>Depuis l\'accueil ou le menu, choisissez « Conversation ».</span></li>'  # Étape 1
        '<li><strong>Décrivez votre situation</strong><span>Avec vos mots, ou en répondant aux questions proposées.</span></li>'  # Étape 2
        '<li><strong>Lisez la synthèse</strong><span>Le niveau d\'orientation, les recommandations et la justification de chaque conclusion.</span></li></ol></section>'  # Étape 3
        '<section id="guide-decrire"><h2>Décrire sa situation</h2>'  # Section « décrire »
        '<p>Écrivez librement : une seule phrase peut suffire. Le système repère les rapports, les incidents de contraception, les retards de règles, les tests et les signes d\'alerte, '  # Texte (1/2)
        'ainsi que les délais comme « hier », « avant-hier », « il y a 3 jours », « dimanche » ou « la semaine dernière ».</p>'  # Texte (2/2)
        f'<p class="discret">Choisissez une phrase : elle est placée dans le champ de saisie, vous pouvez la modifier avant de l\'envoyer.</p><ul class="exemples">{ex}</ul></section>'  # Phrases d'essai
        '<section id="guide-questions"><h2>Répondre aux questions</h2>'  # Section « questions »
        '<p>Les questions sont posées une à une, et seulement si elles restent utiles : si vous avez déjà précisé qu\'il n\'y avait pas de rapport, le système ne demande pas de date.</p>'  # Texte
        '<ul class="liste"><li><strong>Oui, Non, Je ne sais pas</strong> : « Je ne sais pas » est une réponse valable, elle est traitée comme une information inconnue.</li>'  # Puce 1
        '<li><strong>Pourquoi cette question ?</strong> : explique l\'intérêt de la question en cours.</li>'  # Puce 2
        '<li><strong>Analyser maintenant</strong> : arrête les questions et analyse ce qui est connu. Les manques sont alors signalés.</li>'  # Puce 3
        '<li><strong>Signes d\'alerte</strong> : cochez les signes concernés puis « Valider », ou validez sans rien cocher.</li></ul></section>'  # Puce 4
        '<section id="guide-voix"><h2>Utiliser la voix</h2><ol class="liste"><li>Touchez l\'icône du micro dans le champ de saisie.</li>'  # Voix 1
        '<li>Autorisez le micro si le navigateur le demande, puis parlez.</li><li>Le texte reconnu apparaît dans le champ. Touchez à nouveau le micro (ou Échap) pour arrêter.</li>'  # Voix 2-3
        '<li>Relisez, corrigez si besoin, puis envoyez : <strong>rien n\'est jamais envoyé automatiquement</strong>.</li></ol>'  # Voix 4
        f'<div class="note">{ic("info")}<p>La dictée utilise la reconnaissance vocale du navigateur (Chrome ou Edge, connexion Internet et page en https). Le raisonnement reste local. '  # Note voix (1/2)
        'L\'icône haut-parleur de la barre supérieure active la lecture à voix haute des réponses, sans connexion.</p></div></section>'  # Note voix (2/2)
        f'<section id="guide-resultat"><h2>Lire la synthèse d\'orientation</h2><p>La jauge à cinq segments indique l\'<strong>urgence de l\'orientation</strong>. Elle ne mesure ni un risque ni une probabilité de grossesse.</p><ul class="legende">{niv}</ul>'  # Légende
        '<p>Chaque recommandation affiche les règles qui l\'ont produite (R1, R2…). Sous la synthèse, quatre volets détaillent le raisonnement : <strong>règles déclenchées</strong>, '  # Détails (1/2)
        '<strong>faits retenus</strong>, <strong>graphe d\'inférence</strong> (chaînage avant) et <strong>démonstration à rebours</strong> (chaînage arrière, un but au choix). '  # Détails (2/3)
        'Seul le résultat le plus récent garde ses volets ouverts.</p></section>'  # Détails (3/3)
        '<section id="guide-corriger"><h2>Corriger une information</h2><p>Après un résultat, écrivez simplement ce qui change, par exemple « en fait, c\'était il y a 10 jours ». '  # Correction (1/2)
        'L\'analyse est relancée avec la nouvelle information, et les recommandations s\'adaptent.</p></section>'  # Correction (2/2)
        '<section id="guide-historique"><h2>Conversations et confidentialité</h2>'  # Section historique
        '<p>« Nouvelle conversation » conserve la précédente dans la barre latérale, où vous pouvez la rouvrir ou la supprimer. Les cas de démonstration s\'ouvrent aussi dans une nouvelle conversation.</p>'  # Texte 1
        f'<div class="note">{ic("lock")}<p>Les conversations n\'existent que dans la mémoire de la session. Rien n\'est écrit sur disque ni envoyé à une IA externe. '  # Note (1/2)
        'Recharger la page ou fermer l\'onglet efface tout. « Tout effacer » le fait immédiatement, après confirmation.</p></div></section>'  # Note (2/2)
        '<section id="guide-apparence"><h2>Apparence et accessibilité</h2><ul class="liste"><li>Le bouton de thème de la barre supérieure propose <strong>Clair</strong>, <strong>Sombre</strong> et <strong>Automatique</strong> (suit votre système). Le choix est mémorisé.</li>'  # Thème
        '<li>Toute l\'interface se commande au clavier, avec un contour de focus visible.</li><li>Les animations sont supprimées si votre système demande de réduire les mouvements.</li>'  # Clavier et mouvement
        '<li>Les alertes sont annoncées par les lecteurs d\'écran et ne reposent jamais sur la couleur seule.</li></ul></section>'  # Accessibilité
        f'<section id="guide-clavier"><h2>Raccourcis clavier</h2><div class="tbl-zone"><table class="tbl"><thead><tr><th>Touches</th><th>Action</th></tr></thead><tbody>{kb}</tbody></table></div></section>'  # Raccourcis
        f'<section id="guide-depannage"><h2>Dépannage</h2>{faq}</section>'  # FAQ
        f'<section id="guide-glossaire"><h2>Glossaire</h2><dl class="gloss">{gl}</dl></section>'  # Glossaire
        f'<section id="guide-limites"><h2>Limites et urgences</h2><div class="bloc-alerte" role="note"><span class="bloc-alerte-ic">{ic("alert")}</span><div>'  # Limites
        '<p>Ce système est un <strong>outil pédagogique d\'orientation</strong>. Il ne pose aucun diagnostic, ne confirme pas une grossesse et ne remplace jamais un professionnel de santé. '  # Limites (1/2)
        'En cas de douleur abdominale intense, de malaise ou de saignements abondants, rendez-vous sans attendre dans un service d\'urgence. Les règles sont des exemples de formalisation, à faire valider médicalement.</p></div></div></section>'  # Limites (2/2)
        '</div></div>')  # Fermeture de la disposition


# ----- Base de connaissances ----- #
def html_kb() -> str:  # Page « Base de connaissances »
    lignes = "".join(f'<tr><td><span class="regle">{r.id}</span></td><td>{html.escape(r.formule())}</td><td class="discret">{html.escape(r.note)}</td></tr>' for r in m.REGLES)  # Lignes des règles
    vocab = "".join(f'<tr><td><code>{k}</code></td><td>{html.escape(v)}</td></tr>' for k, v in m.LIBELLES.items())  # Lignes du vocabulaire
    export = f'<button class="btn" type="button" data-action="export-kb">{ic("download")}<span>Exporter en JSON</span></button>'  # Bouton d'export
    return (_tete("Base de connaissances", f'{len(m.REGLES)} règles de production. Ce sont des exemples de formalisation : la base médicale définitive doit être validée par un professionnel de santé.', export)  # En-tête
            + f'<div class="outils"><label class="recherche">{ic("search")}<input type="search" data-role="kb-filtre" placeholder="Rechercher une règle ou un fait (ex. préservatif, R22, test)" aria-label="Rechercher dans la base de connaissances" autocomplete="off"></label>'  # Champ de recherche
            f'<span class="discret" data-role="kb-compte" aria-live="polite"></span></div>'  # Compteur de résultats
            f'<div class="vide" data-role="kb-vide" hidden>{ic("search")}<p><strong>Aucun résultat</strong></p><p class="discret">Essayez un autre mot, un identifiant de règle (R7) ou un nom de fait.</p></div>'  # État vide de la recherche
            f'<div data-role="kb-zone"><div class="tbl-zone"><table class="tbl"><thead><tr><th>Règle</th><th>Formule</th><th>Commentaire</th></tr></thead><tbody data-role="kb-lignes">{lignes}</tbody></table></div>'  # Table des règles
            f'<h2>Vocabulaire des faits</h2><div class="tbl-zone"><table class="tbl"><thead><tr><th>Fait</th><th>Signification</th></tr></thead><tbody data-role="kb-lignes">{vocab}</tbody></table></div></div>')  # Table du vocabulaire


# ----- Tests ----- #
def html_tests(lignes) -> str:  # Résultats des scénarios de test
    ok = sum(l["ok"] for l in lignes)  # Nombre de réussites
    obl = [l for l in lignes if l["obligatoire"]]  # Scénarios obligatoires
    coh = sum(l["coherent"] for l in lignes)  # Nombre de cohérences avant/arrière
    def stat(valeur, total, libelle):  # Bloc de bilan
        bon = valeur == total  # Tout est réussi ?
        return (f'<div class="stat stat-{"ok" if bon else "non"}">{ic("check-circle" if bon else "x-circle")}'  # Icône de bilan
                f'<div><strong>{valeur} sur {total}</strong><span>{libelle}</span></div></div>')  # Valeur et libellé
    corps = ""  # Lignes du tableau
    for l in lignes:  # Pour chaque scénario
        icone = ic("check-circle", "st-ok") if l["ok"] else ic("x-circle", "st-non")  # Icône de résultat
        concl = ", ".join(m.LIBELLES[f] for f in l["derives"]) or l["detail"]  # Conclusions déduites
        corps += (f'<tr data-obl="{1 if l["obligatoire"] else 0}"><td><span class="regle">{l["id"]}</span></td><td>{html.escape(l["titre"])}</td>'  # Identifiant et titre
                  f'<td>{"Obligatoire" if l["obligatoire"] else "Complémentaire"}</td><td>{icone}<span class="sr">{"Réussi" if l["ok"] else "Échec"}</span></td><td>{l["regles"]}</td>'  # Type, résultat, règles
                  f'<td>{ic("check-circle", "st-ok") if l["coherent"] else ic("x-circle", "st-non")}<span class="sr">{"Cohérent" if l["coherent"] else "Incohérent"}</span></td>'  # Cohérence avant/arrière
                  f'<td class="discret">{html.escape(concl)}</td></tr>')  # Conclusions
    return (f'<div class="bilan">{stat(ok, len(lignes), "scénarios réussis")}{stat(sum(l["ok"] for l in obl), len(obl), "scénarios obligatoires")}{stat(coh, len(lignes), "avant = arrière")}</div>'  # Bilan
            '<div class="outils"><div class="seg-ctrl" role="group" aria-label="Filtrer les scénarios">'  # Filtre
            '<button type="button" class="seg-btn" data-filtre-tests="tous" aria-pressed="true">Tous</button>'  # Filtre : tous
            '<button type="button" class="seg-btn" data-filtre-tests="obl" aria-pressed="false">Obligatoires</button></div></div>'  # Filtre : obligatoires
            '<div class="tbl-zone"><table class="tbl"><thead><tr><th>Id</th><th>Scénario</th><th>Type</th><th>Résultat</th>'  # En-têtes (1/2)
            f'<th>Règles</th><th>Avant = arrière</th><th>Conclusions déduites</th></tr></thead><tbody data-role="tests-lignes">{corps}</tbody></table></div>')  # En-têtes (2/2) et corps


# ----- À propos ----- #
ETAPES = [("Interface utilisateur", "Texte ou voix : vous décrivez votre situation."),  # Module 1
          ("Compréhension par règles", "Le message est converti en faits, sans IA générative."),  # Module 2
          ("Module de validation", "Les réponses contradictoires sont détectées et signalées."),  # Module 3
          ("Base de faits", "Vrai, faux ou inconnu : une information inconnue ne déclenche rien."),  # Module 4
          ("Moteur d'inférence", "Chaînage avant et chaînage arrière sur la base de règles."),  # Module 5
          ("Module d'explication", "Chaque conclusion est justifiée par les règles déclenchées."),  # Module 6
          ("Module de recommandations", "Orientation proposée, signes d'alerte toujours rappelés.")]  # Module 7


@lru_cache(maxsize=1)  # Calcul coûteux : fait une seule fois
def _comparaison() -> tuple:  # Mesure le coût moyen des deux chaînages sur les scénarios valides
    evals, cycles, par_but = [], [], {b: [] for b in m.OBJECTIFS}  # Compteurs
    for scn in sc.SCENARIOS:  # Pour chaque scénario
        if scn["erreur_attendue"]: continue  # Les scénarios refusés n'ont pas de raisonnement
        res = m.analyser(sc.vers_saisie(scn), sc.AUJOURDHUI)  # Analyse (chaînage avant inclus)
        if res.bloque: continue  # Sécurité
        evals.append(res.stats["evaluations"]); cycles.append(res.stats["cycles"])  # Coût du chaînage avant
        for b in m.OBJECTIFS: par_but[b].append(m.demontrer(b, res.base_saisie)[1]["regles_examinees"])  # Coût du chaînage arrière par but
    moy = lambda x: sum(x) / len(x)  # Moyenne
    return moy(evals), moy(cycles), {b: moy(v) for b, v in par_but.items()}, len(evals)  # Résultats


def _f(x: float) -> str:  # Nombre à virgule française
    return f"{x:.1f}".replace(".", ",")  # Une décimale, virgule


def html_apropos() -> str:  # Page « À propos »
    etapes = "".join(f"<li><strong>{t}</strong><span>{d}</span></li>" for t, d in ETAPES)  # Liste des modules
    ev, cy, buts, n = _comparaison()  # Coûts mesurés
    lig = "".join(f'<tr><td>{html.escape(m.OBJECTIFS[b])}</td><td>{_f(v)}</td></tr>' for b, v in buts.items())  # Lignes par but
    return (_tete("À propos", "Un système expert d'intelligence artificielle symbolique, local et explicable.")  # En-tête
            + f'<h2>Architecture en sept modules</h2><ol class="etapes">{etapes}</ol>'  # Architecture
            '<h2>Chaînage avant et chaînage arrière</h2><div class="deux">'  # Comparaison
            f'<div class="bloc"><h3>{ic("git-branch")}Chaînage avant</h3><p>Guidé par les données. Il part des faits saisis et applique toutes les règles applicables, cycle après cycle, jusqu\'à ce qu\'aucun fait nouveau n\'apparaisse. '  # Avant (1/2)
            'Il produit toutes les conclusions et la synthèse affichée.</p></div>'  # Avant (2/2)
            f'<div class="bloc"><h3>{ic("target")}Chaînage arrière</h3><p>Guidé par le but. Il part d\'une question (« une orientation urgente est-elle nécessaire ? ») et cherche les règles et les faits qui la démontrent, '  # Arrière (1/2)
            'en signalant ce qui manque. Il ne parcourt que ce qui concerne le but.</p></div></div>'  # Arrière (2/2)
            f'<p>Mesure réelle sur les {n} scénarios valides : le chaînage avant évalue en moyenne <strong>{_f(ev)} règles</strong> en {_f(cy)} cycles pour tout déduire. '  # Mesure (1/2)
            'Le chaînage arrière examine, pour un but donné, en moyenne :</p>'  # Mesure (2/2)
            f'<div class="tbl-zone"><table class="tbl"><thead><tr><th>But démontré</th><th>Règles examinées (moyenne)</th></tr></thead><tbody>{lig}</tbody></table></div>'  # Tableau
            '<p class="discret">Les deux mécanismes sont vérifiés cohérents entre eux dans la page Tests : toute conclusion déduite en avant est démontrable en arrière, et réciproquement.</p>'  # Cohérence
            '<h2>Ce qu\'il ne fait pas</h2><p>Il ne pose aucun diagnostic, ne confirme pas une grossesse, ne calcule aucune probabilité et ne remplace jamais un professionnel de santé.</p>'  # Limites
            '<h2>Confidentialité</h2><p>Les messages restent en mémoire le temps de la session, sans enregistrement ni envoi à une IA externe. '  # Confidentialité (1/2)
            'La dictée vocale utilise le service de reconnaissance du navigateur (Chrome ou Edge, Internet requis) ; le raisonnement reste local.</p>'  # Confidentialité (2/2)
            f'<h2>Paramètres médicaux</h2><p>Fenêtre de contraception d\'urgence : {m.FENETRE_CE_JOURS} jours. Traitement post-exposition au VIH : {m.FENETRE_PEP_JOURS * 24} h. '  # Paramètres (1/2)
            f'Test fiable : {m.DELAI_TEST_FIABLE_JOURS} jours après le rapport. Ils se modifient en tête de <code>moteur.py</code> et doivent être validés par un professionnel de santé.</p>'  # Paramètres (2/2)
            '<p class="pied-page">Travail pratique d\'intelligence artificielle symbolique · L3 LMD Informatique · Université Révérend Kim · Cahier des charges de novembre 2026</p>')  # Contexte académique
