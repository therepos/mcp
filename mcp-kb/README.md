## Usage

Lets Claude query an audit knowledge base held in one SQLite file: search, documents, engagements and methodology.

## Structure

```
Audit KB
├── Search
├── Read
├── Engagements
├── Track record
└── Methodology
```

- **Search** - full-text search over the extracted text, with snippets.
- **Read** - one document, a page of text at a time.
- **Engagements** - what exists per client and year.
- **Track record** - past jobs by client, sector or process, from the registry.
- **Methodology** - risks, expected controls and test steps per process, with the workpaper rows behind them.

## Setup

1. Copy `.env.example` to `.env` and fill in the required part, then `docker compose -f compose.example.yml up -d`.
2. Point a Cloudflare Tunnel hostname at `http://<host-ip>:5001`.
3. In Claude > Settings > Connectors, add a custom connector: `https://<hostname>/<TOKEN>/mcp`.

## App

```
Docker host
└── mcp-kb
    └── /kb
        └── kb.db
```

- **mcp-kb** - the container, on port 5001. Anyone with the connector URL can read every document.
  - **kb** - the folder that holds the database, mounted `:ro`. The server never writes.
  - **kb.db** - the knowledge base; it is built elsewhere and only read here.

## References

- [Every tool, setting and limit](../docs/mcp-kb.md)
