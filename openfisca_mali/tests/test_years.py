"""Every variable with a formula computes for every survey or typical-case year, in every mode.

Template from the socle (public-policy-guides/core, docs/conventions/tests-modeles.md, Q62 a of
26/12/2026), after openfisca-senegal 0.29.17. Depends on openfisca-core only.

Why: a parameter that dies out (null value from a date on) breaks every formula that is not split
by regime; a single typical-case year never sees it.
"""

import pytest
from openfisca_core.simulation_builder import SimulationBuilder

from openfisca_mali import CountryTaxBenefitSystem

# 1. Survey years (MICS-ELIM 2009-2010, EMOP 2011, EHCVM 2018 and 2021) and typical-case years of
#    the guide (2016-2026, SMIG of 2016), plus 2007/2008 around the two-point employee reduction
#    (law 08-002).
YEARS = ["2007", "2008", "2009", "2011", "2015", "2016", "2018", "2021", "2024", "2026"]

# 2. Variables whose input comes from another package, absent from the model alone.
OUTSIDE_MODEL = {
    # Reads `tva` (and `droits_douane` by product), supplied by openfisca-ceq-afrique-ouest from the
    # consumption survey; not defined by the model alone.
    "impots_indirects",
}

# 3. Modes of the system: inversion net -> gross (default) and direct computation.
MODES = {"inversion": {"inversion": True}, "direct": {"inversion": False}}

# 4. Incomes of the reference person, by mode (net when inverting, gross otherwise).
INCOMES = {
    "inversion": {"salaire": 2e6},
    "direct": {"salaire_brut": 2.5e6},
}

# Household cases that change the tax schedule (family-charge reductions): single, couple,
# couple with two children.
HOUSEHOLD_CASES = {"single": 0, "couple": 1, "couple_two_children": 3}


def _situation(mode: str, year: str, extra_members: int) -> dict:
    """Reference person plus a spouse (``b``) and children (``c1``, ``c2``) as the case requires."""
    persons = {"a": {name: {year: value} for name, value in INCOMES[mode].items()}}
    household = {"personne_de_reference": ["a"]}
    if extra_members >= 1:
        persons["b"] = {}
        household["conjoint"] = ["b"]
    children = [f"c{i}" for i in range(1, extra_members)]
    for child in children:
        persons[child] = {"date_naissance": {"ETERNITY": "2010-01-01"}}
    if children:
        household["enfants"] = children
    return {"persons": persons, "households": {"h": household}}


@pytest.mark.parametrize("case", sorted(HOUSEHOLD_CASES))
@pytest.mark.parametrize("year", YEARS)
@pytest.mark.parametrize("mode", sorted(MODES))
def test_every_formula_computes(mode, year, case):
    tbs = CountryTaxBenefitSystem(**MODES[mode])
    simulation = SimulationBuilder().build_from_entities(tbs, _situation(mode, year, HOUSEHOLD_CASES[case]))
    errors = {}
    for name, variable in sorted(tbs.variables.items()):
        if not variable.formulas or name in OUTSIDE_MODEL:
            continue
        period = year if variable.definition_period in ("year", "eternity") else f"{year}-01"
        try:
            simulation.calculate(name, period)
        except Exception as error:  # noqa: BLE001 - every failure is reported, none stops the scan
            errors[name] = f"{type(error).__name__}: {error}"[:200]
    assert not errors, errors
