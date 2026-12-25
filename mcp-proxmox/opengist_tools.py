# Purpose: post commands, prompts and notes to a self-hosted Opengist as copyable snippets
# =============================================================================
# Loaded by server.py:
#
#     from opengist_tools import register as register_opengist
#     register_opengist(mcp, guard=tool, read_only=READ_ONLY)
#
#   list_gists(query, limit)       newest snippets of the token's owner
#   read_gist(gist)                files and text of one snippet
#   save_gist(content, ...)        new snippet, private unless told otherwise
#   update_gist(gist, ...)         change a snippet; Opengist keeps the old revision
#
# Uses the Opengist REST API (1.14 or newer) with the standard library only. There is
# no delete tool. The token is sent only to OPENGIST_URL: redirects are not followed.
#
# Environment (without both, these tools are not registered):
#   OPENGIST_URL     https://<opengist host>
#   OPENGIST_TOKEN   Opengist access token, gist read and write scope
# =============================================================================

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Callable, Literal

from mcp.types import ToolAnnotations

MAX_CHARS = 100_000              # text returned by read_gist
MAX_POST_CHARS = 1_000_000       # text accepted per snippet
MAX_RESPONSE = 16 * 1024 * 1024
TIMEOUT = 20
UUID = re.compile(r"[0-9a-fA-F]{32}|[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}")

RO = ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False)
RW = ToolAnnotations(readOnlyHint=False, destructiveHint=False, idempotentHint=False, openWorldHint=False)

Visibility = Literal["private", "unlisted", "public"]


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *_a, **_kw):  # type: ignore[no-untyped-def]
        return None


def _gist_id(gist: str) -> str:
    """Accept a snippet id or its web address."""
    last = urllib.parse.urlsplit(gist.strip()).path.rstrip("/").rsplit("/", 1)[-1]
    if not UUID.fullmatch(last):
        raise ValueError("Not a snippet id or address. Use list_gists to find it.")
    return last


def _file_name(name: str) -> str:
    name = name.strip()
    if not name or "/" in name or "\\" in name or name in (".", ".."):
        raise ValueError("filename must be a plain file name, such as command.sh")
    return name


