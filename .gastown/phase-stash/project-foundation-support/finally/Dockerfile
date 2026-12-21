# Stage 1: build the static frontend export.
FROM node:20-slim AS frontend-builder
WORKDIR /build/finally/frontend
COPY finally/frontend/ ./
RUN npm install --ignore-scripts && npm run build

# Stage 2: runtime (python:3.12-slim)
FROM python:3.12-slim
RUN pip install --no-cache-dir uv
WORKDIR /app/backend
COPY finally/backend/pyproject.toml finally/backend/uv.lock ./
COPY finally/backend/app ./app
RUN uv sync --no-dev
COPY --from=frontend-builder /build/finally/frontend/out /app/frontend/out
ENV PATH="/app/backend/.venv/bin:${PATH}"
EXPOSE 8010
ENTRYPOINT ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8010"]