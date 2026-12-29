## Usage

Self-hosted remote MCP servers that connect Claude, or any MCP client, to my own tools and data.

## Structure

```
mcp
├── AGENTS.md
├── CLAUDE.md
├── LICENSE
├── .github
│   └── workflows
├── common.py
├── docs
├── mcp-kb
│   ├── README.md
│   ├── mcp-kb.env
│   ├── compose.example.yml
│   ├── Dockerfile
│   ├── server.py
│   └── static
├── mcp-proxmox
│   ├── README.md
│   ├── mcp-proxmox.env
│   ├── compose.example.yml
│   ├── Dockerfile
│   ├── server.py
│   └── static
└── mcp-tasks
    ├── README.md
    ├── mcp-tasks.env
    ├── compose.example.yml
    ├── Dockerfile
    ├── server.py
    ├── site
    └── static
```

- **AGENTS.md** - the rules every server follows.
- **workflows** - builds `ghcr.io/therepos/<id>` on every push to `main`, checks the readmes and deletes merged branches.
- **common.py** - the token gate and endpoints every server shares.
- **docs** - the full reference of each server, and how to add one.
- **mcp-kb** - queries an audit knowledge base held in one SQLite file, read-only.
  - **mcp-kb.env** - every setting to fill in before installing.
  - **compose.example.yml** - a generic compose file; the real one is in `therepos/docker`.
  - **static** - the connector icon.
- **mcp-proxmox** - works with files in a folder on the Proxmox server.
  - **mcp-proxmox.env** - every setting to fill in before installing.
  - **compose.example.yml** - a generic compose file; the real one is in `therepos/docker`.
  - **static** - the connector icon.
- **mcp-tasks** - manages the owner's Google Tasks.
  - **mcp-tasks.env** - every setting to fill in before installing.
  - **compose.example.yml** - a generic compose file; the real one is in `therepos/docker`.
  - **site** - the home page and privacy policy Google asks for, published by Cloudflare from this folder.
  - **static** - the connector icon.

## References

- [mcp-kb](mcp-kb/README.md)
- [mcp-proxmox](mcp-proxmox/README.md)
- [mcp-tasks](mcp-tasks/README.md)
- [Adding a server](docs/adding-a-server.md)

## Resources

- [Model Context Protocol](https://modelcontextprotocol.io)
- [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk)
