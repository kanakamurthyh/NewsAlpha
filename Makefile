.PHONY: install api dashboard demo test lint format typecheck migrate

install:
	python3 -m pip install -e ".[dev]"

api:
	uvicorn app.api.main:app --reload --host 127.0.0.1 --port 8000

dashboard:
	streamlit run dashboard/streamlit_app.py

demo:
	python3 scripts/run_demo.py

test:
	ruff check .
	ruff format --check .
	mypy app
	pytest

lint:
	ruff check .

format:
	ruff format .

typecheck:
	mypy app

migrate:
	alembic upgrade head
