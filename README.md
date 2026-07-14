# NewsAlpha

NewsAlpha is a conservative news-and-market-confirmation paper-trading assistant
for Indian equities. Text alone cannot create an actionable signal: event impact
must agree with VWAP direction, VWAP slope, same-time volume, sector-relative
performance, market-adjusted return, spread, volatility, and freshness gates.

The complete default path is deterministic and synthetic. It verifies software
behavior; it is not evidence of investment performance.

## Local setup

Python 3.11 or newer is required.

```bash
cd /path/to/newsalpha
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

Run the one-shot demo:

```bash
python scripts/run_demo.py
```

Start the API first:

```bash
uvicorn app.api.main:app --reload --host 127.0.0.1 --port 8000
```

Then start the dashboard in another terminal. The dashboard reads the API; it
does not create a second private pipeline.

```bash
streamlit run dashboard/streamlit_app.py
```

Open `http://127.0.0.1:8000/docs` and `http://127.0.0.1:8501`.

Environment settings are read from process environment variables. The Python
application does not auto-load a local `.env` file. Docker Compose explicitly
loads `.env.example`.

## Docker

The default Compose profile starts only the API and dashboard:

```bash
docker compose up --build
```

PostgreSQL is optional until a PostgreSQL repository is explicitly injected into
a non-demo pipeline:

```bash
docker compose --profile persistence up -d postgres
make migrate
```

Migrations are configured by `alembic.ini` and currently persist articles,
events, complete event payloads, and recommendations. The demo API intentionally
uses the thread-safe in-memory repository.

## Optional FinBERT dependency

The deterministic lexicon analyzer is installed by default. To construct the
optional `FinBertAnalyzer`, install:

```bash
python -m pip install -e ".[nlp]"
```

No model is downloaded or selected automatically.

## Quality gates

```bash
ruff check .
ruff format --check .
mypy app
pytest
```

## Implemented safeguards

- strict Pydantic schemas, timestamp ordering, timezone, OHLC, and order checks
- bounded indexed near-duplicate detection
- deterministic ticker-local synthetic market generation
- idempotent ingestion with stable signal IDs
- explicit demo/non-demo dependency boundaries
- application-scoped, thread-safe pipeline and paper-broker state
- atomic risk validation and paper fill, including portfolio and sector caps
- realized/unrealized paper P&L and fail-safe kill switch
- leakage-order and overlapping-trade rejection in the simplified backtester
- JSON logging with recursive secret redaction and correlation IDs
- additive Alembic migrations and PostgreSQL repository implementation

## Honest production boundary

Production news, exchange filing, security-master, and market-data adapters are
not included. Non-demo mode fails fast unless those adapters and a repository are
explicitly supplied. There is no live broker, live-order endpoint, Redis/Celery
worker, LLM extractor, expectation-data source, or deployed trade-quality model.
The included model-training endpoint uses synthetic labels and does not deploy
its fitted estimator.

See `docs/architecture.md` and `DISCLAIMER.md` before extending the project.
