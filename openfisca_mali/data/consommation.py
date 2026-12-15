"""Dépenses de consommation par ménage et par produit, EMOP 2011.

Réplique de ``02-prepare-data-mli/2a-gen-cons-data.do`` (projet TaxIneq, AFD, 2020), qui produit
``TaxeIneq_prdt_MLI.dta``. Entrées : les fichiers bruts de l'EMOP 2011 (INSTAT) et la table des produits
``parametres/produits_emop_2011.csv`` (libellé du classeur TaxIneq ``Produits_MLI.xlsx``, feuille ``Prdts+taxe_MLI`` ;
poste de dépense recopié du do-file).

Constats sur le fichier livré, reproduits :

- le run a été fait en ``set type double`` (absent du do-file) : les variables créées sont en double précision ;
- les produits des postes dont les valeurs aberrantes sont corrigées perdent leur libellé (passage par ``reshape``).

Le loyer imputé des propriétaires (produit 83) est la prédiction d'une régression par moindres carrés ordinaires du
logarithme du loyer des locataires sur les caractéristiques du logement ; il diffère du fichier livré de moins de
2e-7 FCFA (algorithme des moindres carrés, numpy contre ``regress``).
"""

from importlib import resources

import numpy as np
import pandas as pd

from openfisca_mali.data import emop_2011
from openfisca_mali.data._stata import DOUBLE, corriger_aberrants, rowtotal, stocker
from openfisca_mali.data.emop_2011 import Frequence, ModeAcquisition, StatutOccupation

TYPE = DOUBLE  # type par défaut des variables créées par le run du do-file 2a

PRODUITS_TRIMESTRIELS = list(range(2, 51)) + list(range(101, 121))  # dep_prd_trim_*
PRODUITS_ANNUELS = list(range(51, 83))  # dep_prd_an_*
LOYER_IMPUTE = 83
AUTOCONSOMMATION = 200
POSTE_EQUIPEMENT = 5  # produits durables
SEUIL_ABERRANTS = 3  # écarts-types

# Postes dont les valeurs aberrantes sont corrigées, avec les produits concernés (ordre du do-file).
CORRECTIONS = [
    (1, [2] + list(range(101, 121))),  # Alimentation
    (11, [3, 4, 40]),  # Textile/chaussures/bijoux
    (8, [22, 23, 24, 34]),  # Info & Communication
    (10, [15, 16, 17, 44, 78]),  # Santé
    (5, list(range(51, 71)) + [72, 73, 74, 75, 76, 77, 79, 80, 81]),  # Équipement
    (12, [19, 20, 21]),  # Transport
]

# Régresseurs du loyer (``$xvar``) : continus, puis facteurs (``i.``) en indicatrices, première modalité en référence.
CONTINUS = ["nbr_piece_log", "conso_hl_tet"]
FACTEURS = ["nature_toit", "nature_mure", "nature_sol", "evac_eaux", "aisance", "approv_eau", "Milieu", "region"]


def gen(x):
    return stocker(x, TYPE)


def produits():
    """Table des produits : prod_id, libellé, poste."""
    with resources.files("openfisca_mali.data.parametres").joinpath("produits_emop_2011.csv").open() as f:
        return pd.read_csv(f, keep_default_na=False).set_index("prod_id")


