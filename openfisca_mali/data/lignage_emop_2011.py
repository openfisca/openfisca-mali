"""Lignage des fichiers TaxIneq produits à partir de l'EMOP 2011 : une déclaration par colonne.

Les fichiers préparent l'EMOP 2011 pour être injectée dans openfisca-ceq-afrique-ouest. Pour chaque colonne : l'étape
qui la calcule (nœud du graphe des revenus ou de la consommation), les variables brutes lues, dérivées du graphe
(``EMOP.individus_p3`` = ``Base_Individu_Definitif_P3.dta``, la variable ``taille`` y étant nommée ``taille_menage`` ;
tables ``EMOP.individus_p1``, ``EMOP.transferts``, ``EMOP.depenses``, ``EMOP.menages`` = ``Base_Menage_passage_1``),
les variables du modèle qu'elle alimente (``data_ceq_correspondence`` d'openfisca-ceq-afrique-ouest), la trace du
do-file TaxIneq de départ (racine : dossier ``do`` du projet TaxIneq) et son statut de vérification contre les fichiers
Stata livrés. Rendu : ``python -m openfisca_mali.data lignage``.

Le do-file des revenus du dossier s'arrête sur ``exit`` (l. 766) : les traces au-delà (``cov_i_sexe``, ``cov_i_cadre``,
``cov_i_statut_matrimonial``, ``pond_i``) désignent des lignes que cette version n'exécute pas ; le fichier livré vient
d'une version qui les exécute. Les montants de revenus et ``cov_m_conso`` passent ensuite par la correction des
valeurs aberrantes (``2b-gen-inc-data.do``, l. 789), les dépenses par celle de leur poste (``2a-gen-cons-data.do``).
"""

from openfisca_mali.data._lignage import Colonne, Lignage
from openfisca_mali.data.consommation import GRAPHE as GRAPHE_CONSOMMATION
from openfisca_mali.data.revenus import GRAPHE

REVENUS = "TaxeIneq_inc_harm_MLI.dta"
CONSOMMATION = "TaxeIneq_prdt_MLI.dta"
INC = "02-prepare-data-mli/2b-gen-inc-data.do"
CONS = "02-prepare-data-mli/2a-gen-cons-data.do"
MOINDRES_CARRES = 1e-12  # loyer imputé : numpy contre regress, en double précision
R = "openfisca_mali.data.revenus"
C = "openfisca_mali.data.consommation"
TIRAGES = (
    "revenus imputés (tirages rnormal de Stata, non reproductibles) repris du fichier livré : nœud revenus_imputes "
    "imposé par tirages_de_l_oracle du test"
)

MODELE = "openfisca-ceq-afrique-ouest"
VARIABLES_DU_MODELE = {
    "hh_id": "household_id",
    "pers_id": "person_id",
    "pond_i": "person_weight",
    "cov_i_lien_cm": "household_role_index",
    "rev_i_autoconsommation": "autoconsumption",
    "rev_i_autres": "other_income",
    "rev_i_autres_transferts": "gifts_sales_durables",
    "rev_i_loyers_imputes": "imputed_rent",
    "rev_i_agricoles": "revenu_agricole",
    "rev_i_independants_Ntaxe": "revenu_informel_non_salarie",
    "rev_i_independants_taxe": "revenu_non_salarie",
    "rev_i_salaires_formels": "salaire",
    "rev_i_salaires_informels": "revenu_informel_salarie",
    "cov_i_categorie_CGU": "categorie_cgu",
    "cov_i_cadre": "cadre",
    "cov_i_classe_frequente": "eleve_enseignement_niveau",
    "cov_i_secteur_formel_informel": "secteur_formel",
    "cov_i_secteur_activite": "secteur_activite",
    "cov_i_secteur_calage": "secteur_calage",
    "cov_i_secteur_publique_prive": "secteur_public",
    "cov_i_statut_matrimonial": "statut_marital",
    "cov_m_urbain_rural": "urbain",
}
"""Colonne des revenus harmonisés -> variable d'openfisca-ceq-afrique-ouest (``data_ceq_correspondence``)."""

TABLES = {
    "depenses": "EMOP.depenses:depenses",
    "menages": "EMOP.menages:menages",
    "individus_p1": "EMOP.individus_p1:individus_p1",
    "transferts": "EMOP.transferts:transferts",
    "consommation": f"{CONSOMMATION}:consommation",
    "graine": "PARAMETRE:graine",
}


def _source(entree):
    """Nom d'entrée d'un graphe -> ``SOURCE:variable``."""
    return TABLES.get(entree, f"EMOP.individus_p3:{entree}")


