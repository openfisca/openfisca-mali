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
        impot_synthetique = household.members('impot_synthetique', period)
        return household('impot_revenu', period) + household.sum(impot_synthetique)


class impot_revenu(Variable):
    value_type = float
    entity = Household
    definition_period = YEAR
    label = "Impôt sur le revenu payé par le ménage (ITS, IRF, IRVM)"

    def formula(household, period):
        impot_traitement_salaire = household.members('impot_traitement_salaire', period)
        impot_revenus_fonciers = household.members('impot_revenus_fonciers', period)
        impot_revenus_valeurs_mobilieres = household.members('impot_revenus_valeurs_mobilieres', period)
        return (
            household.sum(impot_traitement_salaire)
            + household.sum(impot_revenus_fonciers)
            + household.sum(impot_revenus_valeurs_mobilieres)
            )


class immeuble_loue_en_banco(Variable):
    value_type = bool
    default_value = False
    entity = Person
    definition_period = YEAR
    label = "Les immeubles donnés en location sont en banco (taux réduit de l'IRF ; sinon en dur ou semi-dur ; entrée)"


def taux_impot_revenus_fonciers(person, period, parameters):
    """Taux de l'IRF selon le matériau de l'immeuble loué (CGI de 1999, art. 102 ; CGI consolidé, art. 22)."""
    irf = parameters(period).prelevements_obligatoires.impots_directs.impot_revenus_fonciers
    return where(person('immeuble_loue_en_banco', period), irf.banco, irf.dur)


class impot_revenus_fonciers(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    label = "Impôt sur les revenus fonciers (IRF ; CGI de 1999, art. 80 à 102 ; CGI consolidé, art. 14 à 22)"
    reference = "https://sgg-mali.ml/JO/1999/mali-jo-1999-10.pdf"

    def formula_1998_01_01(person, period, parameters):
        # Taux proportionnel sur le revenu brut foncier, sans abattement (immeubles hors bilan d'une société).
        return taux_impot_revenus_fonciers(person, period, parameters) * person('revenu_foncier_brut', period)


class CategorieRevenusCapitaux(Enum):
    __order__ = "dividendes obligations_societes depots lots autres"
    dividendes = "Dividendes régulièrement mis en distribution"
    obligations_societes = "Produits des obligations négociables émises par des sociétés"
    depots = "Intérêts des dépôts à vue ou à échéance fixe et des comptes courants"
    lots = "Lots payés aux créanciers et porteurs d'obligations"
    autres = "Autres revenus de valeurs mobilières (taux de droit commun)"


class categorie_revenus_capitaux(Variable):
    value_type = Enum
    possible_values = CategorieRevenusCapitaux
    # Dividendes par défaut : décision Q432 b (31/12/2026), l'EHCVM ne distingue pas les titres.
    default_value = CategorieRevenusCapitaux.dividendes
    entity = Person
    definition_period = YEAR
    label = "Catégorie des revenus de valeurs mobilières, pour le taux de l'IRVM (défaut : dividendes, Q432 b ; entrée)"


def taux_impot_revenus_valeurs_mobilieres(person, period, parameters):
    """Taux de l'IRVM selon la catégorie de revenu (CGI de 1999, art. 124 et 125 ; CGI consolidé, art. 42)."""
    irvm = parameters(period).prelevements_obligatoires.impots_directs.impot_revenus_valeurs_mobilieres
    # Indexation vectorielle : les clés du paramètre sont les noms de l'énumération.
    return irvm[person('categorie_revenus_capitaux', period)]


class impot_revenus_valeurs_mobilieres(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    label = "Impôt sur les revenus de valeurs mobilières (IRVM ; CGI de 1999, art. 124 et 125 ; CGI consolidé, art. 42)"
    reference = "https://sgg-mali.ml/JO/1999/mali-jo-1999-10.pdf"

    def formula_1999_01_01(person, period, parameters):
        taux = taux_impot_revenus_valeurs_mobilieres(person, period, parameters)
        return taux * person('autres_revenus_du_capital_brut', period)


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


class ActiviteImpotSynthetique(Enum):
    __order__ = "commercant artisan"
    commercant = "Commerçant en gros, demi-gros ou détail, ou revendeur"
    artisan = "Artisan (tarif selon le nombre d'ouvriers)"


class activite_impot_synthetique(Variable):
    value_type = Enum
    possible_values = ActiviteImpotSynthetique
    default_value = ActiviteImpotSynthetique.commercant
    entity = Person
    definition_period = YEAR
    label = "Activité de l'exploitant individuel pour le tarif de l'impôt synthétique (entrée)"


class chiffre_affaires_annuel_ht(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    label = "Chiffre d'affaires annuel hors taxes de l'exploitant individuel (assiette de l'impôt synthétique ; entrée)"


class nombre_ouvriers(Variable):
    value_type = int
    entity = Person
    definition_period = YEAR
    label = "Nombre d'ouvriers de l'artisan (tarif de l'impôt synthétique de 2008 à 2014 ; entrée)"


class premiere_annee_activite(Variable):
    value_type = bool
    entity = Person
    definition_period = YEAR
    label = "Première année civile d'activité de l'exploitant (exonération de l'impôt synthétique depuis 2014 ; entrée)"


def _eligible_impot_synthetique(person, period, parameters):
    # Régime réservé aux exploitants individuels dont le chiffre d'affaires ne dépasse pas le plafond ;
    # au-delà : bénéfice réel (impôt synthétique nul) ; première année d'activité exonérée depuis 2014.
    p = parameters(period).prelevements_obligatoires.impots_directs
    ca = person('chiffre_affaires_annuel_ht', period)
    eligible = (ca > 0) * (ca <= p.impot_synthetique_plafond_ca)
    exoneree = person('premiere_annee_activite', period) * p.impot_synthetique_exoneration_premiere_annee
    return eligible * not_(exoneree)



class impot_synthetique(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    label = "Impôt synthétique de l'exploitant individuel (CGI art. 70 à 74 depuis 2006 ; art. 173 à 185 en 1999)"
    reference = "https://sgg-mali.ml/JO/1999/mali-jo-1999-10.pdf"

    def formula_1999_01_01(person, period, parameters):
        """Forfait libératoire par activité et tranche (loi n°99-011 ; lois n°08-009 et n°10-014)."""
        p = parameters(period).prelevements_obligatoires.impots_directs
        ca = person('chiffre_affaires_annuel_ht', period)
        artisan = person('activite_impot_synthetique', period) == ActiviteImpotSynthetique.artisan
        commerce = p.impot_synthetique_commercants.calc(ca)
        # Sous le bas de la grille des commerçants : tarif des revendeurs.
        commerce = where(commerce > 0, commerce, p.impot_synthetique_revendeurs.calc(ca))
        forfait = where(artisan, p.impot_synthetique_artisans.calc(person('nombre_ouvriers', period)), commerce)
        return _eligible_impot_synthetique(person, period, parameters) * forfait

    def formula_2015_01_01(person, period, parameters):
        """Taux de 3 % du chiffre d'affaires annuel hors taxes (CGI consolidé, art. 74)."""
        p = parameters(period).prelevements_obligatoires.impots_directs
        ca = person('chiffre_affaires_annuel_ht', period)
        return _eligible_impot_synthetique(person, period, parameters) * p.impot_synthetique_taux * ca
