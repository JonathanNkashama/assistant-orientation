# -*- coding: utf-8 -*-  # Encodage du fichier : UTF-8 pour les accents
"""
Assistant d'orientation (système expert) — lancer avec : streamlit run app.py

Architecture de l'interface
- Streamlit héberge la logique Python (dialogue + moteur) et la session.
- Toute l'interface visible est un composant plein écran (composant_chat/) : HTML, CSS et JS
  maîtrisés à 100 % (thèmes clair/sombre, historique des conversations, micro intégré, icônes vectorielles).
- Le composant envoie des événements à Python ; Python répond avec un nouvel état complet.
"""  # Fin de la description du module
from __future__ import annotations  # Autorise les annotations de types modernes

from pathlib import Path  # Chemins de fichiers portables (Windows, Linux)

import streamlit as st  # Bibliothèque d'interface web
import streamlit.components.v1 as components  # API des composants personnalisés

import pont  # Construction de l'état et traitement des événements (sans Streamlit)

st.set_page_config(page_title="Assistant d'orientation", layout="wide", initial_sidebar_state="collapsed")  # Page large, sans barre latérale, sans emoji

# Déclare le composant plein écran : Streamlit sert le dossier composant_chat (index.html, style.css, app.js)
_chat = components.declare_component("assistant_chat", path=str(Path(__file__).parent / "composant_chat"))  # Composant personnalisé

FOND = {"light": "#f2f6f5", "dark": "#071012"}  # Couleurs de fond (identiques à style.css) pour éviter tout flash


def preference_theme() -> str:  # Lit la préférence de thème mémorisée par le composant
    try:  # Les cookies ne sont disponibles que sur les versions récentes de Streamlit
        pref = st.context.cookies.get("theme_pref", "auto")  # Cookie écrit par le composant
    except Exception:  # Version trop ancienne ou contexte indisponible
        pref = "auto"  # Mode automatique par défaut
    return pref if pref in ("light", "dark", "auto") else "auto"  # Valeur validée


def injecter_css_page(pref: str) -> None:  # Prépare la page Streamlit autour du composant
    if pref == "dark": fond = f"html,body,.stApp,[data-testid='stAppViewContainer'],[data-testid='stMain']{{background:{FOND['dark']}!important}}"  # Fond sombre forcé
    elif pref == "light": fond = f"html,body,.stApp,[data-testid='stAppViewContainer'],[data-testid='stMain']{{background:{FOND['light']}!important}}"  # Fond clair forcé
    else: fond = (f"html,body,.stApp,[data-testid='stAppViewContainer'],[data-testid='stMain']{{background:{FOND['light']}}}"  # Mode auto : clair par défaut
                  f"@media (prefers-color-scheme: dark){{html,body,.stApp,[data-testid='stAppViewContainer'],[data-testid='stMain']{{background:{FOND['dark']}}}}}")  # Mode auto : sombre si le système l'est
    st.markdown(f"""
<style>
{fond}
[data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"],
[data-testid="stDecoration"], [data-testid="stStatusWidget"], footer, #MainMenu {{display:none !important}} /* Masque tout l'habillage Streamlit */
.block-container {{padding:0 !important; max-width:100% !important}} /* Supprime les marges de la page */
[data-testid="stMain"], section.main {{overflow:hidden !important}} /* Évite un double défilement */
iframe[src*="assistant_chat"] {{position:fixed; inset:0; width:100vw; height:100dvh; border:0; z-index:1000}} /* Composant plein écran */
</style>
""", unsafe_allow_html=True)  # Injecte le CSS de la page


# ----------------------------------------------------------------------------- #
# Exécution à chaque interaction  # Cycle de vie Streamlit
# ----------------------------------------------------------------------------- #
injecter_css_page(preference_theme())  # Prépare la page (fond, masquage de l'habillage)
dlg = pont.dialogue_courant(st.session_state)  # Conversation courante (créée à la première visite, historique en mémoire de session)

evt = _chat(etat=pont.construire_etat(dlg, st.session_state), key="chat", default=None)  # Affiche le composant et récupère un éventuel événement
if evt and evt.get("evt_id") != st.session_state.get("evt_id"):  # Nouvel événement non encore traité
    st.session_state["evt_id"] = evt["evt_id"]  # Mémorise l'identifiant (évite un double traitement)
    pont.traiter_evenement(dlg, evt, st.session_state)  # Met à jour la conversation
    st.rerun()  # Relance pour renvoyer l'état à jour au composant
