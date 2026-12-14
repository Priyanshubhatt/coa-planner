# Stage 1: build the web page.
FROM node:22-alpine AS web
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY web/ ./
RUN npm run build

# Stage 2: the Python API, which also serves the built page at "/".
FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-cache-dir .
COPY scenarios ./scenarios
COPY --from=web /web/dist ./web/dist
ENV COA_SCENARIO_DIR=/app/scenarios \
    COA_WEB_DIR=/app/web/dist
RUN useradd --create-home app
USER app
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"
CMD ["uvicorn", "coa.api:app", "--host", "0.0.0.0", "--port", "8000"]
