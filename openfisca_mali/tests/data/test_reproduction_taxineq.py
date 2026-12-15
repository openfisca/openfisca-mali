"""Reproduction des fichiers TaxIneq (Stata) à partir des fichiers bruts de l'EMOP 2011.

Ces tests demandent les données sous licence de l'INSTAT et les fichiers Stata livrés ; ils sont sautés sinon :

- ``OPENFISCA_MALI_EMOP_2011`` : dossier DONNEES de l'EMOP 2011 ;
- ``OPENFISCA_MALI_TAXINEQ`` : dossier contenant TaxeIneq_prdt_MLI.dta et TaxeIneq_inc_harm_MLI.dta (oracle, lu
  seulement ici).

Les revenus d'activité imputés par tirage aléatoire (``rnormal`` de Stata) ne sont pas reproductibles : la réplique
reprend du fichier livré les revenus des individus imputés (:func:`tirages_de_l_oracle`). Les colonnes de revenus
d'activité sont donc égales CONDITIONNELLEMENT à ces tirages, et la correction des valeurs aberrantes n'y est testée
que faiblement (les valeurs reprises sont déjà corrigées). Le test de la production (tirages de numpy) ne compare que
les colonnes qui ne dépendent pas des tirages.

Résultat au 15/12/2026 : consommation, 711 936 lignes (6 912 ménages × 103 produits) appariées, 706 509 montants
strictement égaux, les 5 427 restants (loyer imputé, produit 83) à moins de 2e-7 FCFA ; revenus, 78 140 individus,
26 colonnes sur 27 strictement égales, la consommation du ménage à moins de 2e-7 FCFA.
"""

import os
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from openfisca_mali.data.lignage_emop_2011 import CONSOMMATION, LIGNAGE, REVENUS
from openfisca_mali.data.revenus import REVENUS_ACTIVITE_PRINCIPALE

ENQUETE = os.environ.get("OPENFISCA_MALI_EMOP_2011")
ORACLE = os.environ.get("OPENFISCA_MALI_TAXINEQ")

pytestmark = pytest.mark.skipif(
    not (ENQUETE and ORACLE and Path(ENQUETE).is_dir() and Path(ORACLE).is_dir()),
    reason="données de l'EMOP 2011 ou fichiers TaxIneq absents",
)

TOLERANCE_RELATIVE = 1e-12  # moindres carrés et ordre de sommation, en double précision
LOYER_IMPUTE = 83


def lire_oracle(fichier):
    return pd.read_stata(Path(ORACLE) / fichier, convert_categoricals=False)


def tirages_de_l_oracle(v):
    """Revenus imputés repris du fichier livré : activité principale dans la colonne de revenu de son secteur,
    secondaire dans ``rev_i_autres`` diminué des cadeaux par tête. ``v`` : variables calculées (index de P3)."""
    oracle = lire_oracle("TaxeIneq_inc_harm_MLI.dta").set_index("pers_id")
    sect, v2, pers_id = v["sect"], v["v2"], v["pers_id"]
    a_imputer1 = (v["inc1"] == 0) & v["w28"].notna()
    a_imputer2 = (v["inc2"] == 0) & v["w36"].notna()
    colonne = sect.map(REVENUS_ACTIVITE_PRINCIPALE)
    independant = (sect >= 4) & (sect <= 7)
    colonne[independant & v2] = "rev_i_independants_taxe"
    colonne[independant & ~v2] = "rev_i_independants_Ntaxe"
    impute1 = pd.Series(np.nan, index=sect.index)
    for c in colonne[a_imputer1].dropna().unique():
        selection = a_imputer1 & (colonne == c)
        impute1[selection] = oracle.loc[pers_id[selection], c].astype(float).values
    impute2 = pd.Series(np.nan, index=sect.index)
    selection = a_imputer2
    autres = oracle.loc[pers_id[selection], "rev_i_autres"].astype(float).values
    impute2[selection] = (autres - v["cadeaux_tete"][selection].fillna(0).values).astype("float32").astype(float)
    return impute1, impute2


@pytest.fixture(scope="module")
def produits():
    from openfisca_mali.data.production import construire

    return construire(Path(ENQUETE), tirages=tirages_de_l_oracle)


