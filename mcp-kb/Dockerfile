# mcp-kb: an audit knowledge base (one SQLite file) that Claude / any MCP client can query, read-only.
# Build context is the repo root (common.py is shared by every server):
#   docker build -f mcp-kb/Dockerfile -t mcp-kb .
FROM python:3.12-slim-bookworm

WORKDIR /app
COPY mcp-kb/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY common.py mcp-kb/*.py ./
COPY mcp-kb/static ./static

# /kb = the folder that holds the database (mount it read-only). The server only reads.
ENV KB_DB=/kb/kb.db \
    MCP_PORT=5001 \
    MCP_HOST=0.0.0.0 \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

EXPOSE 5001
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s \
    CMD python -c "import urllib.request,os; urllib.request.urlopen(f'http://127.0.0.1:{os.environ[\"MCP_PORT\"]}/healthz', timeout=4)"

CMD ["python", "server.py"]
