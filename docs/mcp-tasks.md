## Usage

Reference for mcp-tasks: the full setup from start to finish, and every tool, setting and limit.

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

## Setup

1. [Google](#google) steps 1 to 4: the project, the app and the client.
2. [Site](#site): the home page and privacy policy that Google asks for.
3. [Run](#run): the container, behind a Cloudflare Tunnel hostname.
4. [Google](#google) steps 5 and 6: enter the page links and publish the app.
5. [Sign-in](#sign-in): once, in a browser.
6. [Connect](#connect): add the connector in Claude and test it.

- **Needs** - a domain on Cloudflare with a Tunnel, a Docker host, and your own fork of this repo for the site.
- **Hostname** - one name such as `mcp-tasks.example.com` serves the connector and both pages.

## Google

1. In [Google Cloud](https://console.cloud.google.com), create a project, search for Google Tasks API and enable it.
2. Google Auth Platform > Get started: an app name without the word Google, your address as support email, audience External.
3. Clients > Create client: type Web application, redirect URI `https://<hostname>/oauth/callback`, no JavaScript origins.
4. Copy the client id and secret into `.env`. If the secret is hidden later, Add secret makes a new one.
5. Branding: home page `https://<hostname>`, privacy policy `https://<hostname>/privacy`, authorised domain your domain. No logo.
6. Audience > Publish app. Skip Verify branding: it is not needed for your own use.

- **Publish app greyed out** - Branding has no home page or privacy policy link yet.
- **Testing** - works without the pages if you add yourself under Test users, but Google ends the sign-in every 7 days.

## Site

```
mcp-tasks/site
├── wrangler.jsonc
└── public
    ├── index.html
    └── privacy.html
```

1. In your fork, put your contact address in both pages in `mcp-tasks/site/public`.
2. Cloudflare > Workers & Pages > Create application > From Git repository: pick the fork.
3. Project name `mcp-tasks-site`, the `name` in `wrangler.jsonc`. No build command; deploy command `npx wrangler deploy`.
4. Advanced settings: path `/mcp-tasks/site`. Turn Preview builds off and leave Cloudflare Access off, then deploy.
5. Domains > Add Route, three times, zone your domain: `<hostname>/`, `<hostname>/privacy`, `<hostname>/privacy.html`.
6. Settings > Builds: build watch path `mcp-tasks/site/*`.

- **Why** - Google publishes an External app only when Branding has a home page and a privacy policy on your own domain.
- **Routes** - they work once the hostname exists, so add the Tunnel hostname in [Run](#run) first. Every other path reaches the connector.
- **/privacy** - Cloudflare serves `privacy.html` there and redirects the longer address, so both routes are needed.
- **Updates** - a push that changes this folder is published by Cloudflare; nothing is uploaded by hand.

## Run

1. Copy `mcp-tasks.env` to `.env`. Make `MCP_TOKEN` with `openssl rand -hex 32` and fill in the rest of the required part.
2. Start it with `docker compose -f compose.example.yml up -d`. In Portainer, set the same names as the stack's variables.
3. Cloudflare Tunnel: add the public hostname `<hostname>`, service `http://<host-ip>:<HOST_PORT>`.
4. Open `https://<hostname>/healthz`: it answers with `ok`.

## Sign-in

```
https://<hostname>
├── /<TOKEN>/google
└── /oauth/callback
```

- **First time** - open `https://<hostname>/<TOKEN>/google`, sign in and tick Google Tasks; it ends on Google Tasks is connected.
- **google** - the page to sign in, or to see which account is connected.
- **callback** - where Google returns; it needs a one-time code from the page above, valid for 10 minutes.
- **Unverified app** - Google warns about it because the app is your own: Advanced, then continue.
- **Access** - the sign-in covers your address and Google Tasks, nothing else.
- **Disconnect** - remove the app at [Google connections](https://myaccount.google.com/connections), then delete `google.json`.
- **Access blocked** - the app is in Testing and your address is not a test user.

## Connect

1. Claude > Customize > Connectors > Add custom connector: `https://<hostname>/<TOKEN>/mcp`. Sign-in method stays No sign-in.
2. In a chat, ask for your task lists, then ask to add a test task with a due date.
3. Check the task in Google Tasks, then ask to delete it.

- **Use** - ask to add what is still open in a chat to Google Tasks; nothing is added unasked.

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
