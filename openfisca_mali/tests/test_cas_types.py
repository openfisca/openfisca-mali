"""Cas types canoniques (openfisca_mali.cas_types) : définitions, SMIG, valeurs de 2011."""

import pytest
from openfisca_core.simulation_builder import SimulationBuilder

from openfisca_mali import CountryTaxBenefitSystem
from openfisca_mali.cas_types import definitions, situation, smig_mensuel

ANNEE = 2011
SMIG = 28_460


@pytest.fixture(scope="module")
def tbs():
    return CountryTaxBenefitSystem(coicop=False)


def calculer(tbs, nom, annee=ANNEE, **modifications):
    simulation = SimulationBuilder().build_from_entities(tbs, situation(nom, annee, tbs, **modifications))
    return lambda variable: simulation.calculate(variable, str(annee))


def test_definitions():
    cas = definitions()
    assert list(cas)[0] == "celibataire_smig"
    assert all(c["libelle"] for c in cas.values())


@pytest.mark.parametrize(("annee", "attendu"), [(2011, SMIG), (2015, 35_000), (2016, 40_000), (2024, 40_000)])
def test_smig(tbs, annee, attendu):
    assert smig_mensuel(tbs, annee) == attendu


def test_champs_inconnus():
    with pytest.raises(ValueError, match="inconnus"):
        situation("celibataire_smig", ANNEE, None, cadre=True)
    with pytest.raises(ValueError, match="statut"):
        situation("celibataire_smig", ANNEE, None, statut="marie")


def test_celibataire_smig(tbs):
    calcul = calculer(tbs, "celibataire_smig")
    brut = 12 * SMIG
    assert calcul("salaire_brut")[0] == pytest.approx(brut)
    # INPS retraite 3,6 % et AMO 3,06 % (salarié)
    assert calcul("retraite_salarie")[0] == pytest.approx(0.036 * brut)
    assert calcul("sante_salarie")[0] == pytest.approx(0.0306 * brut)
    assert not calcul("marie")[0]
    assert calcul("reduction_charge_famille")[0] == 0


def test_couple_2_enfants(tbs):
    calcul = calculer(tbs, "couple_2_enfants")
    assert calcul("marie")[0]
    assert calcul("nombre_enfants_a_charge")[0] == 2
    # à la main : brut 36 × 28 460 = 1 024 560 ; imposable = brut − retraite 3,6 % (36 884) − AMO 3,06 %
    # (31 352) = 956 324 ; barème de 1999 : 5 % × 425 000 + 13 % × 356 324 = 67 572 ; réduction pour
    # charge de famille 10 % + 2 × 2,5 % = 15 % (10 136), conjoint sans revenu : pas de répartition
    # → impôt liquidé 57 436 ; réduction de deux points (loi n°08-002) : 2 % × 956 324 = 19 126
    assert calcul("impot_liquide")[0] == pytest.approx(57_436, abs=1)
    assert calcul("impot_revenu")[0] == pytest.approx(57_436 - 19_126, abs=1)


def test_amendement_repartition(tbs):
    calcul = calculer(tbs, "couple_2_enfants", salaires_smig=[3, 1])
    assert calcul("salaire_brut")[1] == pytest.approx(12 * SMIG)
    # conjoint salarié : chaque conjoint ne garde que la moitié de sa réduction
    assert calcul("reduction_charge_famille")[0] == pytest.approx(0.5 * 0.15 * 67_572, abs=1)


def test_retraite(tbs):
    calcul = calculer(tbs, "retraite")
    assert calcul("pension_retraite_brut")[0] == pytest.approx(2 * 12 * SMIG)
    assert calcul("salaire_brut")[0] == 0
    assert calcul("impot_revenu")[0] == 0