def depenses_par_menage(depenses):
    """Dépenses trimestrielles et annuelles par ménage et produit, achats d'une part, autoconsommation de l'autre.

    ``collapse (sum)`` par ménage, passage, produit et mode d'acquisition, puis ``reshape wide`` et somme des
    passages par ménage. Rend un tableau large indexé par ``Id_Menage`` : ``dep_prd_trim_<i>``, ``dep_prd_an_<i>``
    (achats) et ``autocon_trim_<i>`` (autoconsommation).
    """
    d = depenses.rename(columns={"V06": "prdt", "V900": "passage", "V10": "depense", "V11": "mode_acq", "V12": "freq"})
    trim = pd.Series(np.nan, index=d.index)
    semaine, trimestre, annuel = (d.freq == f for f in (Frequence.SEMAINE, Frequence.TRIMESTRE, Frequence.ANNUEL))
    trim[trimestre] = gen(d.depense[trimestre])
    trim[semaine] = gen(d.depense[semaine] * 4 * 3)
    an = pd.Series(np.nan, index=d.index)
    an[annuel] = gen(d.depense[annuel])
    d = d.assign(trim=trim.fillna(0), an=an.fillna(0))
    c = (
        d.groupby(["Id_Menage", "passage", "prdt", "mode_acq"])
        .agg(trim=("trim", "sum"), an=("an", "sum"))
        .reset_index()
    )

    def large(mode, valeur, prefixe, liste):
        x = c[c.mode_acq == mode].pivot_table(index="Id_Menage", columns="prdt", values=valeur, aggfunc="sum")
        return pd.DataFrame({f"{prefixe}{i}": (x[i].fillna(0) if i in x else 0.0) for i in liste}, index=x.index)

    achats = large(ModeAcquisition.ACHAT, "trim", "dep_prd_trim_", PRODUITS_TRIMESTRIELS).join(
        large(ModeAcquisition.ACHAT, "an", "dep_prd_an_", PRODUITS_ANNUELS)
    )
    auto = large(ModeAcquisition.AUTOCONSOMMATION, "trim", "autocon_trim_", PRODUITS_TRIMESTRIELS)
    return achats.join(auto, how="outer")


def caracteristiques_logement(menages):
    """Caractéristiques du logement (Base_Menage_passage_1), regroupements du do-file."""
    car = pd.DataFrame(index=menages.index)
    car["nbr_piece_log"] = gen(np.log(1 + menages.L2.astype(float)))  # int8 : convertir avant le logarithme
    car["nature_toit"] = menages.L4.where(menages.L4 != 6, 5)  # tuile avec dalle
    car.loc[menages.L4.isin([7, 1, 3]), "nature_toit"] = 8  # natte, paille, chaume : autre
    car["nature_mure"] = menages.L3.where(menages.L3 != 2, 4)  # brique cuite : autre
    car["nature_sol"] = menages.L5.where(menages.L5 != 2, 5)  # bouse d'animaux : autre
    car["evac_eaux"] = menages.L10
    car["aisance"] = menages.L11.where(~menages.L11.isin([5, 6]), 4)  # nature, autres : latrines communes/autres
    car["approv_eau"] = menages.L8.where(~menages.L8.isin([7, 8]), 6)  # eau de surface, autres : puits non aménagé
    car["locataire"] = menages.L12
    with np.errstate(divide="ignore", invalid="ignore"):
        car["loyer_mensuel"] = gen(np.log(menages.L13)).where(menages.L12 == StatutOccupation.LOCATAIRE)
    car["Milieu"] = menages.Milieu
    car["region"] = menages.region
    return car


def loyer_impute(m):
    """Loyer annuel imputé aux propriétaires (``reg loyer_mensuel $xvar if locataire==3`` puis ``predict, xb``)."""
    complet = m[CONTINUS + FACTEURS].notna().all(axis=1) & np.isfinite(m[CONTINUS]).all(axis=1)
    locataires = m.locataire == StatutOccupation.LOCATAIRE
    estimation = complet & locataires & m.loyer_mensuel.notna() & np.isfinite(m.loyer_mensuel)
    niveaux = {f: sorted(m.loc[estimation, f].unique()) for f in FACTEURS}

    def regresseurs(selection):
        colonnes = {c: m.loc[selection, c].astype(float) for c in CONTINUS}
        for f in FACTEURS:
            for n in niveaux[f][1:]:
                colonnes[f"{f}_{n}"] = (m.loc[selection, f] == n).astype(float)
        x = pd.DataFrame(colonnes)
        x["_cons"] = 1.0
        return x

    beta, *_ = np.linalg.lstsq(regresseurs(estimation).values, m.loc[estimation, "loyer_mensuel"].values, rcond=None)
    xb = pd.Series(np.nan, index=m.index)
    xb[complet] = gen(regresseurs(complet).values @ beta).values
    loyer = pd.Series(np.nan, index=m.index)
    proprietaires = m.locataire.isin(
        [StatutOccupation.PROPRIETAIRE_AVEC_TITRE, StatutOccupation.PROPRIETAIRE_SANS_TITRE]
    )
    loyer[proprietaires] = gen(np.exp(xb[proprietaires]))
    loyer[locataires] = 0
    return gen(loyer * 12)


