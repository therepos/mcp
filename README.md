# mcp

Self-hosted remote [MCP](https://modelcontextprotocol.io) servers that give Claude (claude.ai, Desktop, Code) access
to things on your own server. One folder and one Docker image per server.

## Usage

1. **Deploy:** copy the server's `compose.example.yml`, set a token (`openssl rand -hex 32`), then
   `docker compose up -d`.
2. **Publish:** over HTTPS, e.g. a Cloudflare Tunnel hostname pointing at `http://<host-ip>:5001`.
3. **Connect:** claude.ai > Settings > Connectors > Add custom connector, URL `https://<hostname>/<TOKEN>/mcp`,
   OAuth fields empty. Claude Code: `claude mcp add --transport http <id> https://<hostname>/<TOKEN>/mcp`.
4. **Update:** every push to `main` rebuilds the image; Watchtower picks it up.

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
3. **`common.py`:** the token gate and endpoints every server shares. See Endpoints below.
4. **`docs`:** the full reference for each server and for adding one.
5. **`mcp-proxmox`:** one server: its readme, a generic compose file, the image and the connector icon.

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
4. **Security:** anyone with the URL has the server's access. Share only the folder you mean to, read-only unless
   Claude must write. Cloudflare Access cannot sit in front of it: claude.ai cannot log in through it.

## References

- [mcp-proxmox](mcp-proxmox/README.md)
- [mcp-proxmox reference](docs/mcp-proxmox.md)
- [Adding a server](docs/adding-a-server.md)

## Resources

- [Model Context Protocol](https://modelcontextprotocol.io)
- [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk)

## License

MIT
