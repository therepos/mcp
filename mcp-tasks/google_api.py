# Purpose: Google sign-in and Tasks API calls for mcp-tasks, standard library only
# =============================================================================
# The owner signs in once in a browser; Claude never sees a Google password or token.
#
#   GET /<MCP_TOKEN>/google   status page with the sign-in link (behind the token gate)
#   GET /oauth/callback       where Google returns. Open path, but useless without a
#                             one-time state value that only the page above hands out.
#
# The refresh token is kept in DATA_DIR/google.json (mode 600). Tokens go only to
# Google's own addresses below: redirects are not followed.
#
# Environment:
#   GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET   OAuth client of type "Web application"
#   MCP_PUBLIC_URL   https://<hostname>; <that>/oauth/callback is the redirect address
#   GOOGLE_ACCOUNT   optional: the only Google address allowed to sign in
#   TASKS_DATA       folder for google.json (default /data)
# =============================================================================

from __future__ import annotations

import base64
import hashlib
import html
import json
import os
import secrets
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

from starlette.concurrency import run_in_threadpool
from starlette.requests import Request
from starlette.responses import HTMLResponse

AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
API_URL = "https://tasks.googleapis.com/tasks/v1"
TASKS_SCOPE = "https://www.googleapis.com/auth/tasks"
SCOPES = f"openid email {TASKS_SCOPE}"
TIMEOUT = 20
MAX_RESPONSE = 16 * 1024 * 1024
STATE_SECONDS = 600
MAX_STATES = 50

SIGN_IN_HINT = "The owner must open the connector address in a browser with /google at the end instead of /mcp, and sign in."


class NotConnected(RuntimeError):
    pass


class GoogleError(RuntimeError):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *_a, **_kw):  # type: ignore[no-untyped-def]
        return None


_opener = urllib.request.build_opener(_NoRedirect)


def _http(method: str, url: str, *, data: bytes | None = None, headers: dict[str, str] | None = None) -> Any:
    req = urllib.request.Request(url, method=method, data=data, headers={"Accept": "application/json", "User-Agent": "mcp-tasks", **(headers or {})})
    try:
        with _opener.open(req, timeout=TIMEOUT) as r:
            raw = r.read(MAX_RESPONSE + 1)
    except urllib.error.HTTPError as e:
        reason = ""
        try:
            body = json.loads(e.read(16384))
            err = body.get("error")
            reason = err.get("message", "") if isinstance(err, dict) else str(err or "")
        except Exception:  # noqa: BLE001  the error body is optional
            pass
        raise GoogleError(e.code, (reason or str(e.reason))[:300]) from None
    except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
        raise RuntimeError(f"Google is not reachable: {getattr(e, 'reason', e)}") from None
    if len(raw) > MAX_RESPONSE:
        raise ValueError("The answer from Google is too large.")
    return json.loads(raw) if raw.strip() else {}


