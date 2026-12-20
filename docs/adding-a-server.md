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
5. **`README.md`:** a quick read: Usage, the tools as a tree, the app as a tree. Details go to
   `docs/mcp-<name>.md`.
6. **`static`:** the connector icon, `icon.svg` as source, `icon.png` at 180 px.
7. **Open paths:** `serve(..., open_prefixes=("/files/",))` opens extra paths without the token; routes there must
   check access themselves.

## Publish

1. **Build:** add the id to the matrix in `.github/workflows/build.yml`.
2. **Readme:** add the server to the Structure tree and References in `README.md`.