def egaux(attendu, obtenu):
    attendu, obtenu = attendu.astype(float), obtenu.astype(float)
    return (attendu.isna() & obtenu.isna()) | np.isclose(attendu, obtenu, rtol=TOLERANCE_RELATIVE, atol=0)


def strictement_egaux(attendu, obtenu):
    attendu, obtenu = attendu.astype(float), obtenu.astype(float)
    return (attendu.isna() & obtenu.isna()) | (attendu == obtenu)


def test_effectifs(produits):
    consommation, revenus = produits
    assert len(consommation) == 711_936
    assert consommation.hh_id.nunique() == 6_912
    assert len(revenus) == 78_140
    assert revenus.hh_id.nunique() == 6_938
    assert not revenus.pers_id.duplicated().any()
    assert not consommation.duplicated(["hh_id", "prod_id"]).any()


def test_consommation(produits):
    consommation, _ = produits
    oracle = lire_oracle("TaxeIneq_prdt_MLI.dta")
    apparie = oracle.merge(consommation, on=["hh_id", "prod_id"], how="outer", indicator=True, suffixes=("_o", ""))
    assert (apparie._merge == "both").all()
    assert egaux(apparie.depense_o, apparie.depense).all()
    stricts = strictement_egaux(apparie.depense_o, apparie.depense)
    assert stricts[apparie.prod_id != LOYER_IMPUTE].all()  # seul le loyer imputé (moindres carrés) s'écarte
    assert (apparie.label_o == apparie.label).all()
    assert (apparie.durable_o == apparie.durable).all()
    assert LIGNAGE.orphelines(CONSOMMATION, oracle.columns) == []
    assert LIGNAGE.orphelines(CONSOMMATION, consommation.columns) == []
    assert LIGNAGE.comparer(CONSOMMATION, oracle, consommation, ["hh_id", "prod_id"]) == {}


def test_revenus(produits):
    _, revenus = produits
    oracle = lire_oracle("TaxeIneq_inc_harm_MLI.dta")
    apparie = oracle.merge(revenus, on="pers_id", how="outer", indicator=True, suffixes=("_o", ""))
    assert (apparie._merge == "both").all()
    assert set(oracle.columns) == set(revenus.columns)
    for colonne in sorted(set(oracle.columns) - {"pers_id"}):
        attendu, obtenu = apparie[colonne + "_o"], apparie[colonne]
        if oracle[colonne].dtype == object:
            assert (attendu == obtenu).all(), colonne
        elif colonne == "cov_m_conso":  # somme du loyer imputé : bruit des moindres carrés
            assert egaux(attendu, obtenu).all(), colonne
        else:
            assert strictement_egaux(attendu, obtenu).all(), colonne
    assert LIGNAGE.orphelines(REVENUS, oracle.columns) == []
    assert LIGNAGE.orphelines(REVENUS, revenus.columns) == []
    assert LIGNAGE.comparer(REVENUS, oracle, revenus, ["pers_id"]) == {}


INDEPENDANTES_DES_TIRAGES = ["rev_i_autoconsommation", "rev_i_loyers_imputes", "rev_i_autres_transferts"]


def test_production_avec_les_tirages_de_numpy(produits):
    """Production (tirages de numpy, graine 150) : mêmes individus et mêmes colonnes non tirées que la réplique ;
    revenus d'activité de même ordre de grandeur que le fichier livré, sans être égaux."""
    from openfisca_mali.data.production import construire

    _, replique = produits
    _, production = construire(Path(ENQUETE))
    assert production.pers_id.tolist() == replique.pers_id.tolist()
    for colonne in [c for c in replique.columns if c.startswith("cov_")] + INDEPENDANTES_DES_TIRAGES:
        assert strictement_egaux(replique[colonne], production[colonne]).all(), colonne
    activite = [c for c in replique.columns if c.startswith("rev_i_") and c not in INDEPENDANTES_DES_TIRAGES]
    total_replique, total_production = replique[activite].sum().sum(), production[activite].sum().sum()
    assert total_replique != total_production
    assert abs(total_production / total_replique - 1) < 0.2
