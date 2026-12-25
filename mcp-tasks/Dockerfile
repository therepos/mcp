# mcp-tasks: the owner's Google Tasks, for Claude or any MCP client to list, add, edit and complete.
# Build context is the repo root (common.py is shared by every server):
#   docker build -f mcp-tasks/Dockerfile -t mcp-tasks .
FROM python:3.12-slim-bookworm

WORKDIR /app
COPY mcp-tasks/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY common.py mcp-tasks/*.py ./
COPY mcp-tasks/static ./static

# /data = the saved Google sign-in (mount it, or every new image asks to sign in again).
ENV TASKS_DATA=/data \
    MCP_PORT=5001 \
    MCP_HOST=0.0.0.0 \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

RUN mkdir -p /data

EXPOSE 5001
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s \
    CMD python -c "import urllib.request,os; urllib.request.urlopen(f'http://127.0.0.1:{os.environ[\"MCP_PORT\"]}/healthz', timeout=4)"

CMD ["python", "server.py"]
