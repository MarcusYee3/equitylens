# EquityLens

A full-stack financial engine that scores real-time news sentiment with a
FinBERT (HuggingFace) pipeline, benchmarks it against a second scoring layer
built on Cohere's Embed + Classify endpoints, and visualizes both against
realized stock volatility — cached in PostgreSQL for the S&P 500 (500+
equities) and served through a Django REST Framework API to a React frontend.

## Stack

- **Frontend**: React (Vite) + Recharts
- **Backend**: Django REST Framework
- **Database**: PostgreSQL
- **Sentiment**: `ProsusAI/finbert` via HuggingFace `transformers`, benchmarked against Cohere `embed` + `classify`
- **Prices/volatility**: `yfinance` (30-day rolling realized volatility, annualized)
- **Orchestration**: Docker Compose (`db`, `backend`, `worker`, `frontend`)

## Quickstart

```bash
cp .env.example .env
docker compose up --build
```

- Frontend: http://localhost:5173
- API: http://localhost:8000/api/equities/

On first boot the `backend` container migrates the database and loads the
bundled S&P 500 ticker list (`data/sp500.csv`, 503 tickers). The `worker`
container then runs one full pipeline pass immediately (prices → volatility →
news → FinBERT sentiment), so the dashboard populates within a few minutes
even with **no API keys configured** — it falls back to a bundled mock news
dataset (`data/mock_news.json`, curated headlines across ~60 well-known
tickers) and yfinance requires no key at all.

## Optional API keys (`.env`)

| Key | Effect when unset |
|---|---|
| `FINNHUB_API_KEY` | Falls back to the bundled mock news dataset (`news/sources/mock.py`) |
| `COHERE_API_KEY` | The Cohere scoring layer and benchmark page are disabled with a clear in-app message; FinBERT scoring and everything else still works |

Get a free Finnhub key at https://finnhub.io/ and a free Cohere trial key at
https://dashboard.cohere.com/api-keys — drop either into `.env` and restart
`worker`/`backend` to enable the corresponding feature.

## How the resume bullet maps to code

- **Sentiment analysis on real-time news via BERT**: `backend/sentiment/scorers/finbert.py` (module-level `pipeline("text-classification", model="ProsusAI/finbert")`), fed by `backend/news/sources/` (Finnhub live / mock fallback).
- **Visualizing against stock volatility with Recharts**: `frontend/src/pages/EquityDetailPage.jsx` + `frontend/src/components/TimeSeriesPanel.jsx`, backed by `backend/equities/management/commands/compute_volatility.py`.
- **RESTful API with PostgreSQL caching 500+ equities**: `backend/equitylens/urls.py`, `backend/equities/models.py` (`EquitySentimentSummary` / `VolatilityScore` are the cached rollups the API reads — no per-request recomputation), `data/sp500.csv` (503 tickers).
- **Containerized with Docker**: `docker-compose.yml`, `backend/Dockerfile`, `frontend/Dockerfile`.
- **Cohere Embed + Classify scoring layer, benchmarked against BERT**: `backend/sentiment/scorers/cohere_scorer.py` (calls both `co.embed()` and `co.classify()`), `backend/sentiment/management/commands/run_benchmark.py` (agreement rate, latency, and accuracy against a held-out labeled eval set — `data/sentiment_eval_set.json`), surfaced at `frontend/src/pages/BenchmarkPage.jsx`.

## Running things manually

```bash
# one-off pipeline pass instead of the worker's infinite loop
docker compose run --rm worker python manage.py run_pipeline_loop --once

# score a specific subset
docker compose run --rm worker python manage.py fetch_prices --tickers AAPL MSFT
docker compose run --rm worker python manage.py compute_volatility --tickers AAPL MSFT
docker compose run --rm worker python manage.py fetch_news --tickers AAPL MSFT
docker compose run --rm worker python manage.py run_sentiment_scoring --model finbert
docker compose run --rm worker python manage.py run_benchmark --sample-size 20
```

## Tests

```bash
docker compose run --rm backend python manage.py test --exclude-tag=slow
```

The `slow` tag covers the one test that actually runs FinBERT inference
end-to-end (real model download + forward pass); run it explicitly with
`python manage.py test --tag=slow` when you want the full check.

## Architecture notes

- **No separate model-serving container.** FinBERT runs in-process inside the
  same image as `backend`/`worker` (they're the same Dockerfile, different
  `command:`), loaded once as a module-level singleton. The downloaded model
  weights are cached in the `hf_model_cache` named volume so they survive
  restarts.
- **No Celery/Redis.** The `worker` container is a plain sleep loop
  (`run_pipeline_loop`) — 500 tickers finish a pass in a few minutes at this
  scale, so a task queue would be pure overhead.
- **No auth.** This is a public read-only dashboard; the two write endpoints
  (`POST /api/scoring-jobs/`, `POST /api/benchmark-runs/`) are rate-throttled
  instead.
