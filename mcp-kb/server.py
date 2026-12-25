#!/usr/bin/env python3
# Purpose: MCP server that lets Claude query the audit knowledge base (kb.db): full-text search, documents, engagements, methodology
# =============================================================================
# Runs as the ghcr.io/therepos/mcp-kb image (see Dockerfile; server id: mcp-kb).
# HTTP endpoints, token gate and health check come from ../common.py.
# The database is opened read-only for every call: this server never writes to it, so the scripts that
# build the knowledge base can replace their tables while it runs.
#
# Tools:
#   search(query, ...)        full-text search over the extracted text, with snippets
#   get_doc(doc_id, ...)      one document: its details, its parts, and its text in pages
#   engagements(...)          engagement folders with what each holds
#   track_record(...)         past jobs from the registry, by client, industry or process
#   methodology(process, ...) consolidated risks, expected controls and test procedures per process
#   source_rows(row_ids)      the workpaper rows behind a methodology entry
#
# Environment (in addition to MCP_TOKEN / MCP_PORT / MCP_HOST, see common.py):
#   KB_DB           path to kb.db (required)
#   MCP_NAME        server name shown to Claude      (default "mcp-kb")
#   MCP_TITLE       display name for MCP clients     (default "Audit KB")
#   MCP_PUBLIC_URL  https://<host>, used for the connector icon links (optional)
# =============================================================================

from __future__ import annotations

import functools
import json
import os
import re
import sqlite3
import sys
from typing import Any

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [_HERE, os.path.dirname(_HERE)]
from common import env, icons, serve  # noqa: E402

# --- Config ------------------------------------------------------------------
NAME = env("MCP_NAME", "mcp-kb")
TITLE = env("MCP_TITLE", "Audit KB")
STATIC = os.path.join(_HERE, "static")
PUBLIC_URL = env("MCP_PUBLIC_URL", "")
DB = os.path.realpath(env("KB_DB", required=True))
if not os.path.isfile(DB):
    sys.exit(f"KB_DB is not a file: {DB}")

MAX_CHARS = 40_000     # hard cap on document text returned by one get_doc call
MAX_ROWS = 100         # hard cap on rows returned by any tool


def _db() -> sqlite3.Connection:
    # kb.db is in WAL mode. On a read-only mount SQLite can read it only while its -wal and -shm files exist; when the last
    # writer has closed and removed them, the plain read-only open fails, and the file is then complete on its own, so
    # immutable=1 (no locks, no WAL) is safe.
    for opts in ("mode=ro", "mode=ro&immutable=1"):
        con = sqlite3.connect(f"file:{DB}?{opts}", uri=True, timeout=10)
        try:
            con.execute("select 1 from sqlite_master limit 1").fetchone()
        except sqlite3.OperationalError:
            con.close()
            continue
        con.row_factory = sqlite3.Row
        return con
    raise ToolError("The knowledge base database cannot be opened.")


def _has(con: sqlite3.Connection, table: str) -> bool:
    return con.execute("select 1 from sqlite_master where type = 'table' and name = ?", (table,)).fetchone() is not None


def _cap(n: int, default: int, top: int = MAX_ROWS) -> int:
    return max(1, min(int(n or default), top))


def _fts(query: str) -> str:
    """Turn what a person types into an FTS5 query. Every word is quoted, because an unquoted hyphen ("cut-off")
    makes FTS5 read the second half as a column name. A query that already has quotes or OR / NOT / NEAR is passed as is."""
    q = (query or "").strip()
    if not q:
        raise ToolError("query is empty")
    if '"' in q or re.search(r"\b(OR|NOT|NEAR)\b", q):
        return q
    return " ".join('"' + w.replace('"', "") + '"' for w in q.split())


# --- Server ------------------------------------------------------------------
mcp = MCPServer(
    NAME,
    title=TITLE,
    website_url=PUBLIC_URL or None,
    icons=icons(STATIC, PUBLIC_URL),
    instructions=(
        "Read-only access to an internal audit knowledge base: the extracted text of key documents from past engagements "
        "(RCMs, audit programmes, reports, engagement letters, proposals, fee papers, audit committee papers), a "
        "methodology library and an engagement registry. For how the team audits a process (risks, expected controls, "
        "test steps), start with methodology: call it with no arguments for the list of processes. Its entries are a draft "
        "merged from old workpapers: say how many clients an entry rests on and pass on its notes. For anything else use "
        "search, then get_doc on a hit to read it; quote the document name, client and year as the source. "
        "track_record lists past jobs by sector, process or client; engagements lists what exists per client. The year of a document is sometimes a guess from the file date (yearsource = "
        "modified). Scanned PDFs have no text and cannot be found by search. Client information here is confidential."
    ),
)


