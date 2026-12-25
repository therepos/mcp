## Usage

Lets Claude manage your own Google Tasks: list, add, edit, complete, move and delete.

## Structure

```
Google Tasks
├── Look
├── Add
├── Change
└── Remove
```

- **Look** - the lists, and the tasks in one or all of them, by text or due date.
- **Add** - one or many tasks in one go, and new lists; a task that is already open is not added twice.
- **Change** - edit, complete, reopen, or move to another list or place.
- **Remove** - deletes a single task, never a list.

## Setup

1. Create the Google client: see [Google](../docs/mcp-tasks.md#google).
2. Copy `.env.example` to `.env` and fill in the required part, then `docker compose -f compose.example.yml up -d`.
3. Point a Cloudflare Tunnel hostname at `http://<host-ip>:5001`.
4. Open `https://<hostname>/<TOKEN>/google` in a browser and sign in, once.
5. In Claude > Settings > Connectors, add a custom connector: `https://<hostname>/<TOKEN>/mcp`.

## App

```
Docker host
└── mcp-tasks
    └── /data
        └── google.json
```

- **mcp-tasks** - the container, on port 5001. Anyone with the connector URL can read and change your tasks.
  - **data** - `google.json`, the saved Google sign-in. It opens Google Tasks only, and is never shown to Claude.

## References

- [Every tool, setting and limit](../docs/mcp-tasks.md)
