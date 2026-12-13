# mcp-proxmox: one folder on your server, exposed to Claude / any MCP client.
# Build context is the repo root (common.py is shared by every server):
#   docker build -f mcp-proxmox/Dockerfile -t mcp-proxmox .
FROM python:3.12-slim-bookworm

# 7-Zip (transfer archives), tesseract (OCR), LibreOffice without GUI (office -> PDF), fonts for PDFs
RUN apt-get update && apt-get install -y --no-install-recommends \
        7zip \
        tesseract-ocr tesseract-ocr-eng \
        libreoffice-writer-nogui libreoffice-calc-nogui libreoffice-impress-nogui \
        fonts-dejavu-core fonts-liberation \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY mcp-proxmox/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY common.py mcp-proxmox/*.py ./
COPY mcp-proxmox/static ./static
COPY mcp-proxmox/entrypoint.sh /usr/local/bin/entrypoint.sh

# /share = the folder to expose (mount it). /data = small writable state
# (saved zip password, LibreOffice profile). HOME points there so any user id works.
# Runs as root (PUID=0): every mounted file can be changed, and new files take their folder's
# owner and permissions (inherit.py). Another PUID:PGID drops to that user after fixing /data.
ENV MCP_ROOT=/share \
    MCP_PORT=5001 \
    MCP_HOST=0.0.0.0 \
    ZIPPER_CONFIG=/data/zipper.json \
    HOME=/data \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PUID=0 \
    PGID=0
RUN mkdir -p /share /data && chmod 777 /data

EXPOSE 5001
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s \
    CMD python -c "import urllib.request,os; urllib.request.urlopen(f'http://127.0.0.1:{os.environ[\"MCP_PORT\"]}/healthz', timeout=4)"

ENTRYPOINT ["entrypoint.sh"]
CMD ["python", "server.py"]