def tool(fn):  # type: ignore[no-untyped-def]
    """Register a read-only tool and surface exceptions to Claude as readable messages, without the host path."""
    @functools.wraps(fn)
    def guarded(*a, **kw):  # type: ignore[no-untyped-def]
        try:
            return fn(*a, **kw)
        except ToolError:
            raise
        except sqlite3.OperationalError as e:
            raise ToolError(f"Database error: {str(e).replace(DB, '<kb.db>')}. For search, put each word in double quotes.") from e
        except Exception as e:  # noqa: BLE001
            raise ToolError(f"{type(e).__name__}: {str(e).replace(DB, '<kb.db>')}") from e
    return mcp.tool(annotations=ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False))(guarded)


DOC_COLS = "d.id as doc_id, d.name, d.doctype, d.client, d.engagement, d.year, d.yearsource, d.process as folder"


@tool
def search(query: str, doctype: str = "", client: str = "", year_from: int = 0, year_to: int = 0, limit: int = 10) -> dict[str, Any]:
    """Full-text search over the extracted text of the knowledge base. Returns the best matching pieces with a snippet.

    Args:
        query: words to find; all must appear in the same piece. Use "double quotes" for an exact phrase, OR between alternatives.
        doctype: optional, one of RCM, Audit programme, Final report, Engagement letter, Proposal, Fee, AC paper, Planning memo, Walkthrough, Issues, Closing.
        client: optional, part of the client folder name.
        year_from: optional first year (inclusive).
        year_to: optional last year (inclusive).
        limit: number of hits, 1 to 50.
    """
    where = ["parts_fts match ?"]; args: list[Any] = [_fts(query)]
    if doctype: where.append("d.doctype = ?"); args.append(doctype)
    if client: where.append("d.client like ?"); args.append(f"%{client}%")
    if year_from: where.append("d.year >= ?"); args.append(str(year_from))
    if year_to: where.append("d.year <= ?"); args.append(str(year_to))
    sql = f"""select {DOC_COLS}, p.id as part_id, p.kind, p.title, snippet(parts_fts, 1, '[', ']', ' ... ', 40) as snippet
              from parts_fts join parts p on p.id = parts_fts.rowid join docs d on d.id = p.doc_id
              where {' and '.join(where)} order by bm25(parts_fts) limit ?"""
    with _db() as con:
        hits = [dict(r) for r in con.execute(sql, args + [_cap(limit, 10, 50)])]
    return {"query": args[0], "returned": len(hits), "hits": hits,
            "next": "get_doc(doc_id, part_id=...) reads the piece a hit came from" if hits else "no hits: try fewer or different words"}


@tool
def get_doc(doc_id: int, part_id: int = 0, offset: int = 0, max_chars: int = 15_000) -> dict[str, Any]:
    """Read one document: its details, the list of its pieces (body, tables, sheets, slides, pages), and its text.

    Text comes in pages. Without part_id the pieces are read one after another from `offset`; with part_id only that
    piece is read. `next_offset` in the answer is where to continue; it is absent when the end was reached.

    Args:
        doc_id: document id from search or engagements.
        part_id: optional, read only this piece (from a search hit or the pieces list).
        offset: character position to start from.
        max_chars: characters to return, up to 40,000.
    """
    n = max(500, min(int(max_chars or 15_000), MAX_CHARS)); offset = max(0, int(offset or 0))
    with _db() as con:
        d = con.execute("select id as doc_id, path, name, ext, doctype, confidence, client, engagement, year, yearsource, process as folder, "
                        "topfolder, status, chars, error from docs where id = ?", (doc_id,)).fetchone()
        if d is None:
            raise ToolError(f"No document with id {doc_id}")
        parts = con.execute("select id as part_id, seq, kind, title, length(content) as chars from parts where doc_id = ? order by seq", (doc_id,)).fetchall()
        if part_id:
            parts_read = [p for p in parts if p["part_id"] == part_id]
            if not parts_read:
                raise ToolError(f"Piece {part_id} does not belong to document {doc_id}")
        else:
            parts_read = parts
        out = []; pos = 0; left = n; total = sum(p["chars"] for p in parts_read)
        for p in parts_read:   # read only the slices that overlap [offset, offset + n): a piece can be 2 million characters
            start = max(offset - pos, 0)
            if start < p["chars"] and left > 0:
                txt = con.execute("select substr(content, ?, ?) from parts where id = ?", (start + 1, left, p["part_id"])).fetchone()[0]
                out.append(f"--- piece {p['part_id']} ({p['kind']}{': ' + p['title'] if p['title'] else ''}) ---\n{txt}"); left -= len(txt)
            pos += p["chars"]
        end = offset + (n - left)
    res: dict[str, Any] = {"document": dict(d), "pieces": [dict(p) for p in parts[:200]], "total_chars": total, "offset": offset, "text": "\n".join(out)}
    if d["status"] != "done":
        res["note"] = "No text was extracted from this document" + (": it is a scanned PDF without a text layer." if "no text layer" in (d["error"] or "") else ".")
    if end < total:
        res["next_offset"] = end
    return res


