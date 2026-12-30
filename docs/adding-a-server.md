## Usage

Adds a server to this repo; its id is `mcp-<name>`, used for the folder, the image and the container.

## Structure

```
mcp-<name>
├── server.py
├── requirements.txt
├── Dockerfile
├── mcp-<name>.env
├── compose.example.yml
├── README.md
└── static
    ├── icon.svg
    ├── icon.png
    └── favicon.ico
```

- **server.py** - the tools; starts from the code below.
- **requirements.txt** - Python libraries. Import optional ones lazily, so the server still starts and the tool says what is missing.
- **Dockerfile** - copy the one of mcp-proxmox; the build context is the repo root.
- **mcp-<name>.env** - every variable the compose file reads, required ones first, each with a comment. CI checks that none is missing.
- **compose.example.yml** - generic, nothing personal. The real one goes in `therepos/docker` as `mcp-<name>-compose.yml`.
- **README.md** - recall notes; every tool and setting goes in `docs/mcp-<name>.md`.
- **static** - the connector icon: `icon.svg` is the source, `icon.png` is 180 px.

## Server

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

- **serve** - adds the token gate and the endpoints below.
- **open_prefixes** - `serve(mcp, open_prefixes=("/files/",))` opens paths without the token; those routes must check access themselves.

## Endpoints

```
<hostname>
├── /<TOKEN>/mcp
├── /mcp
├── /healthz
├── /favicon.ico, /icon.png, /icon.svg
└── /
```

- **Token path** - what claude.ai uses; the token in the address is the only credential.
- **Bearer** - `/mcp` is the same, with `Authorization: Bearer <TOKEN>`.
- **Open** - `/healthz`, the icons and a blank `/` need no token. Anything else, or a wrong token, is a 404.

## Publish

1. Add the id to the matrix in `.github/workflows/ci-build.yml`.
2. Add the folder to the tree, a note and a reference in `README.md`.
