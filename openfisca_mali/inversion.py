import numpy as np


from openfisca_core.model_api import *
from openfisca_mali.entities import *
from openfisca_mali.variables.prelevements_obligatoires.impots_directs import (
    taux_impot_revenus_fonciers,
    taux_impot_revenus_valeurs_mobilieres,
    )


class autres_revenus_du_capital_brut(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    label = "Revenu des capitaux brut"

    def formula(individu, period, parameters):
        # Avant l'IRVM de 1999 (non modélisé) : brut = net.
        return individu('autres_revenus_du_capital', period)

    def formula_1999_01_01(individu, period, parameters):
        # IRVM proportionnel retenu à la source : net = (1 - t) brut.
        taux = taux_impot_revenus_valeurs_mobilieres(individu, period, parameters)
        return individu('autres_revenus_du_capital', period) / (1 - taux)


class revenu_foncier_brut(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    label = "Revenu locatif (foncier) brut"

    def formula(individu, period, parameters):
        # Avant l'IRF de 1998 (non modélisé) : brut = net.
        return individu('revenu_locatif', period)

    def formula_1998_01_01(individu, period, parameters):
        # IRF proportionnel sur le revenu brut foncier : net = (1 - t) brut.
        taux = taux_impot_revenus_fonciers(individu, period, parameters)
        return individu('revenu_locatif', period) / (1 - taux)


class revenu_non_salarie_brut(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    label = "Revenu non salarie brut"

    def formula(individu, period, parameters):
        return individu('revenu_non_salarie', period)


class pension_retraite_brut(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR

    def formula(individu, period, parameters):
        return individu('pension_retraite', period)


class salaire_brut(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    label = "Salaire brut"

    def formula(person, period, parameters):
        salaire = person('salaire', period)
        marie = person.household('marie', period)
        nombre_enfants_a_charge = person.household('nombre_enfants_a_charge', period)
        reductions_pour_charge_de_famille = parameters(period).reductions_pour_charge_de_famille
        taux = (
            not_(marie) * (reductions_pour_charge_de_famille.taux_seul + reductions_pour_charge_de_famille.taux_enfant_a_charge * nombre_enfants_a_charge)
            + marie * (reductions_pour_charge_de_famille.taux_couple + reductions_pour_charge_de_famille.taux_enfant_a_charge * nombre_enfants_a_charge)
            )
        impots_directs = parameters(period).prelevements_obligatoires.impots_directs
        # Réduction de deux points (loi n°08-002, depuis 2008) : impôt = max(0, (1 - t) B(R) - p R).
        # Impôt positif : net = (1 + p) R - (1 - t) B(R), d'où R = inverse du barème aux taux
        # (1 - t) / (1 + p), appliqué à net / (1 + p). Impôt nul (taux réel < p) : R = net.
        points = impots_directs.reduction_points_employe if period.start.year >= 2008 else 0
        salaire_imposable = 0
        for taux_ in np.unique(taux):
            impot_traitement_salaire = impots_directs.impot_traitement_salaire.copy()
            impot_traitement_salaire.multiply_rates((1 - taux_) / (1 + points))
            candidat = impot_traitement_salaire.inverse().calc(salaire / (1 + points))
            if points:
                bareme = impots_directs.impot_traitement_salaire
                impot_nul = (1 - taux_) * bareme.calc(salaire) <= points * salaire
                candidat = np.where(impot_nul, salaire, candidat)
            salaire_imposable = salaire_imposable + (taux_ == taux) * candidat

        retraite = parameters(period).prelevements_obligatoires.prelevements_sociaux.retraite.salarie.copy()
        sante = parameters(period).prelevements_obligatoires.prelevements_sociaux.maladie.salarie
        prelevements_sociaux = retraite.copy()
        prelevements_sociaux.add_tax_scale(sante)

        salaire_brut = 12 * prelevements_sociaux.inverse().calc(salaire_imposable / 12)

        return salaire_brut