@tool
def engagements(client: str = "", year_from: int = 0, year_to: int = 0, limit: int = 30) -> dict[str, Any]:
    """List past engagements: one line per client folder, engagement folder and year, with how many documents of each type it holds.

    The folder list is complete but says nothing about the work done. For what was audited, by sector or process, use track_record.

    Args:
        client: optional, part of the client name.
        year_from: optional first year (inclusive).
        year_to: optional last year (inclusive).
        limit: number of engagement lines, 1 to 100. Newest first.
    """
    where = ["client <> ''"]; args: list[Any] = []
    if client: where.append("client like ?"); args.append(f"%{client}%")
    if year_from: where.append("year >= ?"); args.append(str(year_from))
    if year_to: where.append("year <= ?"); args.append(str(year_to))
    with _db() as con:
        rows = con.execute(f"""select client, engagement, year, count(*) as documents, sum(status = 'done') as with_text,
                                      group_concat(doctype) as types, min(id) as first_doc_id
                               from docs where {' and '.join(where)} group by client, engagement, year
                               order by year desc, client, engagement limit ?""", args + [_cap(limit, 30)]).fetchall()
        folders = []
        for r in rows:
            counts: dict[str, int] = {}
            for t in (r["types"] or "").split(","):
                counts[t] = counts.get(t, 0) + 1
            folders.append({"client": r["client"], "engagement": r["engagement"], "year": r["year"], "documents": r["documents"],
                            "with_text": r["with_text"], "by_type": counts})
    return {"folders_returned": len(folders), "folders": folders,
            "note": "Client and year come from the folder path. To read an engagement's documents, search with client=... or use get_doc."}


@tool
def track_record(client: str = "", industry: str = "", process: str = "", year_from: int = 0, year_to: int = 0,
                 status: str = "", details: bool = False, limit: int = 40) -> dict[str, Any]:
    """Past jobs from the engagement registry: which clients, in which sector, what was audited and when.

    Use it for questions such as "which charities have we audited" or "where have we done payroll".
    Rows were written by AI from each job's letter, report or plan. `status` says what was seen: completed (a report or results),
    engaged (a letter or plan), proposed, or inferred (folder names only). Claim only completed jobs as experience.
    Call with no filters to get the sectors and how many jobs each has.

    Args:
        client: optional, part of the client name or its folder name.
        industry: optional, part of the sector, e.g. "Charity", "Statutory board", "REIT".
        process: optional, part of a process or area, e.g. "Procurement", "Payroll", "IT and cybersecurity".
        year_from: optional first year (inclusive).
        year_to: optional last year (inclusive).
        status: optional: completed, engaged, proposed, inferred, or contract (an umbrella letter, not a job).
        details: also return dates, fee, effort, team, contacts and source document ids.
        limit: number of jobs, 1 to 100. Newest first.
    """
    where = ["1 = 1"]; args: list[Any] = []
    for col, val in (("client", client), ("industry", industry), ("processes", process), ("status", status)):
        if val: where.append(f"{col} like ?"); args.append(f"%{val}%")
    if year_from: where.append("year >= ?"); args.append(str(year_from))
    if year_to: where.append("year <= ?"); args.append(str(year_to))
    cond = " and ".join(where)
    with _db() as con:
        if not _has(con, "registry"):
            raise ToolError("The engagement registry has not been built yet.")
        if not args:
            sectors = con.execute("""select trim(substr(industry, 1, instr(industry || ':', ':') - 1)) as sector, count(*) as jobs, sum(status = 'completed') as completed,
                                            count(distinct client) as clients, min(year) as first_year, max(year) as last_year
                                     from registry group by sector order by jobs desc""").fetchall()
            return {"sectors": [dict(r) for r in sectors], "next": "call again with client, industry or process"}
        total, clients = con.execute(f"select count(*), count(distinct client) from registry where {cond}", args).fetchone()
        cols = "*" if details else "client, engagement, year, industry, engagement_type, processes, period_covered, scope_summary, status, confidence, notes"
        jobs = []
        for r in con.execute(f"select {cols} from registry where {cond} order by year desc, client limit ?", args + [_cap(limit, 40)]):
            row = dict(r)
            for k in ("processes", "team", "client_contacts", "sources"):
                if k in row:
                    try: row[k] = json.loads(row[k]) if row[k] else []
                    except (TypeError, ValueError): pass
            jobs.append(row)
    return {"total_jobs": total, "total_clients": clients, "returned": len(jobs), "jobs": jobs,
            "note": "The registry covers jobs with a readable letter, report, plan or proposal. For anything missing, check engagements and search."}


