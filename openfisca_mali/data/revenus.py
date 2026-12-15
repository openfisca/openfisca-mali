"""Revenus harmonisés par individu, EMOP 2011.

Réplique de ``02-prepare-data-mli/2b-gen-inc-data.do`` (projet TaxIneq, AFD, 2020), qui produit
``TaxeIneq_inc_harm_MLI.dta``. Entrées : les fichiers bruts de l'EMOP 2011 (INSTAT) et la consommation produite par
:mod:`.consommation` (le do-file lit ``TaxeIneq_prdt_MLI.dta``).

Run en ``float`` (simple précision) : les variables créées par ``gen`` sont arrondies en simple précision.

Revenus d'activité imputés. Quand le montant du dernier mois (w27, w35 pour l'emploi secondaire) manque ou vaut 0 et
que la tranche (w28, w36) est renseignée, le do-file tire un revenu au hasard (``set seed 150``, ``rnormal``) :
:func:`tirer_revenus_imputes` suit la même loi avec le générateur de numpy, les valeurs tirées diffèrent donc de celles
du fichier livré (le générateur de Stata n'est pas reproductible sans Stata). Pour une réplique du fichier livré, des
revenus imputés peuvent être fournis (argument ``tirages`` de :func:`construire_revenus`) ; le test de reproduction
les reprend du fichier livré. Questions ouvertes sur cette loi (non tranchées) : la tranche déclarée n'y joue pas,
puisque la moyenne et l'écart-type de chaque tranche sont pris sur ``logw27_n``, lui-même tiré sans lien avec w27 ; la
dernière tranche (``w27 >= 960000``) compte aussi les w27 manquants (convention de Stata) ; w28 = 8 (« ne sait pas »)
est imputé ; les tirages uniformes w28_u et w36_u ne servent qu'à faire avancer le générateur.

Constat sur le fichier livré (13/09/2020), reproduit : il vient d'une autre version que le do-file du dossier (qui
s'arrête sur ``exit`` avant la sauvegarde) ; ``cov_i_sexe`` y est recodé (1 « femme », 2 « homme »).
"""

import numpy as np
import pandas as pd

from openfisca_mali.data import emop_2011
from openfisca_mali.data._stata import DOUBLE, FLOAT, corriger_aberrants, f32, ge, le, lt, rowtotal, somme_collapse
from openfisca_mali.data.emop_2011 import CategorieSocioProfessionnelle as Csp
from openfisca_mali.data.emop_2011 import ModeAcquisition, TrancheRevenu

GRAINE = 150  # set seed du do-file (sans effet sur le générateur de numpy, gardée pour la lisibilité)
SEUIL_ABERRANTS = 4  # écarts-types
LOYER_IMPUTE = 83
AUTOCONSOMMATION = 200

# Branches (w15) et métiers (w14) de la nomenclature de l'enquête.
BRANCHES_AGRICOLES = [11, 12, 13, 14, 15, 16, 21, 22, 23, 50]
BRANCHES_PRIMAIRES = [11, 12, 13, 14, 15, 16, 21, 22, 23, 24, 30, 50]  # w15bis = 1
BRANCHES_AGROALIMENTAIRES = list(range(151, 160))  # w15bis = 2
BRANCHES_PUBLIQUES = [751, 752]  # administration générale ; prérogative publique
METIERS_LIBERAUX = [62, 63, 85, 94, 101, 103, 104, 105, 106, 108, 128, 196, 197, 203, 204, 205, 207]  # bnc
BRANCHE_SERVICE = 4  # variable branche

# Bornes des tranches de rémunération mensuelle (w28, w36) appliquées à w27 (w35).
TRANCHES = {
    TrancheRevenu.MOINS_30000: (1, 30_000),
    TrancheRevenu.DE_30000_A_60000: (30_000, 60_000),
    TrancheRevenu.DE_60001_A_120000: (60_000, 120_000),
    TrancheRevenu.DE_120001_A_240000: (120_000, 240_000),
    TrancheRevenu.DE_240001_A_480000: (240_000, 480_000),
    TrancheRevenu.DE_480001_A_960000: (480_000, 960_000),
    TrancheRevenu.PLUS_960000: (960_000, None),
}

