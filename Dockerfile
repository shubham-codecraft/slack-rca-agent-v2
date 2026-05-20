FROM python:3.11-slim

# Install system deps
RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    grep \
    findutils \
  && rm -rf /var/lib/apt/lists/*

# Install Poetry
RUN pip install poetry==1.8.2

WORKDIR /app

# Copy dependency files
COPY pyproject.toml poetry.lock* ./

# Install deps (no dev, no venv inside container)
RUN poetry config virtualenvs.create false \
  && poetry install --only main --no-interaction --no-ansi

# Copy application code
COPY src/ ./src/

# Clone repository at build time
ARG GITHUB_REPO
ARG GIT_CLONE_TOKEN
ARG BACKEND_BRANCH
RUN if [ -n "$GITHUB_REPO" ]; then \
      mkdir -p /app/repo && \
      if [ -n "$GIT_CLONE_TOKEN" ]; then \
        REPO_URL=$(echo $GITHUB_REPO | sed "s|https://github.com/|https://${GIT_CLONE_TOKEN}@github.com/|"); \
      else \
        REPO_URL=$GITHUB_REPO; \
      fi && \
      if [ -n "$BACKEND_BRANCH" ]; then \
        git clone --depth 1 -b $BACKEND_BRANCH $REPO_URL /app/repo || \
        git clone --depth 1 $REPO_URL /app/repo; \
      else \
        git clone --depth 1 $REPO_URL /app/repo; \
      fi && \
      echo "Repository cloned to /app/repo"; \
    else \
      echo "No GITHUB_REPO provided, skipping clone"; \
    fi

# Non-root user
RUN useradd -m -u 1001 appuser && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"

CMD ["python", "-m", "src.server"]
