## Usage

Reference for mcp-tasks: every tool, setting and limit, and how to set up the Google side.

## Structure

```
Google Tasks
├── Look
│   ├── list_task_lists
│   └── list_tasks
├── Add
│   ├── add_tasks
│   └── create_task_list
├── Change
│   ├── update_task
│   └── move_task
└── Remove
    └── delete_task
```

- **Look** - find lists and tasks.
  - **list_tasks** - open tasks in the order Google shows them. Filters: `query`, `due_from`, `due_to`, `include_completed`; `@all` looks in every list.
- **Add** - new tasks and lists.
  - **add_tasks** - up to 50, in order, at the top of the list; `parent` makes them subtasks.
    - **skip_existing** - an open task with the same title is skipped and named; `false` adds it anyway.
- **Change** - arguments left out stay as they are.
  - **update_task** - title, notes, due date, `completed` or `open`; an empty `due` or `notes` clears it.
  - **move_task** - to another list (`to_list`), under a task (`parent`) or behind one (`after`).
- **Remove** - one task at a time.
  - **delete_task** - a task assigned from Google Docs or Chat is deleted there too.

## Google

1. In [Google Cloud](https://console.cloud.google.com), create a project and enable the Google Tasks API.
2. In Google Auth Platform, set up the app: audience External, your own address as the contact.
3. Publish the two pages in `mcp-tasks/site`: see [Site](#site). Under Branding, enter the home page and privacy policy links.
4. Under Audience, publish the app to In production. In Testing, Google ends the sign-in after 7 days.
5. Under Clients, create one of type Web application, with redirect URI `https://<hostname>/oauth/callback`.
6. Put its id and secret in `.env`.

## Site

```
mcp-tasks/site
├── wrangler.jsonc
└── public
    ├── index.html
    └── privacy.html
```

- **Why** - Google publishes an External app only when Branding has a home page and a privacy policy on your own domain.
- **wrangler.jsonc** - tells Cloudflare to publish `public`; `name` is the Cloudflare project name.
- **public** - the two pages. Put your own contact address in both.
- **Publish** - Cloudflare > Workers & Pages > Create application > From Git repository, project name `mcp-tasks-site`, path `mcp-tasks/site`.
- **Address** - on the project's Domains tab, add three routes: `<hostname>/`, `<hostname>/privacy` and `<hostname>/privacy.html`.
- **Connector** - the hostname is the connector's own; every other path still reaches it.
- **Links** - Cloudflare serves `privacy.html` at `/privacy`; give Google `https://<hostname>` and `https://<hostname>/privacy`.
- **Updates** - a push that changes this folder is published by Cloudflare; set its build watch path to `mcp-tasks/site/*`.

## Sign-in

```
https://<hostname>
├── /<TOKEN>/google
└── /oauth/callback
```

- **google** - the page to sign in, or to see which account is connected.
- **callback** - where Google returns; it needs a one-time code from the page above, valid for 10 minutes.
- **Unverified app** - Google warns about it because the app is your own: Advanced, then continue.
- **Access** - the sign-in covers your address and Google Tasks, nothing else.
- **Disconnect** - remove the app at [Google connections](https://myaccount.google.com/connections), then delete `google.json`.

## Settings

```
environment
├── MCP_TOKEN
├── MCP_PUBLIC_URL
├── GOOGLE_CLIENT_ID
├── GOOGLE_CLIENT_SECRET
├── GOOGLE_ACCOUNT
├── MCP_READ_ONLY
├── MCP_NAME
├── MCP_TITLE
├── TASKS_DATA
├── MCP_PORT
└── MCP_HOST
```

- **MCP_TOKEN** - the secret in the connector URL, 16 characters or more. Required.
- **MCP_PUBLIC_URL** - `https://<hostname>`, needed for the Google sign-in. Required.
- **GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET** - the Google client. Required; another client needs a new sign-in.
- **GOOGLE_ACCOUNT** - the only address allowed to sign in; empty allows any.
- **MCP_READ_ONLY** - `1` keeps only the tools that read.
- **MCP_NAME** - the server name, default `mcp-tasks`.
- **MCP_TITLE** - the name Claude shows, default `Google Tasks`.
- **TASKS_DATA** - the folder for `google.json`, default `/data`.
- **MCP_PORT** - the port inside the container, 5001.
- **MCP_HOST** - the bind address, default `0.0.0.0`.

## Limits

- **Due** - a date only; Google Tasks gives no access to a time of day.
- **Text** - titles up to 1,024 characters, notes up to 8,192.
- **Long lists** - the first 2,000 tasks of a list are looked at; the tool says when there are more.
- **Repeating tasks** - cannot be created, and cannot be or have subtasks.

## References

- [mcp-tasks](../mcp-tasks/README.md)