ETIQUETTES = {
    "cov_m_urbain_rural": {1: "urbain", 2: "rural"},
    "cov_i_secteur_publique_prive": {1: "public", 2: "prive"},
    "cov_i_secteur_calage": {1: "agriculture", 2: "industrie", 3: "service"},
    "cov_i_secteur_formel_informel": {1: "formel", 2: "informel"},
    "cov_i_lien_cm": {
        1: "Chef du menage",
        2: "Conjoint du CM",
        3: "Enfant du chef/conjoint du CM",
        4: "Pere/mere du CM/conjoint du CM",
        5: "Autre parent du CM/conjoint du CM",
        6: "Autres personnes non apparentees",
        7: "Domestique",
    },
    "cov_i_secteur_activite": {
        1: "Actif agricole",
        2: "Salarie/dependant formel",
        3: "Salarie/dependant informel",
        4: "Independant",
    },
    "cov_i_categorie_CGU": {1: "CGU comm/prod A", 2: "CGU comm/prod B", 3: "CGU service"},
    "cov_i_classe_frequente": {1: "Maternelle", 2: "Primaire", 3: "Secondaire", 4: "Superieur"},
    "cov_i_sexe": {2: "homme", 1: "femme"},
    "cov_i_cadre": {2: "cadre", 1: "non-cadre"},
    "cov_i_statut_matrimonial": {1: "Marie", 2: "Celibataire", 3: "Veuf, Divorce", 4: "Non concerne"},
}

COLONNES = [
    "cov_m_region", "cov_m_urbain_rural", "pond_i", "cov_i_age", "cov_i_secteur_publique_prive",
    "cov_i_secteur_calage", "cov_m_taille", "cov_i_secteur_formel_informel", "cov_i_lien_cm",
    "cov_i_secteur_activite", "cov_i_categorie_CGU", "cov_i_classe_frequente", "hh_id", "pers_id", "cov_m_conso",
    "cov_m_conso_inclu_equipement", "rev_i_agricoles", "rev_i_salaires_formels", "rev_i_salaires_informels",
    "rev_i_autoconsommation", "rev_i_loyers_imputes", "rev_i_autres_transferts", "rev_i_autres",
    "rev_i_independants_taxe", "rev_i_independants_Ntaxe", "cov_i_sexe", "cov_i_cadre", "cov_i_statut_matrimonial",
]  # fmt: skip
REVENUS_ACTIVITE_PRINCIPALE = {  # colonne de sortie du revenu de l'activité principale selon sect
    1: "rev_i_agricoles",
    2: "rev_i_salaires_formels",
    3: "rev_i_salaires_informels",
}