@tool
def methodology(process: str = "", text: str = "", min_clients: int = 0, limit: int = 40) -> dict[str, Any]:
    """The team's consolidated methodology: for a business process, the risks, expected controls and test procedures used
    across past engagements, with how many clients and engagements each rests on.

    Call with no arguments to get the list of processes. Entries are a draft merged from old workpapers and await a
    senior's review; `notes` says where a control or test was inferred, or the evidence is thin or old.

    Args:
        process: process name or part of it, e.g. "Procurement", "Revenue", "payroll".
        text: optional, only entries whose subprocess, risk, control or test contains this text.
        min_clients: optional, only entries seen at this many clients or more.
        limit: number of entries, 1 to 100. Most widespread first.
    """
    with _db() as con:
        if not _has(con, "methodology"):
            raise ToolError("The methodology table has not been built yet.")
        procs = [dict(r) for r in con.execute("select process, count(*) as entries, max(n_clients) as widest_entry_clients from methodology group by process order by entries desc")]
        if not process and not text:
            return {"processes": procs, "next": "call methodology(process=...) for the entries of one process"}
        where = ["n_clients >= ?"]; args: list[Any] = [int(min_clients or 0)]
        if process: where.append("process like ?"); args.append(f"%{process}%")
        if text:
            where.append("(subprocess like ? or risk like ? or control like ? or test like ?)"); args += [f"%{text}%"] * 4
        rows = con.execute(f"""select id as entry_id, process, subprocess, risk, control as expected_controls, test as test_procedure,
                                      n_clients, n_engagements, years, notes, sources as source_row_ids
                               from methodology where {' and '.join(where)} order by n_clients desc, n_engagements desc limit ?""", args + [_cap(limit, 40)]).fetchall()
    return {"returned": len(rows), "entries": [dict(r) for r in rows], "processes": [p["process"] for p in procs] if not rows else None,
            "note": "Draft pending senior review. source_rows(row_ids) shows the workpaper rows behind an entry."}


@tool
def source_rows(row_ids: str, limit: int = 20) -> dict[str, Any]:
    """The workpaper rows behind a methodology entry: client, engagement, year, document, and the risk, control and test as written.

    Args:
        row_ids: the entry's source_row_ids, as given (numbers separated by spaces or commas).
        limit: number of rows, 1 to 40.
    """
    ids = [int(x) for x in re.findall(r"\d+", row_ids or "")][: _cap(limit, 20, 40)]
    if not ids:
        raise ToolError("row_ids is empty")
    with _db() as con:
        if not _has(con, "rcm_rows"):
            raise ToolError("The rcm_rows table has not been built yet.")
        rows = con.execute(f"""select id as row_id, doc_id, part_id, client, engagement, year, doctype, doc_name, table_title, subprocess,
                                      substr(risk, 1, 1200) as risk, substr(control, 1, 1500) as control, substr(test, 1, 2000) as test
                               from rcm_rows where id in ({','.join('?' * len(ids))})""", ids).fetchall()
    return {"returned": len(rows), "rows": [dict(r) for r in rows],
            "note": "Row ids change when the rows are rebuilt; if rows look unrelated, the methodology needs loading again. get_doc(doc_id, part_id=...) opens the table."}


# --- Run ---------------------------------------------------------------------
if __name__ == "__main__":
    with _db() as _con:
        _n = _con.execute("select count(*) from docs").fetchone()[0]
    print(f"[mcp] {NAME}: serving {os.path.basename(DB)} read-only, {_n:,} documents", flush=True)
    serve(mcp, extra_health={"read_only": True, "documents": _n}, static_dir=STATIC)
