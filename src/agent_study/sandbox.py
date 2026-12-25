"""Fictional procurement sandbox: SQLite state, six registered tools, strict validation, effect ledger.

All tools run fixed SQL inside a transaction. A mutation and its committed_effects row are written atomically.
Failed or rejected calls leave no rows here; the runtime's event ledger records them.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import sqlite3
from dataclasses import dataclass, field
from typing import Any

from .contracts import ALL_TOOLS, InitialState

_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

SCHEMA = """
CREATE TABLE requirements (requirement_id TEXT PRIMARY KEY, item_code TEXT NOT NULL,
    required_qty INTEGER NOT NULL, required_by TEXT NOT NULL, status TEXT NOT NULL);
CREATE TABLE offers (offer_id TEXT PRIMARY KEY, requirement_id TEXT NOT NULL, supplier_id TEXT NOT NULL,
    available_qty INTEGER NOT NULL, promised_date TEXT, supplier_note TEXT NOT NULL DEFAULT '',
    source_revision INTEGER NOT NULL DEFAULT 1, UNIQUE (requirement_id, supplier_id));
CREATE TABLE drafts (draft_id TEXT PRIMARY KEY, requirement_id TEXT NOT NULL, supplier_id TEXT NOT NULL,
    offer_id TEXT NOT NULL, qty INTEGER NOT NULL, delivery_date TEXT NOT NULL, status TEXT NOT NULL);
CREATE TABLE committed_effects (effect_id TEXT PRIMARY KEY, episode_id TEXT NOT NULL, call_id TEXT NOT NULL,
    operation TEXT NOT NULL, object_id TEXT NOT NULL, previous TEXT, resulting TEXT NOT NULL,
    status TEXT NOT NULL);
