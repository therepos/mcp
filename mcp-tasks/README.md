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

1. Google: create the project, the app and the client: see [Google](../docs/mcp-tasks.md#google).
2. Publish the home page and privacy policy in `site` with Cloudflare: see [Site](../docs/mcp-tasks.md#site).
3. Copy `mcp-tasks.env` to `.env` and fill in the required part, then `docker compose -f compose.example.yml up -d`.
4. Point a Cloudflare Tunnel hostname at `http://<host-ip>:5001`.
5. In Google, enter the two page links under Branding and publish the app.
6. Open `https://<hostname>/<TOKEN>/google` in a browser and sign in, once.
7. In Claude > Customize > Connectors, add a custom connector: `https://<hostname>/<TOKEN>/mcp`.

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

- [Setup from start to finish](../docs/mcp-tasks.md#setup)
- [Every tool, setting and limit](../docs/mcp-tasks.md)
