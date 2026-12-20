# Agent instructions

Self-hosted remote MCP servers, one folder and one Docker image per server
(`ghcr.io/therepos/<id>`, built by `.github/workflows/build.yml` on every push to `main`).
Deployments use Watchtower, so `main` must always build and run.
The real compose files live in the private repo `therepos/docker` as `<id>-compose.yml`;
`<id>/compose.example.yml` here is the public, generic version.

## Layout

- `common.py`  shared plumbing: token gate, `/healthz`, `serve()`. Copied into every image.
- `<id>/server.py` + tool modules, `<id>/requirements.txt`, `<id>/Dockerfile` (context = repo root).
- Readmes follow `therepos/proxmox`: plain English, no prose paragraphs; trees show structure with no comments
  beside the lines, notes go under each tree as numbered points opening with a bold label (`**Browse:**`).
- `README.md`: Usage (a table of the servers, each linking its readme), Structure (repo tree), References,
  Resources, License. Nothing about one server goes there.
- `<id>/README.md`: a quick read to recall what the server does: Usage (run, publish, connect), Tools (groups,
  not every tool), App. Every tool, setting and limit goes in `docs/<id>.md`, linked from the server's readme.
- `mcp-proxmox/zipper.py` is a copy of `therepos/skills` `zipper/scripts/zipper.py`. Edit it there,
  then re-copy; CI warns when the copies differ.

## Rules

- Server id: lowercase `mcp-<name>` (kebab-case), used for folder, image and container.
- The label shown in claude.ai is a display title (`MCP_TITLE`, e.g. mcp-proxmox = "Proxmox"); the
  icon lives in `<id>/static/` (`icon.svg` source, `icon.png` 180px, `favicon.ico`).
- All servers keep the endpoint contract in `common.py`: `/healthz`, `/<TOKEN>/mcp`, Bearer on
  `/mcp`, public icon files (`/favicon.ico`, `/icon.png`, `/icon.svg`) and a blank `GET /` linking them,
  404 otherwise. Do not add OAuth or change this without discussion.
- Python deps go in `<id>/requirements.txt`; optional imports stay lazy so the server still boots
  and the tool says what is missing. Host programs go in the Dockerfile.
- Every path a tool takes is relative to the share root and jailed there.
- Configuration only through environment variables; nothing personal in code or docs
  (no tokens, domains, LAN IPs, serial numbers or MAC addresses; use `<host-ip>`).
- Do not put model names in commits, comments or docs.

## Before pushing

- `python3 -m py_compile common.py <id>/*.py`
- Build the image (`docker build -f <id>/Dockerfile -t <id>:test .`), run it against a temp folder
  and exercise the tools with an MCP client. Path-escape attempts must be rejected.
