FROM python:3.11-slim

# Install Poetry
RUN pip install poetry

# Configure Poetry: no interaction, no venv (run in system Python), cache in /tmp
ENV POETRY_NO_INTERACTION=1 \
    POETRY_VIRTUALENVS_CREATE=false \
    POETRY_CACHE_DIR=/tmp/poetry_cache

WORKDIR /app

# Install dependencies first (layer cache)
COPY pyproject.toml poetry.lock* ./
RUN poetry install --without dev --no-root && rm -rf /tmp/poetry_cache

# Copy source
COPY src/ ./src/

# Default port — Railway overrides $PORT at runtime
ENV PORT=8000
EXPOSE 8000

CMD ["sh", "-c", "uvicorn src.api:app --host 0.0.0.0 --port $PORT"]
