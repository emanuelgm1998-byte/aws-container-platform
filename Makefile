PYTHON ?= python3
.PHONY: verify validate package
verify:
	$(PYTHON) -m unittest discover -s tests
validate:
	$(PYTHON) -m container_platform validate --full
package:
	$(PYTHON) -m container_platform package
