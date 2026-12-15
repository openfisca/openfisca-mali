"""Fichiers et nomenclature de l'EMOP 2011 (INSTAT, Mali) utilisés par la préparation des données.

Les libellés sont ceux des étiquettes de valeurs des fichiers bruts. Identifiants : ``Id_Menage``/``idmenage``
(13 caractères) se termine par 7 caractères de passage ; le ménage TaxIneq ``hh_id`` est la chaîne sans eux, et
l'individu ``pers_id`` = ``hh_id`` + ``"0"`` + numéro du membre (``refmembre``).
"""

from enum import IntEnum

import pandas as pd

# Fichiers bruts (dossier DONNEES de l'EMOP 2011).
FICHIER_DEPENSES = "Depenses_Consommation ensemble_Coefficie_Thomas_TP_ber.dta"
FICHIER_MENAGES = "Base_Menage_passage_1.dta"
FICHIER_INDIVIDUS_P1 = "Base_Individu_Definitif_P1.dta"
FICHIER_INDIVIDUS_P3 = "Base_Individu_Definitif_P3.dta"
FICHIER_TRANSFERTS = "EMOP_Migration_Transferts_2_dec.dta"
FICHIERS = [FICHIER_DEPENSES, FICHIER_MENAGES, FICHIER_INDIVIDUS_P1, FICHIER_INDIVIDUS_P3, FICHIER_TRANSFERTS]

# Colonnes lues (le fichier des dépenses pèse 1 Go : il est lu par blocs, sur ces seules colonnes).
COLONNES_DEPENSES = ["Id_Menage", "V06", "V900", "V10", "V11", "V12"]
COLONNES_P3 = [
    "idmenage", "refmembre", "menage", "grappe", "region", "milieu", "taille", "w1p3",
    "m3", "m4", "m5", "m6", "branche",
    "w14", "w15", "w16", "w17", "w18d", "w24", "w26", "w27", "w28", "w35", "w36",
]  # fmt: skip
LONGUEUR_PASSAGE = 7


class ModeAcquisition(IntEnum):
    """V11 — mode d'acquisition."""

    ACHAT = 1
    AUTOCONSOMMATION = 2
    CADEAU = 3


class Frequence(IntEnum):
    """V12 — période de référence de la dépense."""

    SEMAINE = 1
    TRIMESTRE = 2
    ANNUEL = 3


class StatutOccupation(IntEnum):
    """L12 — statut d'occupation du logement."""

    PROPRIETAIRE_AVEC_TITRE = 1
    PROPRIETAIRE_SANS_TITRE = 2
    LOCATAIRE = 3
    LOGE_PAR_EMPLOYEUR = 4
    LOGE_GRATUITEMENT = 5
    AUTRE = 6


class CategorieSocioProfessionnelle(IntEnum):
    """w16 — catégorie socioprofessionnelle (emploi principal)."""

    CADRE_SUPERIEUR = 1
    CADRE_MOYEN = 2
    EMPLOYE = 3
    OUVRIER = 4
    MANOEUVRE = 5
    PATRON = 6
    COMPTE_PROPRE = 7
    APPRENTI = 8
    AIDE_FAMILIAL = 9


class TrancheRevenu(IntEnum):
    """w28 (emploi principal) et w36 (secondaire) — tranche de rémunération mensuelle, si le montant manque."""

    MOINS_30000 = 1
    DE_30000_A_60000 = 2
    DE_60001_A_120000 = 3
    DE_120001_A_240000 = 4
    DE_240001_A_480000 = 5
    DE_480001_A_960000 = 6
    PLUS_960000 = 7
    NE_SAIT_PAS = 8


def menage(identifiant):
    """``hh_id`` : identifiant du ménage sans les caractères de passage."""
    return identifiant.str[:-LONGUEUR_PASSAGE]


def lire(enquete, fichier, colonnes=None, taille_bloc=None):
    """Lit un fichier brut sans convertir les étiquettes ; par blocs de ``taille_bloc`` lignes si demandé."""
    chemin = enquete / fichier
    if taille_bloc is None:
        return pd.read_stata(chemin, columns=colonnes, convert_categoricals=False)
    with pd.read_stata(chemin, columns=colonnes, convert_categoricals=False, chunksize=taille_bloc) as lecteur:
        return pd.concat(list(lecteur), ignore_index=True)


def lire_depenses(enquete):
    """Dépenses de consommation (7 colonnes utiles sur un fichier de 1 Go), lues par blocs."""
    return lire(enquete, FICHIER_DEPENSES, COLONNES_DEPENSES, taille_bloc=500_000)
