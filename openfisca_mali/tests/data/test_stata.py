"""Équivalents des gestes Stata et loi des tirages (sans données d'enquête)."""

import numpy as np
import pandas as pd

from openfisca_mali.data._stata import (
    DOUBLE,
    chaine,
    corriger_aberrants,
    f32,
    ge,
    le,
    lt,
    rowtotal,
    somme_collapse,
    stocker,
)
from openfisca_mali.data.revenus import tirer_logarithmes


def test_manquant_plus_grand_que_tout():
    x = pd.Series([1.0, np.nan, 5.0])
    assert le(x, 3).tolist() == [True, False, False]
    assert lt(x, 3).tolist() == [True, False, False]
    assert ge(x, 3).tolist() == [False, True, True]


def test_rowtotal_ignore_les_manquants():
    a = pd.Series([1.0, np.nan, np.nan])
    b = pd.Series([2.0, 3.0, np.nan])
    assert rowtotal(a, b).tolist() == [3.0, 3.0, 0.0]


def test_rowtotal_arrondit_a_chaque_terme_en_float():
    a, b, c = (pd.Series([x]) for x in (16777216.0, 1.0, 1.0))
    assert rowtotal(a, b, c).tolist() == [16777216.0]  # chaque +1 est perdu en simple précision
    assert rowtotal(a, b, c, type_=DOUBLE).tolist() == [16777218.0]


def test_f32_et_stocker():
    assert f32(0.1) == float(np.float32(0.1))
    assert f32(16777217.0) == 16777216.0
    assert stocker(16777217.0, DOUBLE) == 16777217.0


def test_somme_collapse_sans_compensation():
    table = pd.DataFrame({"k": [1, 1, 1, 2], "v": [1e16, 1.0, -1e16, np.nan]})
    assert somme_collapse(table, "k", "v").tolist() == [0.0, 0.0]  # somme naïve : le 1 est absorbé


def test_chaine():
    assert chaine(pd.Series([12.0, 3.0])).tolist() == ["12", "3"]


def test_corriger_aberrants_remplace_par_la_mediane_des_autres():
    valeurs = pd.Series([100.0] * 20 + [110.0] * 20 + [1e9, 0.0, np.nan])
    corrige = corriger_aberrants(valeurs, 3)
    assert corrige.iloc[40] == 105.0  # médiane des valeurs gardées
    assert corrige.iloc[41] == 0 and corrige.iloc[42] == 0  # zéro et manquant sortent à 0
    assert (corrige.iloc[:40] == valeurs.iloc[:40]).all()


def test_corriger_aberrants_une_seule_valeur():
    assert corriger_aberrants(pd.Series([0.0, 5.0]), 3).tolist() == [0.0, 5.0]


def test_tirages_suivent_la_loi_du_do_file():
    generateur = np.random.default_rng(0)
    n = 20_000
    montant = pd.Series(np.exp(generateur.normal(11, 1, n)))
    montant[:5_000] = np.nan  # montant non déclaré
    tranche = pd.Series(np.nan, index=montant.index)
    tranche[:2_000] = 3
    tranche[2_000:4_000] = 8
    tire = tirer_logarithmes(montant, tranche, np.random.default_rng(1))
    assert tire[:4_000].notna().all() and tire[4_000:].isna().all()
    # La tranche déclarée ne joue pas : toutes les lois sont proches de celle de log(w27).
    for valeurs in (tire[:2_000], tire[2_000:4_000]):
        assert abs(valeurs.mean() - 11) < 0.1 and abs(valeurs.std() - 1) < 0.1
    # Reproductible à graine égale.
    assert tire.equals(tirer_logarithmes(montant, tranche, np.random.default_rng(1)))
