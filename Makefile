.PHONY: setup generate seed dev backend frontend test smoke

setup:
	python -m venv .venv
	.venv/bin/pip install -r backend/requirements.txt
	cd frontend && npm install

smoke:
	.venv/bin/python scripts/smoke_test.py

generate:
	.venv/bin/python scripts/generate_data.py

seed:
	.venv/bin/python scripts/seed_memory.py

backend:
	.venv/bin/uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000

frontend:
	cd frontend && npm run dev

test:
	.venv/bin/pytest backend/tests -v
