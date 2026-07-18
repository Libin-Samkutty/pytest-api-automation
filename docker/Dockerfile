# Build context is the repo root (see docker-compose.yml: `context: ..`).
FROM python:3.12-slim AS base
WORKDIR /app
RUN apt-get update \
    && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# --- app: just enough to run the HealthSaaS FastAPI service ---
FROM base AS app
COPY src/ ./src/
EXPOSE 8000
CMD ["uvicorn", "myapp.main:app", "--host", "0.0.0.0", "--port", "8000", "--app-dir", "src"]

# --- test: full repo + dev deps, runs the pytest suite ---
FROM base AS test
COPY requirements-dev.txt ./
RUN pip install --no-cache-dir -r requirements-dev.txt
COPY . .
CMD ["pytest", "tests/", "--alluredir=reports/allure-results", "-v", "--tb=short"]