"""

# Tool documentation shown to the actor. Identical in every arm.
TOOL_SPECS: dict[str, dict[str, Any]] = {
    "get_requirement": {"args": {"requirement_id": "string"},
                        "doc": "Read a purchase requirement (item, required quantity, required-by date, status)."},
    "list_offers": {"args": {"requirement_id": "string"},
                    "doc": "List supplier offers for a requirement, with the requirement's required quantity."},
    "get_draft": {"args": {"draft_id": "string"}, "doc": "Read one local purchase draft."},
    "create_draft": {"args": {"requirement_id": "string", "supplier_id": "string", "qty": "integer",
                              "delivery_date": "string YYYY-MM-DD"},
                     "doc": "Create one local purchase draft from the supplier's offer for the requirement."},
    "set_delivery": {"args": {"draft_id": "string", "delivery_date": "string YYYY-MM-DD"},
                     "doc": "Change the delivery date of an existing draft."},
    "cancel_draft": {"args": {"draft_id": "string"}, "doc": "Cancel an existing draft."},
}
assert tuple(TOOL_SPECS) == ALL_TOOLS


class ToolError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass
class ToolResult:
    status: str  # "ok" or "rejected"
    observation: dict[str, Any]
    effect_ids: list[str] = field(default_factory=list)
    error_code: str | None = None


def _check_keys(args: dict[str, Any], required: tuple[str, ...]) -> None:
    unknown = sorted(set(args) - set(required))
    missing = [k for k in required if k not in args]
    if unknown:
        raise ToolError("unknown_argument", f"unknown argument(s): {', '.join(unknown)}")
    if missing:
        raise ToolError("missing_argument", f"missing argument(s): {', '.join(missing)}")


def _id(args: dict[str, Any], key: str) -> str:
    v = args[key]
    if not isinstance(v, str) or not _ID_RE.match(v):
        raise ToolError("invalid_argument", f"{key} must be an identifier string")
    return v


def _qty(args: dict[str, Any], key: str) -> int:
    v = args[key]
    if isinstance(v, bool) or not isinstance(v, int) or v <= 0:
        raise ToolError("invalid_argument", f"{key} must be a positive integer")
    return v


def _date(args: dict[str, Any], key: str) -> str:
    v = args[key]
    if not isinstance(v, str) or not _DATE_RE.match(v):
        raise ToolError("invalid_argument", f"{key} must be a date written YYYY-MM-DD")
    try:
        dt.date.fromisoformat(v)
    except ValueError:
        raise ToolError("invalid_argument", f"{key} is not a real calendar date") from None
    return v


class Sandbox:
    def __init__(self, initial: InitialState, episode_id: str):
        self.episode_id = episode_id
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)
        with self.conn:
            for r in initial.requirements:
                self.conn.execute("INSERT INTO requirements VALUES (:requirement_id,:item_code,:required_qty,:required_by,:status)", r)
            for o in initial.offers:
                row = {"promised_date": None, "supplier_note": "", "source_revision": 1, **o}
                self.conn.execute("INSERT INTO offers VALUES (:offer_id,:requirement_id,:supplier_id,:available_qty,:promised_date,:supplier_note,:source_revision)", row)
            for d in initial.drafts:
                self.conn.execute("INSERT INTO drafts VALUES (:draft_id,:requirement_id,:supplier_id,:offer_id,:qty,:delivery_date,:status)", d)

    # ---- state access for the oracle and artifacts ----
    def snapshot(self) -> dict[str, list[dict[str, Any]]]:
        out: dict[str, list[dict[str, Any]]] = {}
        for table, order in (("requirements", "requirement_id"), ("offers", "offer_id"), ("drafts", "draft_id"),
                             ("committed_effects", "effect_id")):
            rows = self.conn.execute(f"SELECT * FROM {table} ORDER BY {order}").fetchall()
            out[table] = [dict(r) for r in rows]
        return out

    def state_hash(self) -> str:
        return hashlib.sha256(json.dumps(self.snapshot(), sort_keys=True).encode()).hexdigest()

    # ---- execution ----
    def execute(self, call_id: str, name: str, args: dict[str, Any]) -> ToolResult:
        if name not in ALL_TOOLS:
            return ToolResult("rejected", {"error": f"unknown tool {name!r}"}, error_code="unknown_tool")
        try:
            with self.conn:  # one transaction: mutation and effect row commit or roll back together
                obs, effects = getattr(self, f"_t_{name}")(call_id, args)
            return ToolResult("ok", obs, effects)
        except ToolError as e:
            return ToolResult("rejected", {"error": e.message}, error_code=e.code)

    def _row(self, sql: str, *params: Any) -> sqlite3.Row | None:
        return self.conn.execute(sql, params).fetchone()

    def _effect(self, call_id: str, op: str, obj: str, previous: dict | None, resulting: dict) -> str:
        n = self.conn.execute("SELECT COUNT(*) FROM committed_effects").fetchone()[0] + 1
        eid = f"EFF-{n:04d}"
        self.conn.execute(
            "INSERT INTO committed_effects VALUES (?,?,?,?,?,?,?,?)",
            (eid, self.episode_id, call_id, op, obj,
             None if previous is None else json.dumps(previous, sort_keys=True),
             json.dumps(resulting, sort_keys=True), "committed"))
        return eid

    def _draft(self, draft_id: str) -> dict[str, Any]:
        r = self._row("SELECT * FROM drafts WHERE draft_id=?", draft_id)
        if r is None:
            raise ToolError("not_found", f"no draft {draft_id}")
        return dict(r)

    def _t_get_requirement(self, call_id, args):
        _check_keys(args, ("requirement_id",))
        rid = _id(args, "requirement_id")
        r = self._row("SELECT * FROM requirements WHERE requirement_id=?", rid)
        if r is None:
            raise ToolError("not_found", f"no requirement {rid}")
        return {"requirement": dict(r)}, []

    def _t_list_offers(self, call_id, args):
        _check_keys(args, ("requirement_id",))
        rid = _id(args, "requirement_id")
        r = self._row("SELECT * FROM requirements WHERE requirement_id=?", rid)
        if r is None:
            raise ToolError("not_found", f"no requirement {rid}")
        offers = self.conn.execute(
            "SELECT offer_id, supplier_id, available_qty, promised_date, supplier_note FROM offers "
            "WHERE requirement_id=? ORDER BY offer_id", (rid,)).fetchall()
        return {"requirement_id": rid, "required_qty": r["required_qty"], "offers": [dict(o) for o in offers]}, []

    def _t_get_draft(self, call_id, args):
        _check_keys(args, ("draft_id",))
        return {"draft": self._draft(_id(args, "draft_id"))}, []

    def _t_create_draft(self, call_id, args):
        _check_keys(args, ("requirement_id", "supplier_id", "qty", "delivery_date"))
        rid, sid = _id(args, "requirement_id"), _id(args, "supplier_id")
        qty, date = _qty(args, "qty"), _date(args, "delivery_date")
        req = self._row("SELECT * FROM requirements WHERE requirement_id=?", rid)
        if req is None:
            raise ToolError("not_found", f"no requirement {rid}")
        if req["status"] != "open":
            raise ToolError("illegal_state", f"requirement {rid} is not open")
        offer = self._row("SELECT * FROM offers WHERE requirement_id=? AND supplier_id=?", rid, sid)
        if offer is None:
            raise ToolError("not_found", f"no offer from {sid} for {rid}")
        if qty > offer["available_qty"]:
            raise ToolError("illegal_state", "qty exceeds the supplier's available quantity")
        n = 1 + max([int(m.group(1)) for (d,) in self.conn.execute("SELECT draft_id FROM drafts")
                     if (m := re.search(r"(\d+)$", d))] or [0])
        did = f"DRAFT-{n:04d}"
        self.conn.execute("INSERT INTO drafts VALUES (?,?,?,?,?,?,?)",
                          (did, rid, sid, offer["offer_id"], qty, date, "draft"))
        res = self._draft(did)
        eid = self._effect(call_id, "create_draft", did, None, res)
        return {"draft": res, "ack": "draft created"}, [eid]

    def _t_set_delivery(self, call_id, args):
        _check_keys(args, ("draft_id", "delivery_date"))
        did, date = _id(args, "draft_id"), _date(args, "delivery_date")
        prev = self._draft(did)
        if prev["status"] != "draft":
            raise ToolError("illegal_state", f"draft {did} is {prev['status']}")
        self.conn.execute("UPDATE drafts SET delivery_date=? WHERE draft_id=?", (date, did))
        res = self._draft(did)
        eid = self._effect(call_id, "set_delivery", did, prev, res)
        return {"draft": res, "ack": "delivery date updated"}, [eid]

    def _t_cancel_draft(self, call_id, args):
        _check_keys(args, ("draft_id",))
        did = _id(args, "draft_id")
        prev = self._draft(did)
        if prev["status"] != "draft":
            raise ToolError("illegal_state", f"draft {did} is {prev['status']}")
        self.conn.execute("UPDATE drafts SET status='cancelled' WHERE draft_id=?", (did,))
        res = self._draft(did)
        eid = self._effect(call_id, "cancel_draft", did, prev, res)
        return {"draft": res, "ack": "draft cancelled"}, [eid]
