"""Graphe des variables de la préparation de l'EMOP 2011 (sans données)."""

from pathlib import Path

import pytest



def test_copie_conforme_du_socle():
    """``_lignage.py`` est une copie de socle-socio-fiscal/src/socle/lignage.py, non modifiée."""
    lignage = pytest.importorskip("socle.lignage")
    assert lignage.verifier_copie(Path(__file__).parents[2] / "data" / "_lignage.py")


def test_graphe_des_revenus():
    """Chaque colonne produite est une variable du graphe, et toute variable calculée sert une colonne produite."""
    from openfisca_mali.data.revenus import COLONNES, GRAPHE

    assert set(COLONNES) <= set(GRAPHE.noeuds)
    assert set(GRAPHE.noeuds) - GRAPHE.amont(COLONNES) == set()
    assert {"consommation", "depenses", "graine", "individus_p1", "transferts"} <= set(GRAPHE.entrees())


def test_graphe_de_la_consommation():
    """Toute table calculée sert la consommation, qui est l'entrée du même nom du graphe des revenus."""
    from openfisca_mali.data import revenus
    from openfisca_mali.data.consommation import GRAPHE

    assert set(GRAPHE.noeuds) - GRAPHE.amont(["consommation"]) == set()
    assert "consommation" in revenus.GRAPHE.entrees()
    assert set(GRAPHE.entrees()) == {"depenses", "menages", "idmenage"}