def secteur(i):
    """Secteur de l'activité principale (``sect``, 1 à 7) et ses composantes, comme le do-file."""
    w14, w15, w16, w17, w24 = (i[c].astype(float) for c in ["w14", "w15", "w16", "w17", "w24"])
    age = i.m4.astype(float)
    agri = (w15.isin(BRANCHES_AGRICOLES) | (w14 == 541) | (le(w14, 462) & ge(w14, 446))).astype(float)
    agri[le(w15, 1)] = np.nan
    w15bis = pd.Series(np.nan, index=i.index)
    w15bis[w15.isin(BRANCHES_PRIMAIRES)] = 1
    w15bis[w15.isin(BRANCHES_AGROALIMENTAIRES)] = 2
    w15bis[w15bis.isna() & (w15 > 1) & w15.notna()] = 3
    serv = (i.branche == BRANCHE_SERVICE).astype(float)
    bnc = w14.isin(METIERS_LIBERAUX).astype(float)
    # CSP : 1 dépendant (salariés, apprentis, aides familiaux, ou payé par un salaire fixe), 2 indépendant.
    csp = pd.Series(np.nan, index=i.index)
    csp[
        (ge(w16, Csp.CADRE_SUPERIEUR) & le(w16, Csp.MANOEUVRE))
        | w16.isin([Csp.AIDE_FAMILIAL, Csp.APPRENTI])
        | (w24 == 1)
    ] = 1
    csp[w16.isin([Csp.PATRON, Csp.COMPTE_PROPRE])] = 2
    bulletin = (i.w26 == 1).astype(float)
    age_actif = ge(age, 15) & le(age, 98)
    public = pd.Series(np.nan, index=i.index)
    branche_publique = w15.isin(BRANCHES_PUBLIQUES) | (w14 == 340) | (w14 == 22) | (ge(w14, 546) & le(w14, 550))
    public[branche_publique & (agri == 0) & age_actif] = 1
    public[ge(w17, 2) & le(w17, 8) & (agri == 0) & age_actif] = 0
    sal_pub = pd.Series(np.nan, index=i.index)
    salarie_declare = ge(w16, Csp.CADRE_SUPERIEUR) & le(w16, Csp.MANOEUVRE) & (bulletin == 1) & (w24 == 1)
    sal_pub[salarie_declare & (public == 1)] = 1
    sal_pub[salarie_declare & (public == 0)] = 2
    formel = sal_pub.notna().astype(float)
    formel[lt(age, 15) | ge(age, 98.0000001) | (csp == 2) | (agri == 1) | csp.isna()] = np.nan
    sect = pd.Series(np.nan, index=i.index)
    a0 = agri == 0
    sect[a0 & (csp == 1) & (formel == 1)] = 2  # salarié/dépendant formel
    sect[a0 & (csp == 1) & (formel == 0)] = 3  # salarié/dépendant informel
    sect[a0 & (csp == 2) & (bnc == 0) & (serv == 0) & (w15bis == 2)] = 4  # CGU commerce/production A (agroalimentaire)
    sect[a0 & (csp == 2) & (bnc == 0) & (serv == 0) & (w15bis == 3)] = 5  # CGU commerce/production B
    sect[a0 & (csp == 2) & (bnc == 0) & (serv == 1)] = 6  # CGU services
    sect[a0 & (csp == 2) & (bnc == 1)] = 7  # indépendant BNC (professions libérales)
    sect[agri == 1] = 1  # agricole
    sect[lt(age, 15)] = np.nan
    w15_agrege = pd.Series(np.nan, index=i.index)
    w15_agrege[(w15 >= 11) & (w15 <= 50)] = 1
    w15_agrege[(w15 >= 99) & (w15 <= 454)] = 2
    w15_agrege[(w15 >= 455) & (w15 <= 990)] = 3
    calage = pd.Series(np.nan, index=i.index)
    calage[sect == 1] = 1
    calage[(sect >= 2) & sect.notna() & (w15_agrege == 2)] = 2
    calage[(sect >= 2) & sect.notna() & (w15_agrege == 3)] = 3
    return pd.DataFrame({"sect": sect, "sal_pub": sal_pub, "formel": formel, "calage": calage})


def tirer_logarithmes(montant, tranche, generateur):
    """Loi de l'imputation du do-file pour une activité : logarithme du revenu mensuel tiré pour chaque individu.

    ``logw27_n`` ~ N(moyenne, écart-type de log w27) pour tous ; pour la tranche k, N(moyenne, écart-type de
    ``logw27_n`` sur les individus dont w27 tombe dans la tranche k) ; « ne sait pas » : la loi de ``logw27_n``.
    """
    with np.errstate(divide="ignore", invalid="ignore"):
        log_montant = f32(np.log(montant.where(montant > 0)))
    moyenne, ecart_type = log_montant.mean(), log_montant.std(ddof=1)
    log_n = pd.Series(f32(generateur.normal(moyenne, ecart_type, len(montant))).values, index=montant.index)
    tire = pd.Series(np.nan, index=montant.index)
    for k, (bas, haut) in TRANCHES.items():
        dans = ge(montant, bas) & (lt(montant, haut) if haut is not None else True)
        cible = tranche == k
        tire[cible] = f32(generateur.normal(log_n[dans].mean(), log_n[dans].std(ddof=1), int(cible.sum()))).values
    cible = tranche == TrancheRevenu.NE_SAIT_PAS
    tire[cible] = f32(generateur.normal(moyenne, ecart_type, int(cible.sum()))).values
    return tire


def tirer_revenus_imputes(base, graine=GRAINE):
    """Revenus annuels imputés (12 × exp du logarithme tiré), activités principale et secondaire, par individu."""
    generateur = np.random.default_rng(graine)
    imputes = []
    for montant, tranche in (("w27", "w28"), ("w35", "w36")):
        log_tire = tirer_logarithmes(base[montant].astype(float), base[tranche], generateur)
        imputes.append(f32(12 * f32(np.exp(log_tire))))
    return tuple(imputes)


