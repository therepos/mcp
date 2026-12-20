## Usage

How to add a server to this repo. The id is `mcp-<name>` (lowercase, kebab-case), used for the folder, the image
and the container.

## Server

```
mcp-<name>
├── server.py
├── requirements.txt
├── Dockerfile
├── compose.example.yml
├── README.md
└── static
    ├── icon.svg
    ├── icon.png
    └── favicon.ico
```

1. **`server.py`:** imports `env` and `serve` from `common` and ends with `serve(mcp)`, which adds the token gate
   and the shared endpoints:
   ```python
   import os, sys
   from mcp.server.mcpserver import MCPServer
   _HERE = os.path.dirname(os.path.abspath(__file__))
   sys.path[:0] = [_HERE, os.path.dirname(_HERE)]
   from common import env, serve

   mcp = MCPServer("mcp-<name>", instructions="what this server is for")

   @mcp.tool()
   def hello(name: str) -> str:
       """Say hello."""
       return f"hello {name}"

   if __name__ == "__main__":
       serve(mcp)
   ```
2. **`requirements.txt`:** Python libraries. Optional imports stay lazy, so the server still starts and the tool
   says what is missing.
3. **`Dockerfile`:** copy mcp-proxmox's; the build context is the repo root.
4. **`compose.example.yml`:** generic, nothing personal. The real one goes in `therepos/docker` as
   `mcp-<name>-compose.yml`.
5. **`README.md`:** a quick read: Usage (run, publish, connect), the tools as a tree, the app as a tree. Details
   go to `docs/mcp-<name>.md`, linked from it.
6. **`static`:** the connector icon, `icon.svg` as source, `icon.png` at 180 px.
7. **Open paths:** `serve(..., open_prefixes=("/files/",))` opens extra paths without the token; routes there must
   check access themselves.

## Endpoints

```
<hostname>
├── /<TOKEN>/mcp
├── /mcp
├── /healthz
├── /favicon.ico, /icon.png, /icon.svg
└── /
```

1. **`/<TOKEN>/mcp`:** the MCP endpoint claude.ai uses; the token in the path is the only credential.
2. **`/mcp`:** the same, with `Authorization: Bearer <TOKEN>`.
3. **Open:** `/healthz`, the icon files and a blank `/` need no token. Anything else, or a wrong token, is a 404.

## Publish

1. **Build:** add the id to the matrix in `.github/workflows/build.yml`.
2. **Readme:** add a row to the Usage table and the folder to the Structure tree in `README.md`.