def register(mcp, *, guard: Callable[[ToolAnnotations], Callable], read_only: bool) -> bool:  # type: ignore[no-untyped-def]
    base = os.environ.get("OPENGIST_URL", "").strip().rstrip("/")
    token = os.environ.get("OPENGIST_TOKEN", "").strip()
    if not base and not token:
        return False
    if not (base and token) or urllib.parse.urlsplit(base).scheme not in ("http", "https"):
        print("[mcp] Opengist tools are off: set both OPENGIST_URL (http or https) and OPENGIST_TOKEN", flush=True)
        return False
    opener = urllib.request.build_opener(_NoRedirect)

    def api(method: str, path: str, body: dict[str, Any] | None = None) -> Any:
        req = urllib.request.Request(
            f"{base}/api{path}", method=method,
            data=None if body is None else json.dumps(body).encode(),
            headers={
                "Authorization": f"Bearer {token}", "Accept": "application/json",
                "Content-Type": "application/json", "User-Agent": "mcp-proxmox",
            },
        )
        try:
            with opener.open(req, timeout=TIMEOUT) as r:
                raw = r.read(MAX_RESPONSE + 1)
        except urllib.error.HTTPError as e:
            if 300 <= e.code < 400:
                raise RuntimeError("Opengist answered with a redirect; set OPENGIST_URL to its final address.") from None
            why = {
                401: "the token is missing, wrong or expired (OPENGIST_TOKEN)",
                403: "refused: the token needs gist read and write scope",
                404: "not found, or this Opengist has no API (needs 1.14 or newer)",
            }.get(e.code, "")
            detail = ""
            try:
                detail = str(json.loads(e.read(4096)).get("message", ""))[:200]
            except Exception:  # noqa: BLE001  the error body is optional
                pass
            raise RuntimeError(f"Opengist error {e.code}: {why or detail or e.reason}") from None
        except (urllib.error.URLError, TimeoutError) as e:
            raise RuntimeError(f"Opengist is not reachable: {getattr(e, 'reason', e)}") from None
        if len(raw) > MAX_RESPONSE:
            raise ValueError("The answer from Opengist is too large.")
        try:
            return json.loads(raw)
        except ValueError:
            raise RuntimeError("Opengist did not answer with JSON; check OPENGIST_URL.") from None

    def summary(g: dict[str, Any]) -> dict[str, Any]:
        # Links use OPENGIST_URL, whatever host Opengist believes it has.
        path = urllib.parse.urlsplit(g.get("html_url") or "").path
        sub = urllib.parse.urlsplit(base).path
        if sub and path.startswith(sub + "/"):
            path = path[len(sub):]
        return {
            "id": g.get("id"), "title": g.get("title"), "url": base + path,
            "visibility": g.get("visibility"), "updated": g.get("updated_at"),
        }

    @guard(RO)
    def list_gists(query: str = "", limit: int = 20) -> dict[str, Any]:
        """List the user's Opengist snippets, newest first.

        Args:
            query: keep only snippets whose title or description contains this text (looks at the newest 100).
            limit: maximum snippets to return (up to 100).
        """
        limit = max(1, min(int(limit), 100))
        found = api("GET", f"/gists?per_page={100 if query else limit}") or []
        q = query.lower()
        hits = [g for g in found if q in f"{g.get('title') or ''}\n{g.get('description') or ''}".lower()]
        return {"returned": len(hits[:limit]), "gists": [summary(g) for g in hits[:limit]]}

    @guard(RO)
    def read_gist(gist: str) -> dict[str, Any]:
        """Read the text of an Opengist snippet, for example terminal output the user pasted there.

        Args:
            gist: snippet id or its web address.
        """
        g = api("GET", f"/gists/{_gist_id(gist)}")
        files, left = [], MAX_CHARS
        for f in (g.get("files") or {}).values():
            item: dict[str, Any] = {"filename": f.get("filename"), "size": f.get("size")}
            text = f.get("content") or ""
            if (f.get("encoding") or "utf-8").lower() not in ("utf-8", "utf8", "text"):
                item["note"] = "binary file, not shown"
            else:
                item["content"] = text[:left]
                if f.get("truncated") or len(text) > left:
                    item["truncated"] = True
                left -= len(item["content"])
            files.append(item)
        return {**summary(g), "description": g.get("description"), "files": files}

    if read_only:
        return True

    def check(content: str) -> str:
        if not content.strip():
            raise ValueError("content is empty")
        if len(content) > MAX_POST_CHARS:
            raise ValueError(f"content is over {MAX_POST_CHARS:,} characters; use write_file and download_link.")
        return content

    @guard(RW)
    def save_gist(
        content: str,
        title: str,
        filename: str = "command.txt",
        description: str = "",
        visibility: Visibility = "private",
    ) -> dict[str, Any]:
        """Post text to the user's Opengist as a new snippet and return its web address. Use when the user
        wants a command, prompt or note where they can copy it on another machine. Put only the text to
        copy in content, without code fences or commentary, and explanations in description. Never
        include passwords, tokens or keys. For files, use download_link instead.

        Args:
            content: the exact text to copy.
            title: short name shown in the list.
            filename: the extension sets the highlighting, e.g. "command.sh", "prompt.txt", "script.ps1".
            description: what it is for (optional).
            visibility: keep "private" unless the user asks for something else.
        """
        g = api("POST", "/gists", {
            "title": title, "description": description, "visibility": visibility,
            "files": {_file_name(filename): {"content": check(content)}},
        })
        return summary(g)

    @guard(RW)
    def update_gist(
        gist: str,
        content: str | None = None,
        filename: str | None = None,
        title: str | None = None,
        description: str | None = None,
        visibility: Visibility | None = None,
    ) -> dict[str, Any]:
        """Change an Opengist snippet at the same web address; Opengist keeps the old text under Revisions.
        Content replaces the whole file. Arguments left out stay as they are.

        Args:
            gist: snippet id or its web address.
            content: the new text.
            filename: which file to replace; a new name adds a file. Needed only when the snippet has several.
            title: new title.
            description: new description.
            visibility: change only when the user asks.
        """
        gid = _gist_id(gist)
        body: dict[str, Any] = {
            k: v for k, v in (("title", title), ("description", description), ("visibility", visibility)) if v is not None
        }
        if content is not None:
            check(content)
            if filename is None:
                names = [f.get("filename") for f in (api("GET", f"/gists/{gid}").get("files") or {}).values()]
                if len(names) != 1:
                    raise ValueError(f"This snippet has {len(names)} files; pass filename: {', '.join(map(str, names))}")
                filename = names[0]
            body["files"] = {_file_name(filename): {"content": content}}
        elif filename is not None:
            raise ValueError("filename needs content")
        if not body:
            raise ValueError("Nothing to change.")
        return summary(api("PATCH", f"/gists/{gid}", body))

    return True