class Google:
    def __init__(self) -> None:
        self.client_id = os.environ.get("GOOGLE_CLIENT_ID", "").strip()
        self.client_secret = os.environ.get("GOOGLE_CLIENT_SECRET", "").strip()
        self.public_url = os.environ.get("MCP_PUBLIC_URL", "").strip().rstrip("/")
        self.account = os.environ.get("GOOGLE_ACCOUNT", "").strip().lower()
        self.file = Path(os.environ.get("TASKS_DATA", "").strip() or "/data") / "google.json"
        self._lock = threading.Lock()         # tokens; held while Google answers
        self._state_lock = threading.Lock()   # sign-ins under way
        self._access: tuple[str, float] = ("", 0.0)
        self._states: dict[str, tuple[str, float]] = {}

    # --- settings and saved sign-in ------------------------------------------------
    def missing(self) -> list[str]:
        need = (("GOOGLE_CLIENT_ID", self.client_id), ("GOOGLE_CLIENT_SECRET", self.client_secret), ("MCP_PUBLIC_URL", self.public_url))
        return [n for n, v in need if not v]

    @property
    def redirect_uri(self) -> str:
        return f"{self.public_url}/oauth/callback"

    def saved(self) -> dict[str, Any]:
        try:
            d = json.loads(self.file.read_text())
        except (OSError, ValueError):
            return {}
        if not isinstance(d, dict) or d.get("client_id") != self.client_id:
            return {}
        if self.account and d.get("email", "").lower() != self.account:
            return {}   # GOOGLE_ACCOUNT was changed after sign-in
        return d

    def _save(self, d: dict[str, Any]) -> None:
        self.file.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=self.file.parent, prefix=".google-")   # mkstemp creates it with mode 600
        try:
            with os.fdopen(fd, "w") as fh:
                json.dump(d, fh)
            os.replace(tmp, self.file)
        except BaseException:
            Path(tmp).unlink(missing_ok=True)
            raise

    # --- tokens ----------------------------------------------------------------------
    def _token_call(self, fields: dict[str, str]) -> dict[str, Any]:
        form = {"client_id": self.client_id, "client_secret": self.client_secret, **fields}
        return _http("POST", TOKEN_URL, data=urllib.parse.urlencode(form).encode(),
                     headers={"Content-Type": "application/x-www-form-urlencoded"})

    def _access_token(self, renew: bool = False) -> str:
        with self._lock:
            token, until = self._access
            if token and not renew and time.time() < until:
                return token
            if self.missing():
                raise NotConnected(f"This server is not set up yet: {', '.join(self.missing())} not set.")
            refresh = self.saved().get("refresh_token")
            if not refresh:
                raise NotConnected(f"Google is not connected. {SIGN_IN_HINT}")
            try:
                r = self._token_call({"grant_type": "refresh_token", "refresh_token": refresh})
            except GoogleError as e:
                if e.status in (400, 401):
                    raise NotConnected(f"Google no longer accepts the saved sign-in ({e}). {SIGN_IN_HINT} "
                                       "If this happens every 7 days, set the Google app's publishing status to In production.") from None
                raise
            self._access = (r["access_token"], time.time() + int(r.get("expires_in", 3600)) - 60)
            return self._access[0]

    # --- Tasks API ---------------------------------------------------------------------
    def api(self, method: str, path: str, *, params: dict[str, Any] | None = None, body: dict[str, Any] | None = None) -> Any:
        query = {k: ("true" if v is True else "false" if v is False else v) for k, v in (params or {}).items() if v is not None}
        url = f"{API_URL}{path}" + (f"?{urllib.parse.urlencode(query)}" if query else "")
        data = None if body is None else json.dumps(body).encode()
        renewed = False
        waits = [1, 3] if method == "GET" else []   # writes are never repeated: Google may have done them already
        token = self._access_token()
        while True:
            headers = {"Authorization": f"Bearer {token}"}
            if data is not None:
                headers["Content-Type"] = "application/json"
            elif method == "POST":
                headers["Content-Length"] = "0"
            try:
                return _http(method, url, data=data, headers=headers)
            except GoogleError as e:
                if e.status == 401 and not renewed:
                    renewed, token = True, self._access_token(renew=True)
                    continue
                if (e.status == 429 or e.status >= 500) and waits:
                    time.sleep(waits.pop(0))
                    continue
                if e.status == 404:
                    raise GoogleError(404, "Not found: check the task id and that task_list is the list it is in.") from None
                raise GoogleError(e.status, f"Google error {e.status}: {e}") from None

    # --- browser sign-in -----------------------------------------------------------------
    def _start(self) -> str:
        now = time.time()
        state, verifier = secrets.token_urlsafe(32), secrets.token_urlsafe(64)
        with self._state_lock:
            self._states = {s: v for s, v in self._states.items() if v[1] > now}
            while len(self._states) >= MAX_STATES:
                self._states.pop(next(iter(self._states)))
            self._states[state] = (verifier, now + STATE_SECONDS)
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
        q = {
            "client_id": self.client_id, "redirect_uri": self.redirect_uri, "response_type": "code", "scope": SCOPES,
            "access_type": "offline", "prompt": "consent", "state": state,
            "code_challenge": challenge, "code_challenge_method": "S256",
        }
        if self.account:
            q["login_hint"] = self.account
        return f"{AUTH_URL}?{urllib.parse.urlencode(q)}"

    def _finish(self, code: str, verifier: str) -> str:
        r = self._token_call({"grant_type": "authorization_code", "code": code, "code_verifier": verifier, "redirect_uri": self.redirect_uri})
        if TASKS_SCOPE not in r.get("scope", "").split():
            raise ValueError("Access to Google Tasks was not ticked. Try again and allow it.")
        if not r.get("refresh_token"):
            raise ValueError("Google sent no lasting sign-in. Try again.")
        # The id_token came straight from Google over TLS, so its claims are read without checking the signature.
        part = r.get("id_token", "..").split(".")[1]
        claims = json.loads(base64.urlsafe_b64decode(part + "=" * (-len(part) % 4)) or b"{}")
        email = str(claims.get("email", "")).lower()
        if self.account and (email != self.account or not claims.get("email_verified")):
            raise ValueError("That Google account is not the one this server is set up for (GOOGLE_ACCOUNT).")
        with self._lock:
            self._save({"client_id": self.client_id, "email": email, "refresh_token": r["refresh_token"], "connected": int(time.time())})
            self._access = (r["access_token"], time.time() + int(r.get("expires_in", 3600)) - 60)
        return email

    def routes(self, mcp) -> None:  # type: ignore[no-untyped-def]
        title = mcp.title or mcp.name

        def page(heading: str, text: str, *, link: tuple[str, str] | None = None, status: int = 200) -> HTMLResponse:
            button = f'<p><a class="b" href="{html.escape(link[0])}">{html.escape(link[1])}</a></p>' if link else ""
            return HTMLResponse(
                '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
                f'<meta name="robots" content="noindex"><title>{html.escape(title)}</title><style>'
                ":root{color-scheme:light dark}body{font:16px/1.5 system-ui,sans-serif;max-width:30rem;margin:15vh auto;padding:0 1.25rem}"
                "h1{font-size:1.4rem}code{overflow-wrap:anywhere}"
                ".b{display:inline-block;background:#1a5fb4;color:#fff;padding:.7rem 1.1rem;border-radius:.5rem;text-decoration:none}</style></head>"
                f"<body><h1>{html.escape(heading)}</h1><p>{text}</p>{button}</body></html>",
                status_code=status,
                # the address of the first page holds the connector token: never pass it on as a referrer
                headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer", "X-Frame-Options": "DENY",
                         "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'"},
            )

        @mcp.custom_route("/google", methods=["GET"], include_in_schema=False)
        async def start(_request: Request):  # type: ignore[no-untyped-def]
            if self.missing():
                return page("Setup is not finished", f"Set {html.escape(', '.join(self.missing()))} and restart the server.", status=503)
            who = self.saved().get("email")
            redirect = f"Redirect address to register at Google: <code>{html.escape(self.redirect_uri)}</code>"
            if who:
                return page("Google Tasks is connected", f"Signed in as {html.escape(who)}. Sign in again only to change the account or repair the connection.",
                            link=(self._start(), "Sign in again"))
            return page("Connect Google Tasks", f"Sign in once with the Google account whose tasks Claude may manage.<br><br>{redirect}",
                        link=(self._start(), "Sign in with Google"))

        @mcp.custom_route("/oauth/callback", methods=["GET"], include_in_schema=False)
        async def callback(request: Request):  # type: ignore[no-untyped-def]
            q = request.query_params
            with self._state_lock:
                verifier, until = self._states.pop(q.get("state", ""), ("", 0.0))
            if not verifier or time.time() > until:
                return page("This link has expired", "Start again from the connector's /google page.", status=400)
            if q.get("error") or not q.get("code"):
                return page("Not connected", "Google sign-in was cancelled or refused. Start again from the connector's /google page.", status=400)
            try:
                email = await run_in_threadpool(self._finish, q["code"], verifier)
            except Exception as e:  # noqa: BLE001
                return page("Not connected", html.escape(str(e)), status=400)
            return page("Google Tasks is connected", f"Signed in as {html.escape(email)}. You can close this page and go back to Claude.")