def revenu(nom, ligne, motif, statut="verifiee", **autres):
    """Colonne des revenus : étape = nœud du même nom du graphe des revenus, entrées brutes = sa tranche amont."""
    cibles = (f"{MODELE}:{VARIABLES_DU_MODELE[nom]}",) if nom in VARIABLES_DU_MODELE else ()
    return Colonne(
        REVENUS,
        nom,
        f"{R}:{nom}",
        statut,
        reference=f"{INC}:{ligne}",
        motif=motif,
        entrees=tuple(_source(e) for e in GRAPHE.entrees_de(nom)),
        cibles=cibles,
        **autres,
    )


def consommation(nom, ligne, motif, statut="verifiee", **autres):
    """Colonne de la consommation (table ménage × produit) : étape = nœud final ``consommation``."""
    return Colonne(
        CONSOMMATION,
        nom,
        f"{C}:consommation",
        statut,
        reference=f"{CONS}:{ligne}",
        motif=motif,
        entrees=tuple(_source(e) for e in GRAPHE_CONSOMMATION.entrees_de("consommation")),
        **autres,
    )


def activite(nom, ligne, motif):
    return revenu(nom, ligne, motif, statut="conditionnelle", condition=TIRAGES)


LIGNAGE = Lignage(
    [
        # --- identifiants, poids, ménage ---
        revenu("hh_id", 582, "gen hh_id=hhid_bis"),
        revenu("pers_id", 583, 'gen pers_id=hh_id+"0"+string(refmembre)'),
        revenu("pond_i", 782, "rename w1p3 pond_i"),
        revenu("cov_m_region", 754, "cov_m_region"),
        revenu("cov_m_urbain_rural", 756, "cov_m_urbain_rural"),
        revenu("cov_m_taille", 761, "cov_m_taille"),
        revenu(
            "cov_m_conso",
            666,
            "rename depense0 cov_m_conso",
            statut="arrondi",
            tolerance=MOINDRES_CARRES,
            note="somme des dépenses non durables, dont le loyer imputé (moindres carrés)",
        ),
        revenu("cov_m_conso_inclu_equipement", 668, "egen cov_m_conso_inclu_equipement = rowtotal"),
        # --- covariables individuelles ---
        revenu("cov_i_age", 750, "cov_i_age"),
        revenu("cov_i_sexe", 774, 'recode sex (1 = 2 "homme")'),
        revenu("cov_i_lien_cm", 736, "cov_i_lien_cm"),
        revenu("cov_i_statut_matrimonial", 779, "recode mstatus_ind"),
        revenu("cov_i_classe_frequente", 752, "cov_i_classe_frequente"),
        revenu("cov_i_cadre", 777, "recode w16"),
        # --- secteurs ---
        revenu("cov_i_secteur_publique_prive", 745, "rename sal_pub"),
        revenu("cov_i_secteur_calage", 111, "gen cov_i_secteur_calage = 1 if sect == 1"),
        revenu("cov_i_secteur_formel_informel", 738, "cov_i_secteur_formel_informel"),
        revenu("cov_i_secteur_activite", 743, "rename sector_ind"),
        revenu("cov_i_categorie_CGU", 552, "cov_i_categorie_CGU=1 if sector_ind==4"),
        # --- revenus ---
        activite("rev_i_agricoles", 695, "gen rev_i_agricoles"),
        activite("rev_i_salaires_formels", 697, "gen rev_i_salaires_formels"),
        activite("rev_i_salaires_informels", 699, "gen rev_i_salaires_informels"),
        activite("rev_i_independants_taxe", 725, "rev_i_independants_taxe=inc_act1_ind"),
        activite("rev_i_independants_Ntaxe", 729, "rev_i_independants_Ntaxe=inc_act1_ind"),
        activite("rev_i_autres", 709, "rowtotal(inc_act2_ind cadeau)"),
        revenu("rev_i_autoconsommation", 701, "gen rev_i_autoconsommation"),
        revenu("rev_i_loyers_imputes", 703, "gen rev_i_loyers_imputes"),
        revenu("rev_i_autres_transferts", 705, "gen rev_i_autres_transferts"),
        # --- consommation ---
        consommation("hh_id", 230, "gen str hh_id = substr( Id_Menage"),
        consommation("prod_id", 390, "gen prod_id=indice"),
        consommation(
            "depense",
            388,
            "egen depense=rowtotal(dep_prd_trim_ dep_prd_an_)",
            statut="arrondi",
            tolerance=MOINDRES_CARRES,
            note="seul le loyer imputé (produit 83, moindres carrés) s'écarte, de moins de 2e-7 FCFA",
        ),
        consommation("label", 391, "keepusing(label)"),
        consommation("durable", 990, "gen durable=post == 5"),
    ]
)
