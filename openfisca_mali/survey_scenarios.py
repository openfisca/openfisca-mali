import pandas as pd
from openfisca_core import periods
from openfisca_survey_manager.scenarios.reform_scenario import ReformScenario

from openfisca_mali import CountryTaxBenefitSystem as MaliTaxBenefitSystem


class MaliSurveyScenario(ReformScenario):
    def __init__(self, tax_benefit_system=None, baseline_tax_benefit_system=None, data=None, period=None, year=None):
        super(MaliSurveyScenario, self).__init__()
        if period is None:
            period = year
        assert period is not None
        self.period = period

        if tax_benefit_system is None:
            tax_benefit_system = MaliTaxBenefitSystem()
        if baseline_tax_benefit_system is not None:
            self.set_tax_benefit_systems(
                tax_benefit_systems={"reform": tax_benefit_system, "baseline": baseline_tax_benefit_system},
            )
        else:
            self.set_tax_benefit_systems(tax_benefit_systems={"baseline": tax_benefit_system})

        if data is None:
            return

        if "stata_file_by_entity" in data:
            input_data_frame_by_entity = {
                entity: pd.read_stata(file_path) for entity, file_path in data.pop("stata_file_by_entity").items()
            }
            data["input_data_frame_by_entity_by_period"] = {periods.period(period): input_data_frame_by_entity}

        dataframe_variables = set()
        for entity_dataframe in data["input_data_frame_by_entity_by_period"][periods.period(period)].values():
            dataframe_variables = dataframe_variables.union(set(entity_dataframe.columns))
        self.used_as_input_variables = list(set(tax_benefit_system.variables.keys()).intersection(dataframe_variables))
        self.init_from_data(data=data)