def preparer(enquete, consommation, depenses):
    """Base individuelle (P3) avec les variables intermédiaires du do-file, avant imputation et correction."""
    i = emop_2011.lire(enquete, emop_2011.FICHIER_INDIVIDUS_P3, emop_2011.COLONNES_P3)
    i["hh_id"] = emop_2011.menage(i.idmenage)
    i["pers_id"] = i.hh_id + "0" + i.refmembre.astype("int64").astype(str)
    i = i.join(secteur(i))
    i["v2"] = i.w18d == 1  # numéro d'identifiant fiscal : indépendant taxé
    i["inc1"] = f32(i.w27 * 12).fillna(0)
    i["inc2"] = f32(i.w35 * 12).fillna(0)
    i["a_imputer1"] = (i.inc1 == 0) & i.w28.notna()
    i["a_imputer2"] = (i.inc2 == 0) & i.w36.notna()
    i["taille_p3"] = i.groupby("idmenage").idmenage.transform("size")

    # Classe fréquentée (P1), appariée sur le ménage et le numéro du membre.
    p1 = emop_2011.lire(enquete, emop_2011.FICHIER_INDIVIDUS_P1, ["Id_Menage", "RefMembre", "E6"])
    e6 = p1.E6.astype(float)
    educ = pd.Series(np.nan, index=p1.index)
    educ[e6 == 0] = 1  # maternelle
    educ[ge(e6, 1) & le(e6, 5)] = 2  # primaire
    educ[ge(e6, 6) & le(e6, 10)] = 3  # secondaire
    educ[e6 == 11] = 4  # supérieur
    p1 = pd.DataFrame({"hh_id": emop_2011.menage(p1.Id_Menage), "refmembre": p1.RefMembre, "educ_harm": educ})
    assert not p1.duplicated(["hh_id", "refmembre"]).any()
    i["educ_harm"] = i[["hh_id", "refmembre"]].merge(p1, how="left", on=["hh_id", "refmembre"]).educ_harm.values

    # Transferts reçus des migrants (MT5*), par ménage (grappe, ménage).
    t = emop_2011.lire(enquete, emop_2011.FICHIER_TRANSFERTS)
    t["trf"] = rowtotal(*[t[c] for c in t.columns if c.startswith("MT5")]).values
    t = t.rename(columns={"Menage": "menage", "Grappe": "grappe"})[["menage", "grappe", "trf"]]
    i["trf"] = i[["menage", "grappe"]].merge(t, how="left", on=["menage", "grappe"]).trf.values

    # Cadeaux reçus (dépenses acquises par cadeau), par ménage.
    d = depenses[depenses.V11 == ModeAcquisition.CADEAU]
    trim = pd.Series(np.nan, index=d.index)
    trim[d.V12 == 2] = f32(d.V10[d.V12 == 2])
    trim[d.V12 == 1] = f32(d.V10[d.V12 == 1] * 4 * 3)
    an = pd.Series(np.nan, index=d.index)
    an[d.V12 == 3] = f32(d.V10[d.V12 == 3])
    cadeaux = d.assign(trim=trim.fillna(0), an=an.fillna(0)).groupby("Id_Menage")[["trim", "an"]].sum()
    cadeaux = rowtotal(cadeaux.trim, cadeaux.an)
    cadeaux.index = emop_2011.menage(cadeaux.index.to_series())

    # Consommation du ménage (TaxeIneq_prdt_MLI) : hors équipement, avec équipement, autoconsommation, loyer imputé.
    conso = somme_collapse(consommation, ["hh_id", "durable"], "depense").unstack("durable")
    taille = i.taille.astype(float)
    i["cov_m_conso"] = i.hh_id.map(conso[0.0]).values
    i["cov_m_conso_inclu_equipement"] = i.hh_id.map(rowtotal(conso[0.0], conso[1.0])).values
    par_menage = consommation.set_index("hh_id")
    for colonne, produit in (("autoconsommation", AUTOCONSOMMATION), ("loyer", LOYER_IMPUTE)):
        montant = par_menage[par_menage.prod_id == produit].depense
        i[colonne + "_tete"] = f32(i.hh_id.map(montant).values / taille).values
    i["cadeaux_tete"] = f32(i.hh_id.map(cadeaux).values / taille).values
    i["trf_tete"] = f32(i.trf / taille).values
    return i


