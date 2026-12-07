import os
import pandas as pd


data_directory = os.path.dirname(os.path.abspath(__file__))


def generate_mali_fake_stata_data():
    assert os.path.exists(data_directory), "{} is not a valid path".format(data_directory)
    person = pd.DataFrame()
    person['revenu_net_imposable'] = [430000, 0]
    person['id'] = [0, 1]
    person['household_id'] = [0, 1]
    person['household_role'] = [0, 1]
    person['household_role_index'] = [0, 1]

    household = pd.DataFrame()
    household['household_id'] = [0, 1]

    person.to_stata(os.path.join(data_directory, 'person.dta'))
    household.to_stata(os.path.join(data_directory, 'household.dta'))


if __name__ == '__main__':
    generate_mali_fake_stata_data()
