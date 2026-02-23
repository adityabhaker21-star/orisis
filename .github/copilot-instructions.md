# Tactical Intelligence Dashboard API - AI Coding Guide

## Architecture Overview

This is a FastAPI-based real-time intelligence system that analyzes live environmental telemetry (temperature, humidity, wind) to generate tactical sports recommendations. The system uses a **hybrid ML + LLM architecture**:

```
TelemetryInput → ML Risk Prediction → LLM Tactical Insights → DashboardResponse
```

### Core Workflow

1. **API Endpoint** ([app/api/endpoints/dashboard.py](app/api/endpoints/dashboard.py)): Single `POST /api/v1/intelligence` orchestrates the entire pipeline
2. **ML Service** ([app/services/ml_service.py](app/services/ml_service.py)): scikit-learn model predicts risk scores (0-1) and efficiency projections from telemetry
3. **LLM Service** ([app/services/llm_service.py](app/services/llm_service.py)): OpenAI/Claude generates human-readable tactical adjustments, hydration, substitution, and fatigue recommendations
4. **Database** ([app/db/models.py](app/db/models.py)): Persists `TelemetryRecord` with environmental data and metadata

## Critical Data Flow

- **Input** ([app/schemas/intelligence.py](app/schemas/intelligence.py#L3-L7)): `TelemetryInput` with venue_id, temperature_c, humidity_percent, wind_speed_mph, optional wbgt_index
- **Intermediate** ([app/schemas/intelligence.py](app/schemas/intelligence.py#L9-L13)): `MLRiskOutput` (risk_score, risk_status, efficiency_decay_projection)
- **Output** ([app/schemas/intelligence.py](app/schemas/intelligence.py#L19-L24)): `DashboardResponse` combining telemetry_echo, ml_analysis, and llm_insights

**Key constraint**: ML inference is synchronous (CPU-bound), LLM calls are async (I/O-bound). Both must complete before returning response.

## Environment & Configuration

Configuration ([app/core/config.py](app/core/config.py)) uses Pydantic BaseSettings:
- `OPENAI_API_KEY`: Currently mocked ("sk-mock-key-for-local-dev"), needs real key in production
- PostgreSQL URI auto-constructed from POSTGRES_* env vars
- `.env` file support via `env_file = ".env"`

**Startup** ([app/main.py](app/main.py)): ML model loaded in FastAPI lifespan context manager. Update the commented-out `ml_service.load_model("models/tactical_risk_v1.pkl")` path when using real models.

## Development Patterns

### Service Instantiation
- `ml_service` is singleton in [app/services/ml_service.py](app/services/ml_service.py): single global instance loaded at startup
- `LLMIntelligenceService.generate_insights()` is static method; no state management needed

### Database Access
- Use `get_db()` dependency ([app/api/dependencies.py](app/api/dependencies.py)) to inject SQLAlchemy session into endpoints
- Sessions auto-close via try/finally; do not manually manage

### Request Validation
- All input validated by Pydantic schemas automatically
- Field constraints: humidity_percent (0-100), risk_score (0.0-1.0), venue_id (required string)
- Missing fields return 422; validation exceptions should not be caught

## Common Tasks

**Adding a new telemetry field**: 
1. Add column to [TelemetryRecord](app/db/models.py)
2. Add field to `TelemetryInput` schema ([app/schemas/intelligence.py](app/schemas/intelligence.py))
3. Update ML preprocessing in [ml_service.predict_risk()](app/services/ml_service.py#L23-L27)
4. Update LLM prompt in [llm_service.generate_insights()](app/services/llm_service.py#L18-L27)

**Modifying ML inference**:
- Replace mock calculation (line ~39 in ml_service.py) with actual `self.model.predict_proba(features)[0][1]`
- Risk status thresholds hardcoded in [ml_service.py](app/services/ml_service.py); adjust ">0.75" / ">0.45" as needed

**Updating LLM prompts**: 
- System prompt and user prompt templates in [llm_service.generate_insights()](app/services/llm_service.py#L10-L27)
- Ensure JSON schema matches `LLMTacticalInsight` fields

## Key Technologies

- **Framework**: FastAPI 0.104.1, Uvicorn 0.24
- **Validation**: Pydantic 2.5.2, pydantic-settings
- **Database**: SQLAlchemy 2.0.23, PostgreSQL (psycopg2-binary)
- **ML**: scikit-learn 1.3.2, joblib 1.3.2
- **LLM**: openai 1.3.7 (async client recommended for v1.0+)
- **Containerization**: Docker (Python 3.11-slim, exposes port 8000)

## Deployment

Run locally:
```bash
uvicorn app.main:app --reload --port 8000
```

Docker:
```bash
docker build -t tactical-intel .
docker run -p 8000:8000 --env OPENAI_API_KEY=sk-... tactical-intel
```

Startup loads ML model in lifespan; ensure `models/tactical_risk_v1.pkl` exists or update [app/main.py](app/main.py) lifespan.

## Common Gotchas

1. **LLM client outdated**: `openai.api_key = ...` pattern (line 5 in llm_service.py) uses synchronous client. For async, use `AsyncOpenAI` and `acreate()` (currently commented).
2. **Model not loaded**: If `ml_service.model` is None, `predict_risk()` raises ValueError. Always check ML model path at startup.
3. **Database connections**: PostgreSQL must be running. Default localhost:5432 with user "postgres", password "password". Override via `.env`.
4. **Risk calculation mock**: Current formula `min(1.0, (temp * humidity) / 3000.0)` is placeholder—replace with actual model once available.
