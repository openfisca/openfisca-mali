"""Dépenses de consommation par ménage et par produit, EMOP 2011.

Réplique de ``02-prepare-data-mli/2a-gen-cons-data.do`` (projet TaxIneq, AFD, 2020), qui produit
``TaxeIneq_prdt_MLI.dta``. Entrées : les fichiers bruts de l'EMOP 2011 (INSTAT) et la table des produits
``parametres/produits_emop_2011.csv`` (libellé du classeur TaxIneq ``Produits_MLI.xlsx``, feuille ``Prdts+taxe_MLI`` ;
poste de dépense recopié du do-file).

Constats sur le fichier livré, reproduits :

- le run a été fait en ``set type double`` (absent du do-file) : les variables créées sont en double précision ;
- les produits des postes dont les valeurs aberrantes sont corrigées perdent leur libellé (passage par ``reshape``).

Chaque table ou variable par ménage est une fonction marquée ``@variable`` dont les paramètres nomment ce qu'elle
lit ; le graphe (``GRAPHE``) en est dérivé. Entrées : les tables ``depenses`` et ``menages`` (Base_Menage_passage_1),
la variable ``idmenage`` de P3. Le nœud final ``consommation`` est l'entrée du même nom du graphe des revenus.

Le loyer imputé des propriétaires (produit 83) est la prédiction d'une régression par moindres carrés ordinaires du
logarithme du loyer des locataires sur les caractéristiques du logement ; il diffère du fichier livré de moins de
2e-7 FCFA (algorithme des moindres carrés, numpy contre ``regress``).
"""

import sys
from importlib import resources

import numpy as np
import pandas as pd

from openfisca_mali.data import emop_2011
from openfisca_mali.data._lignage import Graphe, variable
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
ALIMENTATION, TEXTILE, INFORMATION, SANTE, EQUIPEMENT, TRANSPORT = 1, 11, 8, 10, 5, 12
CORRECTIONS = {
    ALIMENTATION: [2] + list(range(101, 121)),
    TEXTILE: [3, 4, 40],  # Textile/chaussures/bijoux
    INFORMATION: [22, 23, 24, 34],  # Info & Communication
    SANTE: [15, 16, 17, 44, 78],
    EQUIPEMENT: list(range(51, 71)) + [72, 73, 74, 75, 76, 77, 79, 80, 81],
    TRANSPORT: [19, 20, 21],
}

# Régresseurs du loyer (``$xvar``) : continus, puis facteurs (``i.``) en indicatrices, première modalité en référence.
CONTINUS = ["nbr_piece_log", "conso_hl_tet"]
FACTEURS = ["nature_toit", "nature_mure", "nature_sol", "evac_eaux", "aisance", "approv_eau", "Milieu", "region"]


def gen(x):
    return stocker(x, TYPE)


@variable
def produits():
    """Table des produits : prod_id, libellé, poste."""
    with resources.files("openfisca_mali.data.parametres").joinpath("produits_emop_2011.csv").open() as f:
        return pd.read_csv(f, keep_default_na=False).set_index("prod_id")


