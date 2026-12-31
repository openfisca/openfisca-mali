from openfisca_core.model_api import *
from openfisca_mali.entities import *


class salaire(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    label = "Salaires et traitements"


class pension_retraite(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    label = "Pension de retraite nette (entrée : enquête)"


class revenu_non_salarie(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    label = "Revenu non salarié net (entrée : enquête)"


class revenu_locatif(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    label = "Revenu locatif net (entrée : enquête)"


class autres_revenus_du_capital(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    label = "Autres revenus du capital nets (entrée : enquête)"


class salaire_brut(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    label = "Salaires et traitements brut tirés d'une activitée formelle"


class revenu_foncier_brut(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    label = "Revenu locatif (foncier) brut, assiette de l'IRF (entrée en calcul direct)"


class autres_revenus_du_capital_brut(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    label = "Revenus des capitaux bruts, assiette de l'IRVM (entrée en calcul direct)"


class conjoint_a_des_revenus(Variable):
    value_type = bool
    entity = Person
    definition_period = YEAR
