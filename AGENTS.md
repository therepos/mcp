# Agent instructions

Self-hosted remote MCP servers, one folder and one Docker image per server
(`ghcr.io/therepos/<id>`, built by `.github/workflows/build.yml` on every push to `main`).
Deployments use Watchtower, so `main` must always build and run.
The real compose files live in the private repo `therepos/docker` as `<id>-compose.yml`;
`<id>/compose.example.yml` here is the public, generic version.

## Layout

- `common.py`  shared plumbing: token gate, `/healthz`, `serve()`. Copied into every image.
- `<id>/server.py` + tool modules, `<id>/requirements.txt`, `<id>/Dockerfile` (context = repo root).
- Readmes and `docs/` are one-line recall notes in the format of `therepos/proxmox`'s README (rules: Layout > Readmes
  in its `AGENTS.md`, or the `readme` skill in `therepos/skills`). `ci-readme.yml` checks them with that repo's
  `scripts/lint-readme.py`.
- `README.md`: Usage, Structure (repo tree, one note per server), References (each server's readme), Resources.
- `<id>/README.md`: a quick read to recall what the server does: Usage, Structure (tool groups, not every tool),
  Setup (run, publish, connect), App. Every tool, setting and limit goes in `docs/<id>.md`, linked from it.
- `mcp-proxmox/zipper.py` is a copy of `therepos/skills` `zipper/scripts/zipper.py`. Edit it there,
  then re-copy; `ci-zipper.yml` there warns when the copies differ. The check cannot run here: that repo is
  private, and this build must never depend on a private repo.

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
- Every variable in `<id>/compose.example.yml` is listed and explained in `<id>/.env.example`, required ones
  first, so a new user fills in one file. Never commit a filled-in `.env`. CI fails when they differ.
- Exception: the pages in `mcp-tasks/site/public` are published as they are, so they carry the owner's real
  contact address. Nothing else personal goes in them.
- Do not put model names in commits, comments or docs.

## Before pushing

- `python3 -m py_compile common.py <id>/*.py`
- Build the image (`docker build -f <id>/Dockerfile -t <id>:test .`), run it against a temp folder
  and exercise the tools with an MCP client. Path-escape attempts must be rejected.
