"""Cas types canoniques : ménages fictifs définis par leurs seuls attributs législatifs.

Les définitions (``canoniques.yaml``) donnent les salaires bruts et la pension brute en multiples du SMIG
mensuel (``marche_travail.smig_mensuel`` au 1er janvier de l'année simulée), la composition du ménage et le
statut marital. :func:`situation` les traduit en situation OpenFisca (variables natives : ``salaire_brut``,
``pension_retraite_brut``, ``conjoint_a_des_revenus``) ; le reste (``marie``, ``nombre_enfants_a_charge``,
cotisations, impôt sur les traitements et salaires) est calculé par le modèle.

Un cas amendé est un cas de base plus des modifications explicites :
``situation("couple_2_enfants", 2011, salaires_smig=[3, 1])``.

Le schéma (champs, conventions, valeur rendue) est celui des autres paquets pays d'Afrique de l'Ouest
(openfisca-senegal, openfisca-cote-d-ivoire), lu par openfisca-ceq-afrique-ouest. Le Mali n'a pas de
booléen propre. Le modèle n'impose pas les pensions : la pension n'entre que dans le revenu.
"""

from __future__ import annotations

from pathlib import Path

import yaml

FICHIER = Path(__file__).with_name("canoniques.yaml")
STATUTS = ("celibataire", "veuf_divorce")
CHAMPS = {"libelle", "salaires_smig", "pension_smig", "nombre_enfants", "statut"}
DEFAUTS = {"pension_smig": 0, "nombre_enfants": 0, "statut": "celibataire"}


def definitions() -> dict[str, dict]:
    """Définitions canoniques, valeurs par défaut comprises, dans l'ordre du fichier."""
    brutes = yaml.safe_load(FICHIER.read_text(encoding="utf-8"))
    return {nom: valider(nom, {**DEFAUTS, **cas}) for nom, cas in brutes.items()}


def valider(nom: str, cas: dict) -> dict:
    """Contrôle un cas (champs connus, montants positifs) ; lève ``ValueError``."""
    inconnus = set(cas) - CHAMPS
    if inconnus:
        raise ValueError(f"{nom} : champs inconnus {sorted(inconnus)}")
    if cas["statut"] not in STATUTS:
        raise ValueError(f"{nom} : statut {cas['statut']!r} inconnu (attendu : {STATUTS} ; un couple est marié)")
    salaires = cas["salaires_smig"]
    if len(salaires) not in (1, 2):
        raise ValueError(f"{nom} : un ou deux salaires attendus (personne de référence, conjoint)")
    if min(salaires) < 0 or cas["pension_smig"] < 0 or cas["nombre_enfants"] < 0:
        raise ValueError(f"{nom} : montants et nombre d'enfants positifs attendus")
    if int(cas["nombre_enfants"]) != cas["nombre_enfants"]:
        raise ValueError(f"{nom} : nombre d'enfants entier attendu")
    return cas


def smig_mensuel(tax_benefit_system, annee: int) -> float:
    """SMIG mensuel au 1er janvier de ``annee``."""
    return float(tax_benefit_system.parameters(f"{annee}-01-01").marche_travail.smig_mensuel)


def situation(nom: str, annee: int, tax_benefit_system=None, **modifications) -> dict:
    """Situation OpenFisca (entités) du cas ``nom`` pour l'année ``annee``, amendée par ``modifications``
    (champs de ``canoniques.yaml``)."""
    if tax_benefit_system is None:
        from openfisca_mali import CountryTaxBenefitSystem

        tax_benefit_system = CountryTaxBenefitSystem(coicop=False)
    cas = valider(nom, {**definitions()[nom], **modifications})
    smig = smig_mensuel(tax_benefit_system, annee)
    an = str(annee)
    couple = len(cas["salaires_smig"]) == 2
    salaires = [12 * multiple * smig for multiple in cas["salaires_smig"]]
    pension = 12 * cas["pension_smig"] * smig

    def adulte(age: int, salaire: float, autre_revenu: float, pension: float = 0.0):
        individu = {
            "date_naissance": {"ETERNITY": f"{annee - age}-01-01"},
            "salaire_brut": {an: salaire},
            "conjoint_a_des_revenus": {an: couple and autre_revenu > 0},
        }
        if pension > 0:
            individu["pension_retraite_brut"] = {an: pension}
        return individu

    individus = {
        "reference": adulte(67 if pension > 0 else 40, salaires[0], salaires[1] if couple else 0.0, pension)
    }
    menage = {"personne_de_reference": ["reference"], "enfants": []}
    if couple:
        individus["conjoint"] = adulte(38, salaires[1], salaires[0] + pension)
        menage["conjoint"] = ["conjoint"]
    for i in range(int(cas["nombre_enfants"])):
        enfant = f"enfant_{i + 1}"
        individus[enfant] = {"date_naissance": {"ETERNITY": f"{annee - 2 * i - 3}-12-15"}}
        menage["enfants"].append(enfant)
    return {"persons": individus, "households": {"menage": menage}}
