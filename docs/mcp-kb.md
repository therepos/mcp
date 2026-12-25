## Usage

Reference for mcp-kb: every tool, setting and limit. Every tool only reads; the database is opened read-only.

## Structure

```
Audit KB
├── Search
│   └── search
├── Read
│   └── get_doc
├── Engagements
│   └── engagements
├── Track record
│   └── track_record
└── Methodology
    ├── methodology
    └── source_rows
```

- **Search** - find text across all documents.
  - **search** - every word must match; `"quotes"` for a phrase, `OR` between alternatives. Filters: `doctype`, `client`, `year_from`, `year_to`. Up to 50 hits.
- **Read** - look at one document.
  - **get_doc** - details, the list of pieces, and text from `offset`, up to 40,000 characters a call; `part_id` reads one piece.
- **Engagements** - what exists per client.
  - **engagements** - one line per client, engagement and year with document counts by type. Up to 100 lines.
- **Track record** - what was audited, for whom and when.
  - **track_record** - with no arguments, the sectors and their job counts; else one row per job. Filters: `client`, `industry`, `process`, `year_from`, `year_to`, `status`. `details` adds dates, fee, team, contacts and sources. Up to 100 jobs.
- **Methodology** - how a process is audited.
  - **methodology** - with no arguments, the list of processes; with `process`, its entries. Filters: `text`, `min_clients`. Up to 100 entries.
  - **source_rows** - the workpaper rows behind an entry, up to 40.

## Database

```
kb.db
├── docs
├── parts
├── parts_fts
├── registry
├── methodology
└── rcm_rows
```

- **docs** - one row per document: name, type, client, engagement, year, status.
- **parts** - the text of each document in pieces: body, table, sheet, slide, page.
- **parts_fts** - the FTS5 index over `parts`.
- **registry** - one row per engagement; optional, `track_record` says when it is missing.
- **methodology** - the consolidated entries; optional, the tool says when it is missing.
- **rcm_rows** - the workpaper rows that `source_rows` returns; optional.

## Settings

```
Environment
├── MCP_TOKEN
├── MCP_PORT
├── MCP_HOST
├── KB_DB
├── MCP_NAME
├── MCP_TITLE
└── MCP_PUBLIC_URL
```

- **MCP_TOKEN** - the secret in the connector URL, 16 characters or more. Required.
- **MCP_PORT** - the listen port, default 5001.
- **MCP_HOST** - the bind address, default `0.0.0.0`.
- **KB_DB** - the database file inside the container, default `/kb/kb.db`.
- **MCP_NAME** - the server name, default `mcp-kb`.
- **MCP_TITLE** - the name Claude shows, default `Audit KB`.
- **MCP_PUBLIC_URL** - `https://<hostname>`, used for the connector icon links. Optional.

## Limits

- **Read-only** - mount the folder `:ro`; a database in WAL mode is still readable when its `-wal` and `-shm` files are absent.
- **Scans** - documents without extracted text cannot be found by `search`; `get_doc` says so.
- **Search words** - each word is quoted for FTS5, so hyphenated words such as `cut-off` work.
