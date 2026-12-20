FROM python:3.12-slim

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    EMBED_BACKEND=fastembed

COPY pyproject.toml ./
COPY src ./src
RUN pip install --no-cache-dir -e ".[cloud]"

COPY mcp_server ./mcp_server
COPY data ./data
COPY scripts ./scripts
RUN python scripts/create_inventory_db.py && python scripts/build_policy_index.py

RUN useradd --create-home appuser && chown -R appuser /app
USER appuser

EXPOSE 8000
CMD ["uvicorn", "supply_agent.api:app", "--host", "0.0.0.0", "--port", "8000"]