from numpy import clip


from openfisca_core.model_api import *
from openfisca_mali.entities import *


class nombre_enfants_a_charge(Variable):
    value_type = int
    entity = Household
    definition_period = YEAR
    label = "Nombre d'enfants à charge de la personne de référence et de son/sa conjointe dans le ménage"

    def formula(household, period, parameters):
        nombre_enfants_a_charge = household.nb_persons(Household.ENFANT)
        limite_nombre_enfants = parameters(period).reductions_pour_charge_de_famille.limite_nombre_enfants
        return min_(limite_nombre_enfants, nombre_enfants_a_charge)


class impot_brut(Variable):
    value_type = float
    entity = Person
    label = u"Impôt brut"
    definition_period = YEAR

    def formula(person, period, parameters):
        revenu_net_imposable = person('revenu_net_imposable', period)
        bareme = parameters(period).prelevements_obligatoires.impots_directs.impot_traitement_salaire
        impot_brut = bareme.calc(revenu_net_imposable)
        return impot_brut


class impots_directs(Variable):
    value_type = float
    entity = Household
    definition_period = YEAR
    label = "Impôts directs payés par le ménage"

    def formula(household, period):
        impot_traitement_salaire = household.members('impot_traitement_salaire', period)
        return household.sum(impot_traitement_salaire)


class impot_revenu(Variable):
    value_type = float
    entity = Household
    definition_period = YEAR
    label = "Impôt sur le revenu payé par le ménage"

    def formula(household, period):
        impot_traitement_salaire = household.members('impot_traitement_salaire', period)
        return household.sum(impot_traitement_salaire)


class impot_traitement_salaire(Variable):
    value_type = float
    entity = Person
    label = u"Impôt pour les traitements et les salaires"
    definition_period = YEAR

    def formula(person, period):
        return person('impot_liquide', period) - person('reduction_points_employe', period)


class impot_liquide(Variable):
    value_type = float
    entity = Person
    label = "Impôt liquidé (barème, après réduction pour charge de famille ; CGI art. 9 à 12)"
    definition_period = YEAR

    def formula(person, period):
        return person('impot_brut', period) - person('reduction_charge_famille', period)


class reduction_points_employe(Variable):
    value_type = float
    entity = Person
    label = "Réduction de deux points au profit de l'employé (CGI art. 12 A et 12 B, depuis 2008)"
    definition_period = YEAR

    def formula_2008_01_01(person, period, parameters):
        # Taux réel (impôt liquidé / revenu imposable) amputé de deux points, appliqué au revenu :
        # impôt liquidé − 2 % du revenu. Le texte ne règle pas le taux réel inférieur à deux
        # points : l'impôt est borné à zéro (la réduction ne dépasse pas l'impôt liquidé).
        impot_liquide = person('impot_liquide', period)
        revenu_net_imposable = person('revenu_net_imposable', period)
        points = parameters(period).prelevements_obligatoires.impots_directs.reduction_points_employe
        return min_(impot_liquide, max_(points * revenu_net_imposable, 0))


class reduction_charge_famille(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    label = "Réduction pour charge de famille"

    def formula(person, period, parameters):
        impot_brut = person('impot_brut', period)
        marie = person.household('marie', period)
        conjoint_a_des_revenus = person('conjoint_a_des_revenus', period)
        nombre_enfants_a_charge = person.household('nombre_enfants_a_charge', period)
        reductions_pour_charge_de_famille = parameters(period).reductions_pour_charge_de_famille

        taux = (
            not_(marie) * (reductions_pour_charge_de_famille.taux_seul + reductions_pour_charge_de_famille.taux_enfant_a_charge * nombre_enfants_a_charge)
            + marie * (reductions_pour_charge_de_famille.taux_couple + reductions_pour_charge_de_famille.taux_enfant_a_charge * nombre_enfants_a_charge)
            )
        reduction_sans_repartition = clip(impot_brut * taux, a_min = 0, a_max = impot_brut)
        repartition_parents = reductions_pour_charge_de_famille.repartition_parents
        eligible_repartition = marie * conjoint_a_des_revenus
        reduction_avec_repartition = reduction_sans_repartition * eligible_repartition * repartition_parents

        reduction_charge_famille = reduction_sans_repartition - reduction_avec_repartition
        return reduction_charge_famille


class revenu_net_imposable(Variable):
    value_type = float
    entity = Person
    label = u"Revenu net imposable"
    definition_period = YEAR

    def formula(person, period):
        salaire = person('salaire_imposable', period)
        revenu_net_imposable = salaire
        return revenu_net_imposable


class salaire_net_a_payer(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    label = "Salaire net à payer"

    def formula(person, period, parameters):
        return (
            person('salaire_imposable', period)
            - person('impot_traitement_salaire', period)
            )