def assembler(i, impute1, impute2, corriger=True):
    """Table TaxeIneq_inc_harm_MLI à partir de la base préparée et des revenus imputés (annuels, par individu)."""
    inc1 = i.inc1.copy()
    inc1[i.inc1 == 0] = impute1[i.inc1 == 0]
    inc1[(i.inc1 == 0) & i.w28.isna()] = np.nan
    inc2 = i.inc2.copy()
    inc2[i.inc2 == 0] = impute2[i.inc2 == 0]
    inc2[(i.inc2 == 0) & i.w36.isna()] = np.nan
    sect = i.sect
    independant = (sect >= 4) & (sect <= 7)
    secteur_activite = sect.where(sect <= 3)
    secteur_activite[independant] = 4
    cgu = pd.Series(np.nan, index=i.index)
    for k, s in ((1, 4), (2, 5), (3, 6)):
        cgu[(secteur_activite == 4) & (sect == s) & i.v2] = k

    def revenu(condition):
        return f32(inc1.where(condition)).fillna(0)

    out = pd.DataFrame(
        {
            "cov_m_region": i.region,
            "cov_m_urbain_rural": i.milieu,
            "pond_i": i.w1p3,
            "cov_i_age": i.m4.astype(float),
            "cov_i_secteur_publique_prive": i.sal_pub,
            "cov_i_secteur_calage": i.calage,
            "cov_m_taille": i.taille_p3,
            "cov_i_secteur_formel_informel": i.formel.map({1.0: 1.0, 0.0: 2.0}),
            "cov_i_lien_cm": i.m5.astype(float),
            "cov_i_secteur_activite": secteur_activite,
            "cov_i_categorie_CGU": cgu,
            "cov_i_classe_frequente": i.educ_harm,
            "hh_id": i.hh_id,
            "pers_id": i.pers_id,
            "cov_m_conso": i.cov_m_conso,
            "cov_m_conso_inclu_equipement": i.cov_m_conso_inclu_equipement,
            "rev_i_agricoles": revenu(sect == 1),
            "rev_i_salaires_formels": revenu(sect == 2),
            "rev_i_salaires_informels": revenu(sect == 3),
            "rev_i_autoconsommation": i.autoconsommation_tete.fillna(0),
            "rev_i_loyers_imputes": i.loyer_tete.fillna(0),
            "rev_i_autres_transferts": i.trf_tete.fillna(0),
            "rev_i_autres": rowtotal(inc2, i.cadeaux_tete),
            "rev_i_independants_taxe": revenu(independant & i.v2),
            "rev_i_independants_Ntaxe": revenu(independant & ~i.v2),
            "cov_i_sexe": i.m3.map({1: 2, 2: 1}),  # fichier livré : 1 = 2 « homme », 2 = 1 « femme »
            "cov_i_cadre": i.w16.astype(float).replace({1: 2, 2: 2, 3: 1, 4: 1, 5: 1, 6: 1, 7: 1, 8: 1, 9: 1}),
            "cov_i_statut_matrimonial": i.m6.astype(float).replace({1: 1, 2: 1, 3: 1, 4: 2, 5: 3, 6: 3, 7: 4}),
        }
    )
    if corriger:
        for c in [c for c in out.columns if c.startswith("rev_i_")] + ["cov_m_conso"]:
            stockage = DOUBLE if c == "cov_m_conso" else FLOAT
            out[c] = corriger_aberrants(out[c], SEUIL_ABERRANTS, type_log=FLOAT, stockage=stockage)
    return out[COLONNES].reset_index(drop=True)


def construire_revenus(enquete, consommation, depenses=None, tirages=None, graine=GRAINE):
    """``TaxeIneq_inc_harm_MLI`` : une ligne par individu de P3.

    ``tirages`` : fonction de la base préparée (:func:`preparer`) rendant les revenus annuels imputés des activités
    principale et secondaire (deux Series sur l'index de la base) ; à défaut, :func:`tirer_revenus_imputes`.
    """
    if depenses is None:
        depenses = emop_2011.lire_depenses(enquete)
    base = preparer(enquete, consommation, depenses)
    impute1, impute2 = tirages(base) if tirages is not None else tirer_revenus_imputes(base, graine)
    return assembler(base, impute1, impute2)
