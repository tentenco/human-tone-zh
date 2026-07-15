.PHONY: validate package clean

PYTHON ?= python3

validate:
	$(PYTHON) -m py_compile scripts/*.py
	$(PYTHON) -m json.tool evals/evals.json >/dev/null
	$(PYTHON) -m json.tool evals/confirmation.json >/dev/null
	$(PYTHON) -m json.tool evals/publishing-holdout.json >/dev/null
	$(PYTHON) -m json.tool evals/voice-stress-holdout.json >/dev/null
	$(PYTHON) -m json.tool evals/v8-confirmation.json >/dev/null
	$(PYTHON) -m json.tool evals/v9-holdout.json >/dev/null
	$(PYTHON) -m json.tool evals/threshold-holdout.json >/dev/null
	$(PYTHON) -m json.tool evals/final-confirmation.json >/dev/null
	$(PYTHON) -m json.tool evals/author-voice-holdout.json >/dev/null
	$(PYTHON) -m json.tool evals/overediting-stress-holdout.json >/dev/null
	$(PYTHON) -m json.tool evals/subtractive-layout-holdout.json >/dev/null
	$(PYTHON) -m json.tool evals/v15-final-holdout.json >/dev/null
	$(PYTHON) -m json.tool evals/schemas/rewrite-output.schema.json >/dev/null
	$(PYTHON) -m json.tool evals/schemas/judge-output.schema.json >/dev/null
	$(PYTHON) -m json.tool evals/schemas/legacy-judge.schema.json >/dev/null
	$(PYTHON) -m json.tool evals/schemas/batch-judge-output.schema.json >/dev/null
	$(PYTHON) scripts/package_skill.py --check

package: validate
	$(PYTHON) scripts/package_skill.py --output dist

clean:
	rm -rf dist __pycache__ scripts/__pycache__
