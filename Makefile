all: test

uninstall:
		pip freeze | grep -v "^-e" | xargs pip uninstall -y

clean:
		rm -rf build dist
		find . -name '*.pyc' -exec rm \{\} \;

deps:
		pip install --upgrade pip build twine

install: deps
		@# Install OpenFisca-Mali for development.
		@# `make install` installs the editable version of OpenFisca-Mali.
		@# This allows contributors to test as they code.
		pip install --editable .[dev,survey] --upgrade

build: clean deps
		@# Install OpenFisca-Mali for deployment and publishing.
		@# `make build` allows us to be be sure tests are run against the packaged version
		@# of OpenFisca-Mali, the same we put in the hands of users and reusers.
		python -m build --wheel
		find dist -name "*.whl" -exec pip install --upgrade {}[dev,survey] \;

check-syntax-errors:
		python -m compileall -q .

check-style:
		ruff check .

test: clean check-syntax-errors check-style
		@# Launch tests from openfisca_mali/tests directory (and not .) because TaxBenefitSystem must be initialized
		@# before parsing source files containing formulas.
		pytest
		openfisca test --country-package openfisca_mali openfisca_mali/tests/formulas
