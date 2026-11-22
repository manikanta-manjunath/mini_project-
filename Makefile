.PHONY: verify test report

PYTHON ?= $(if $(wildcard .venv/bin/python),.venv/bin/python,python3)

verify:
	$(PYTHON) -m src.verify_data --out outputs/verification

test:
	$(PYTHON) -m pytest -q

report:
	$(PYTHON) -m src.verify_data --fast --out outputs/verification