@variable
def depenses_menage(depenses):
    """Dépenses trimestrielles et annuelles par ménage et produit, achats d'une part, autoconsommation de l'autre.

    ``collapse (sum)`` par ménage, passage, produit et mode d'acquisition, puis ``reshape wide`` et somme des
    passages par ménage. Rend un tableau large indexé par ``Id_Menage`` : ``dep_prd_trim_<i>``, ``dep_prd_an_<i>``
    (achats) et ``autocon_trim_<i>`` (autoconsommation), réindexé par ``hh_id``.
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
    m = achats.join(auto, how="outer")
    m.index = emop_2011.menage(m.index.to_series())
    m.index.name = "hh_id"
    return m


@variable
def logement(menages, depenses_menage):
    """Caractéristiques du logement (Base_Menage_passage_1), regroupements du do-file, alignées sur les ménages qui
    ont des dépenses."""
    menages = menages.set_axis(emop_2011.menage(menages.Id_Menage))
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
    return depenses_menage[[]].join(car, how="left")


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


@variable
def conso_tot(depenses_menage):
    m = depenses_menage
    return rowtotal(
        *[m[f"dep_prd_an_{i}"] for i in PRODUITS_ANNUELS],
        *[m[f"dep_prd_trim_{i}"] for i in PRODUITS_TRIMESTRIELS],
        *[m[f"autocon_trim_{i}"] for i in PRODUITS_TRIMESTRIELS],
        type_=TYPE,
    )


@variable
def auto_conso(depenses_menage):
    return rowtotal(*[depenses_menage[f"autocon_trim_{i}"] for i in PRODUITS_TRIMESTRIELS], type_=TYPE)


@variable
def taille_men(idmenage, depenses_menage):
    """Nombre de membres (P3) des ménages qui ont des dépenses."""
    taille = idmenage.groupby(emop_2011.menage(idmenage)).size()
    assert taille.index.is_unique
    return depenses_menage[[]].assign(taille_men=taille).taille_men


@variable
def conso_hl(conso_tot, depenses_menage):
    """Consommation hors loyer payé."""
    return gen(conso_tot - depenses_menage.dep_prd_trim_5)


@variable
def conso_hl_tet(conso_hl, taille_men):
    with np.errstate(divide="ignore", invalid="ignore"):
        return gen(np.log(conso_hl / taille_men))


@variable
def loyer_impute_annuel(logement, conso_hl_tet):
    """Loyer annuel imputé aux propriétaires (produit 83)."""
    return loyer_impute(logement.assign(conso_hl_tet=conso_hl_tet))


@variable
def depenses_produits(depenses_menage, auto_conso, loyer_impute_annuel, produits):
    """Une ligne par ménage et produit (hh_id, prod_id, depense, label, post), avant correction."""
    m = depenses_menage.assign(**{f"dep_prd_an_{LOYER_IMPUTE}": loyer_impute_annuel})
    lignes = []
    for i in PRODUITS_TRIMESTRIELS + PRODUITS_ANNUELS + [LOYER_IMPUTE]:
        termes = [m[c] for c in (f"dep_prd_trim_{i}", f"dep_prd_an_{i}") if c in m]
        lignes.append(pd.DataFrame({"hh_id": m.index, "prod_id": i, "depense": rowtotal(*termes, type_=TYPE).values}))
    lignes.append(pd.DataFrame({"hh_id": m.index, "prod_id": AUTOCONSOMMATION, "depense": auto_conso.values}))
    p = pd.concat(lignes, ignore_index=True)
    p["label"] = p.prod_id.map(produits.label).fillna("")
    p["post"] = p.prod_id.map(produits.post)
    return p


def corriger_poste(p, poste):
    """Somme par ménage et produit, passage en large, correction des produits du poste, retour en long."""
    x = p[p.post == poste]
    large = x.groupby(["hh_id", "prod_id"]).depense.sum().unstack("prod_id")
    for produit in CORRECTIONS[poste]:
        large[produit] = corriger_aberrants(large[produit], SEUIL_ABERRANTS, type_log=TYPE, stockage=TYPE)
    longue = large.stack(future_stack=True).rename("depense").reset_index()
    longue["post"] = poste
    longue["label"] = ""  # perdu par le reshape du do-file
    return longue


@variable
def poste_alimentation(depenses_produits):
    return corriger_poste(depenses_produits, ALIMENTATION)


@variable
def poste_textile(depenses_produits):
    return corriger_poste(depenses_produits, TEXTILE)


@variable
def poste_information(depenses_produits):
    return corriger_poste(depenses_produits, INFORMATION)


@variable
def poste_sante(depenses_produits):
    return corriger_poste(depenses_produits, SANTE)


@variable
def poste_equipement(depenses_produits):
    return corriger_poste(depenses_produits, EQUIPEMENT)


@variable
def poste_transport(depenses_produits):
    return corriger_poste(depenses_produits, TRANSPORT)


@variable
def depenses_corrigees(
    depenses_produits,
    poste_alimentation,
    poste_textile,
    poste_information,
    poste_sante,
    poste_equipement,
    poste_transport,
):
    """Postes non corrigés (ordre d'origine), puis chaque poste corrigé dans l'ordre du do-file : même ordre de lignes
    que les remplacements successifs du do-file (chaque correction ne lit que les lignes de son poste)."""
    p = depenses_produits
    return pd.concat(
        [
            p[~p.post.isin(CORRECTIONS)],
            poste_alimentation,
            poste_textile,
            poste_information,
            poste_sante,
            poste_equipement,
            poste_transport,
        ],
        ignore_index=True,
    )


@variable
def consommation(depenses_corrigees):
    """``TaxeIneq_prdt_MLI`` : une ligne par ménage et produit (hh_id, prod_id, depense, label, durable)."""
    p = depenses_corrigees.assign(durable=(depenses_corrigees.post == POSTE_EQUIPEMENT).astype(float))
    return p[["hh_id", "prod_id", "depense", "label", "durable"]].reset_index(drop=True)


GRAPHE = Graphe(sys.modules[__name__])


def entrees(enquete, depenses):
    """Entrées du graphe : tables ``depenses`` et ``menages``, variable ``idmenage`` de P3."""
    return {
        "depenses": depenses,
        "menages": emop_2011.lire(enquete, emop_2011.FICHIER_MENAGES),
        "idmenage": emop_2011.lire(enquete, emop_2011.FICHIER_INDIVIDUS_P3, ["idmenage"]).idmenage,
    }


def calculer(enquete, depenses=None, cibles=("consommation",), cache=None):
    """Toutes les tables nécessaires aux ``cibles`` (``{nom: valeur}``, intermédiaires comprises)."""
    if depenses is None:
        depenses = emop_2011.lire_depenses(enquete)
    return GRAPHE.calculer(list(cibles), entrees(enquete, depenses), cache)


def construire_consommation(enquete, depenses=None):
    """``TaxeIneq_prdt_MLI`` : une ligne par ménage et produit (hh_id, prod_id, depense, label, durable)."""
    return calculer(enquete, depenses)["consommation"]
