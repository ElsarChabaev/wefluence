.PHONY: install test lint demo api docker

install:
	pip install -e "packages/engine[dev]" -e "services/api[dev]"

test:
	cd packages/engine && python -m pytest -q
	cd services/api && python -m pytest -q

lint:
	ruff check packages services examples
	ruff format --check packages services examples

demo:
	PYTHONPATH=packages/engine/src python examples/match_demo.py

api:
	PYTHONPATH=packages/engine/src:services/api/src uvicorn wefluence_api.main:app --reload

docker:
	docker compose up --build
