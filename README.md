# Assistant d'orientation : système expert d'évaluation du risque de grossesse non désirée

Travail pratique d'intelligence artificielle symbolique (L3 LMD Informatique, Université Révérend Kim).
Prototype **local, explicable et testable** : aucune IA générative, aucune API, aucune donnée conservée.

## Lancer

```bash
pip install -r requirements.txt   # Streamlit uniquement
streamlit run app.py              # ouvre l'application dans le navigateur
python test_scenarios.py          # 21 scénarios (dont les 6 obligatoires) : chaînage avant = arrière
python test_assistant.py          # compréhension du langage et dialogue
python test_pont.py               # pont interface, historique, pages
```

## Rubriques de l'application

| Rubrique | Contenu |
|---|---|
| Accueil | Présentation, exemple réel de raisonnement (R2, R3, R11, R4), garde-fous, signes d'alerte, six scénarios du cahier des charges |
| Conversation | Saisie texte ou vocale, questions guidées, synthèse d'orientation avec jauge de niveau, justification complète |
| **Guide d'utilisation** | Démarrage, voix, lecture des résultats, correction, confidentialité, raccourcis, dépannage, glossaire, limites |
| Base de connaissances | Règles et vocabulaire, recherche instantanée, export JSON |
| Tests | Exécution des scénarios, bilan, filtre « obligatoires » |
| À propos | Architecture en 7 modules, comparaison chaînage avant / arrière mesurée sur les scénarios |

Fonctions transverses : thèmes clair, sombre et automatique (mémorisés), historique des conversations
**en mémoire de session uniquement**, confirmations avant suppression, notifications, états vides et erreurs explicites,
tiroir de navigation sur mobile, respect de « réduire les animations ».

## Architecture

| Fichier | Rôle |
|---|---|
| `moteur.py` | Base de faits, base de règles, chaînage avant, chaînage arrière, validation, explication |
| `assistant.py` | Compréhension du texte par règles, dialogue, questions utiles seulement |
| `scenarios.py` | Scénarios de test et de démonstration |
| `rendu.py` | HTML des pages et des résultats (tout texte utilisateur est échappé) |
| `pont.py` | État envoyé à l'interface, événements, historique des conversations (sans Streamlit, testable) |
| `app.py` | Coque Streamlit minimale |
| `composant_chat/` | Interface (HTML, CSS, JavaScript) : navigation, thèmes, conversation, dictée |

La logique du système expert (`moteur.py`) n'a pas été modifiée par la refonte de l'interface.

## Rappel éthique

Outil pédagogique d'orientation : il ne pose aucun diagnostic, ne confirme pas une grossesse et ne calcule
aucune probabilité. Les règles sont des exemples de formalisation, à faire valider par un professionnel de santé.
Les paramètres médicaux se règlent en tête de `moteur.py`.
