# -*- coding: utf-8 -*-  # Encodage du fichier : UTF-8 pour les accents
"""Tests automatiques : `python test_scenarios.py` ou `pytest`."""  # Mode d'emploi
import scenarios as sc  # Scénarios et exécuteur de tests


def test_tous_les_scenarios():  # Test reconnu par pytest
    echecs = [l for l in sc.executer_tests() if not l["ok"]]  # Garde les scénarios en échec
    assert not echecs, echecs  # Échoue s'il en existe


if __name__ == "__main__":  # Exécution directe en ligne de commande
    lignes = sc.executer_tests()  # Lance tous les scénarios
    for l in lignes:  # Affiche chaque résultat
        print(f"{'OK ' if l['ok'] else 'ECHEC'} {l['id']:<4} {l['titre']:<55} règles={l['regles']:<2} "  # Statut, identifiant, titre, nombre de règles
              f"{'manque=' + str(l['manque']) if l['manque'] else ''}{' interdits=' + str(l['presents']) if l['presents'] else ''}"  # Détail des écarts
              f"{'' if l['coherent'] else ' INCOHERENCE avant/arrière'}")  # Signale une incohérence avant/arrière
    print(f"\n{sum(l['ok'] for l in lignes)}/{len(lignes)} scénarios réussis")  # Bilan final
    raise SystemExit(0 if all(l['ok'] for l in lignes) else 1)  # Code de sortie : 0 si tout réussit