def menages_2a(enquete, depenses=None):
    """Tableau large par ménage (``hh_id``) : dépenses, caractéristiques du logement, loyer imputé."""
    if depenses is None:
        depenses = emop_2011.lire_depenses(enquete)
    m = depenses_par_menage(depenses)
    m["conso_tot"] = rowtotal(
        *[m[f"dep_prd_an_{i}"] for i in PRODUITS_ANNUELS],
        *[m[f"dep_prd_trim_{i}"] for i in PRODUITS_TRIMESTRIELS],
        *[m[f"autocon_trim_{i}"] for i in PRODUITS_TRIMESTRIELS],
        type_=TYPE,
    )
    m["auto_conso"] = rowtotal(*[m[f"autocon_trim_{i}"] for i in PRODUITS_TRIMESTRIELS], type_=TYPE)
    m.index = emop_2011.menage(m.index.to_series())
    m.index.name = "hh_id"

    individus = emop_2011.lire(enquete, emop_2011.FICHIER_INDIVIDUS_P3, ["idmenage"])
    taille = individus.groupby(emop_2011.menage(individus.idmenage)).size()
    assert taille.index.is_unique
    m["taille_men"] = taille

    menages = emop_2011.lire(enquete, emop_2011.FICHIER_MENAGES)
    menages.index = emop_2011.menage(menages.Id_Menage)
    m = m.join(caracteristiques_logement(menages), how="left")

    m["conso_hl"] = gen(m.conso_tot - m.dep_prd_trim_5)  # hors loyer payé
    with np.errstate(divide="ignore", invalid="ignore"):
        m["conso_hl_tet"] = gen(np.log(m.conso_hl / m.taille_men))
    m[f"dep_prd_an_{LOYER_IMPUTE}"] = loyer_impute(m)
    return m


def construire_consommation(enquete, depenses=None):
    """``TaxeIneq_prdt_MLI`` : une ligne par ménage et produit (hh_id, prod_id, depense, label, durable).

    Rend aussi le tableau large par ménage de :func:`menages_2a`.
    """
    m = menages_2a(enquete, depenses)
    table = produits()
    lignes = []
    for i in PRODUITS_TRIMESTRIELS + PRODUITS_ANNUELS + [LOYER_IMPUTE]:
        termes = [m[c] for c in (f"dep_prd_trim_{i}", f"dep_prd_an_{i}") if c in m]
        lignes.append(pd.DataFrame({"hh_id": m.index, "prod_id": i, "depense": rowtotal(*termes, type_=TYPE).values}))
    lignes.append(pd.DataFrame({"hh_id": m.index, "prod_id": AUTOCONSOMMATION, "depense": m.auto_conso.values}))
    p = pd.concat(lignes, ignore_index=True)
    p["label"] = p.prod_id.map(table.label).fillna("")
    p["post"] = p.prod_id.map(table.post)
    for poste, liste in CORRECTIONS:
        x = p[p.post == poste]
        large = x.groupby(["hh_id", "prod_id"]).depense.sum().unstack("prod_id")
        for produit in liste:
            large[produit] = corriger_aberrants(large[produit], SEUIL_ABERRANTS, type_log=TYPE, stockage=TYPE)
        longue = large.stack(future_stack=True).rename("depense").reset_index()
        longue["post"] = poste
        longue["label"] = ""  # perdu par le reshape du do-file
        p = pd.concat([p[p.post != poste], longue], ignore_index=True)
    p["durable"] = (p.post == POSTE_EQUIPEMENT).astype(float)
    return p[["hh_id", "prod_id", "depense", "label", "durable"]].reset_index(drop=True), m
