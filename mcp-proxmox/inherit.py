#!/usr/bin/env python3
# Purpose: new files take the owner, group and permissions of the folder they land in
# =============================================================================
# Used by server.py (every write tool and _resolve) and transfer.py (browser uploads).
# Acts only when the server runs as root (PUID=0) and MCP_INHERIT is on (default 1).
#
# A file or folder this server creates gets its folder's owner and group, the folder's
# permissions (files without x) and always read/write for owner and group, so the app
# or Samba users who own a folder can change what Claude writes there, as on Windows.
# A file it replaces keeps its old owner and mode. Only items owned by root that
# changed during the tool call are touched; errors never fail the tool.
# =============================================================================

from __future__ import annotations

import contextvars
import os
import stat
import time
from pathlib import Path

ACTIVE = os.geteuid() == 0 and os.environ.get("MCP_INHERIT", "1").strip().lower() not in ("0", "false", "no", "off")
SLACK = 60            # seconds: the share's clock (the host) may differ a little from the container's
MAX_WALK = 100_000    # entries checked below one folder per call
ROOT: Path | None = None

# path -> ((uid, gid, mode) before the call or None, nearest folder that existed then)
Seen = dict[Path, tuple[tuple[int, int, int] | None, Path]]
_seen: contextvars.ContextVar[Seen | None] = contextvars.ContextVar("inherit_seen", default=None)


def setup(root: Path) -> None:
    global ROOT
    ROOT = root


def track(p: Path) -> None:
    """Remember a path a tool resolved, with its owner and mode as they were before the tool ran."""
    seen = _seen.get()
    if seen is None or p in seen:
        return
    try:
        st = os.lstat(p)
        seen[p] = ((st.st_uid, st.st_gid, stat.S_IMODE(st.st_mode)), p)
    except OSError:
        a = p.parent
        while _inside(a) and not os.path.lexists(a):
            a = a.parent
        seen[p] = (None, a)


class call:
    """Context manager around one tool call: fixes every tracked path when the call ends."""

    def __init__(self, writes: bool = True):
        self.on = ACTIVE and writes and ROOT is not None

    def __enter__(self) -> "call":
        if self.on:
            self.since = time.time() - SLACK
            self.token = _seen.set({})
        return self

    def __exit__(self, *_exc) -> bool:
        if self.on:
            seen = _seen.get() or {}
            _seen.reset(self.token)
            fix(seen, self.since)
        return False


def fix(paths: Seen | list[Path], since: float) -> None:
    """Fix tracked paths (dict from track) or paths created inside an existing folder (list)."""
    if not (ACTIVE and ROOT is not None):
        return
    items = paths.items() if isinstance(paths, dict) else ((Path(p), (None, Path(p).parent)) for p in paths)
    budget = [MAX_WALK]
    for p, (before, anchor) in items:
        try:
            _fix_path(p, before, anchor, since, budget)
        except Exception:  # noqa: BLE001  best effort, never fail the tool
            pass


def _fresh(st: os.stat_result, since: float) -> bool:
    return st.st_uid == 0 and st.st_ctime >= since


def _inside(p: Path) -> bool:
    return ROOT is not None and ROOT in p.parents


def _fix_path(p: Path, before: tuple[int, int, int] | None, anchor: Path, since: float, budget: list[int]) -> None:
    if not _inside(p) or not os.path.lexists(p):
        return
    # folders created on the way (mkdir parents=True), top-down so each sees its fixed parent
    chain, a = [], p.parent
    while a != anchor and a in p.parents and _inside(a):
        chain.append(a)
        a = a.parent
    for d in reversed(chain):
        if _fresh(os.lstat(d), since):
            _apply(d)
    st = os.lstat(p)
    if _fresh(st, since):
        if before and before[0] != 0:
            _restore(p, st, before)   # replaced in place (temp file + rename): keep who owned it
        else:
            _apply(p)
    if stat.S_ISDIR(st.st_mode):
        _walk(p, since, budget, deep=p != ROOT)


def _walk(top: Path, since: float, budget: list[int], deep: bool) -> None:
    # Below the share root itself only folders changed in this call are opened, so a write
    # to the root never walks the whole share.
    stack = [str(top)]
    while stack and budget[0] > 0:
        d = stack.pop()
        try:
            it = os.scandir(d)
        except OSError:
            continue
        with it:
            for e in it:
                budget[0] -= 1
                if budget[0] <= 0:
                    return
                try:
                    st = e.stat(follow_symlinks=False)
                except OSError:
                    continue
                fresh = _fresh(st, since)
                if fresh:
                    _apply(Path(e.path))
                if stat.S_ISDIR(st.st_mode) and (deep or fresh):
                    stack.append(e.path)


def _apply(p: Path) -> None:
    try:
        st = os.lstat(p)
        pst = os.stat(p.parent)
        if (st.st_uid, st.st_gid) != (pst.st_uid, pst.st_gid):
            os.chown(p, pst.st_uid, pst.st_gid, follow_symlinks=False)
        if stat.S_ISLNK(st.st_mode):
            return
        pm, cur = stat.S_IMODE(pst.st_mode), stat.S_IMODE(st.st_mode)
        if stat.S_ISDIR(st.st_mode):
            mode = (pm & 0o2777) | 0o770                   # keeps setgid, so the group carries on down
        else:
            mode = (pm & 0o666) | 0o660 | (cur & 0o111)    # folder's read/write bits, own x bits kept
        os.chmod(p, mode)                                  # chown may clear bits, so always set
    except OSError:
        pass


def _restore(p: Path, st: os.stat_result, before: tuple[int, int, int]) -> None:
    try:
        uid, gid, mode = before
        if (st.st_uid, st.st_gid) != (uid, gid):
            os.chown(p, uid, gid, follow_symlinks=False)
        if not stat.S_ISLNK(st.st_mode):
            os.chmod(p, mode)
    except OSError:
        pass
