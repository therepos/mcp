# mcp

Self-hosted remote [MCP](https://modelcontextprotocol.io) servers that give Claude (claude.ai, Desktop, Code) access
to things on your own server. One folder and one Docker image per server.

## Usage

- [mcp-proxmox](mcp-proxmox/README.md) - Access a folder on server with read-write permission.

## Structure

```
mcp
├── AGENTS.md
├── CLAUDE.md
├── .github
│   └── workflows
├── common.py
├── docs
└── mcp-proxmox
    ├── README.md
    ├── compose.example.yml
    ├── Dockerfile
    ├── server.py
    └── static
```

1. **`AGENTS.md`:** the rules every server follows, for people and AI agents. `CLAUDE.md` only points to it.
2. **`workflows`:** builds `ghcr.io/therepos/<id>` on every push to `main` and deletes merged branches.
3. **`common.py`:** the token gate and endpoints every server shares.
4. **`docs`:** the full reference for each server and for adding one.
5. **`mcp-proxmox`:** one server: its readme, a generic compose file, the image and the connector icon.

## References

- [Adding a server](docs/adding-a-server.md)

## Resources

- [Model Context Protocol](https://modelcontextprotocol.io)
- [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk)

## License

MIT
