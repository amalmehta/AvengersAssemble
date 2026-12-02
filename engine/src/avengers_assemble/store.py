"""SQLite storage for runs, tasks and the rewards the bandits learn from."""
from __future__ import annotations

import json
import sqlite3
import threading
import time
import uuid
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    id TEXT PRIMARY KEY, goal TEXT NOT NULL, status TEXT NOT NULL,
    created_at REAL NOT NULL, spent_usd REAL NOT NULL DEFAULT 0, mock INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS tasks (
    id TEXT PRIMARY KEY, run_id TEXT NOT NULL REFERENCES runs(id), seq INTEGER NOT NULL,
    round INTEGER NOT NULL DEFAULT 1, title TEXT NOT NULL, description TEXT NOT NULL,
    kind TEXT NOT NULL, depends_on TEXT NOT NULL DEFAULT '[]', status TEXT NOT NULL DEFAULT 'pending',
    agent TEXT, variant TEXT, summary TEXT, output_path TEXT,
    judge_score REAL, judge_rationale TEXT, user_rating INTEGER, cost_usd REAL NOT NULL DEFAULT 0,
    routing TEXT
);
CREATE INDEX IF NOT EXISTS tasks_run ON tasks(run_id, seq);
-- The run's knowledge graph: facts agents record, and how they relate.
CREATE TABLE IF NOT EXISTS facts (
    id TEXT PRIMARY KEY, run_id TEXT NOT NULL, task_id TEXT, agent TEXT, type TEXT NOT NULL,
    subject TEXT NOT NULL, claim TEXT NOT NULL, source TEXT, created_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS fact_links (
    run_id TEXT NOT NULL, src TEXT NOT NULL, dst TEXT NOT NULL, relation TEXT NOT NULL
);
-- The team graph: who critiqued, consulted, handed off to or hired whom, and what was said.
CREATE TABLE IF NOT EXISTS interactions (
    id TEXT PRIMARY KEY, run_id TEXT NOT NULL, task_id TEXT, type TEXT NOT NULL,
    src TEXT NOT NULL, dst TEXT NOT NULL, text TEXT, reply TEXT, score_before REAL, score_after REAL,
    created_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS facts_run ON facts(run_id);
CREATE INDEX IF NOT EXISTS interactions_run ON interactions(run_id);
"""
NEW_TASK_COLUMNS = {"routing": "TEXT", "domain": "TEXT", "revisions": "INTEGER NOT NULL DEFAULT 0",
                    "spawned_by": "TEXT"}

TASK_FIELDS = ["id", "run_id", "seq", "round", "title", "description", "kind", "depends_on", "status",
               "agent", "variant", "summary", "output_path", "judge_score", "judge_rationale",
               "user_rating", "cost_usd", "routing", "domain", "revisions", "spawned_by"]


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:10]}"


def _locked(method):
    """One connection is shared by the run's worker threads; serialize every use of it."""
    def wrapper(self, *args, **kwargs):
        with self.lock:
            return method(self, *args, **kwargs)
    wrapper.__name__, wrapper.__doc__ = method.__name__, method.__doc__
    return wrapper


class Store:
    def __init__(self, path: Path):
        self.lock = threading.RLock()
        self.db = sqlite3.connect(str(path), isolation_level=None, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.executescript(SCHEMA)
        columns = {r["name"] for r in self.db.execute("PRAGMA table_info(tasks)")}
        for name, decl in NEW_TASK_COLUMNS.items():  # databases from earlier versions
            if name not in columns:
                self.db.execute(f"ALTER TABLE tasks ADD COLUMN {name} {decl}")

    # Runs
    @_locked
    def create_run(self, goal: str, mock: bool) -> str:
        run_id = time.strftime("r_%Y%m%d_%H%M%S_") + uuid.uuid4().hex[:4]
        self.db.execute("INSERT INTO runs (id, goal, status, created_at, mock) VALUES (?,?,?,?,?)",
                        (run_id, goal, "running", time.time(), int(mock)))
        return run_id

    @_locked
    def update_run(self, run_id: str, **fields) -> None:
        sets = ", ".join(f"{k}=?" for k in fields)
        self.db.execute(f"UPDATE runs SET {sets} WHERE id=?", (*fields.values(), run_id))

    @_locked
    def runs(self) -> list[dict]:
        rows = self.db.execute(
            "SELECT r.*, (SELECT COUNT(*) FROM tasks t WHERE t.run_id=r.id) AS task_count "
            "FROM runs r ORDER BY created_at DESC").fetchall()
        return [_run_dict(r) for r in rows]

    @_locked
    def run(self, run_id: str) -> dict | None:
        row = self.db.execute(
            "SELECT r.*, (SELECT COUNT(*) FROM tasks t WHERE t.run_id=r.id) AS task_count "
            "FROM runs r WHERE id=?", (run_id,)).fetchone()
        return _run_dict(row) if row else None

    # Tasks
    @_locked
    def add_task(self, run_id: str, round_: int, title: str, description: str, kind: str,
                 depends_on: list[str], domain: str | None = None, spawned_by: str | None = None) -> dict:
        seq = self.db.execute("SELECT COALESCE(MAX(seq),0)+1 FROM tasks WHERE run_id=?", (run_id,)).fetchone()[0]
        task_id = new_id("t")
        self.db.execute(
            "INSERT INTO tasks (id, run_id, seq, round, title, description, kind, depends_on, domain, spawned_by) "
            "VALUES (?,?,?,?,?,?,?,?,?,?)",
            (task_id, run_id, seq, round_, title, description, kind, json.dumps(depends_on), domain or None,
             spawned_by))
        return self.task(task_id)

    @_locked
    def update_task(self, task_id: str, **fields) -> None:
        sets = ", ".join(f"{k}=?" for k in fields)
        self.db.execute(f"UPDATE tasks SET {sets} WHERE id=?", (*fields.values(), task_id))

    @_locked
    def task(self, task_id: str) -> dict | None:
        row = self.db.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
        return _task_dict(row) if row else None

    @_locked
    def tasks(self, run_id: str) -> list[dict]:
        return [_task_dict(r) for r in self.db.execute("SELECT * FROM tasks WHERE run_id=? ORDER BY seq", (run_id,))]

    @_locked
    def scored_tasks(self) -> list[dict]:
        """Every finished task with a reward signal: the bandits' training data."""
        rows = self.db.execute(
            "SELECT * FROM tasks WHERE agent IS NOT NULL AND (judge_score IS NOT NULL OR user_rating IS NOT NULL)")
        return [_task_dict(r) for r in rows]


    # Knowledge graph
    @_locked
    def add_fact(self, run_id: str, task_id: str | None, agent: str | None, type_: str, subject: str, claim: str,
                 source: str | None) -> dict:
        fact_id = new_id("f")
        self.db.execute("INSERT INTO facts (id, run_id, task_id, agent, type, subject, claim, source, created_at) "
                        "VALUES (?,?,?,?,?,?,?,?,?)",
                        (fact_id, run_id, task_id, agent, type_, subject, claim, source or None, time.time()))
        return {"id": fact_id, "run_id": run_id, "task_id": task_id, "agent": agent, "type": type_,
                "subject": subject, "claim": claim, "source": source or None}

    @_locked
    def link_facts(self, run_id: str, src: str, dst: str, relation: str) -> None:
        self.db.execute("INSERT INTO fact_links (run_id, src, dst, relation) VALUES (?,?,?,?)",
                        (run_id, src, dst, relation))

    @_locked
    def facts(self, run_id: str) -> list[dict]:
        return [dict(r) for r in self.db.execute(
            "SELECT id, run_id, task_id, agent, type, subject, claim, source FROM facts WHERE run_id=? "
            "ORDER BY created_at", (run_id,))]

    @_locked
    def fact_links(self, run_id: str) -> list[dict]:
        return [dict(r) for r in self.db.execute(
            "SELECT src, dst, relation FROM fact_links WHERE run_id=?", (run_id,))]

    # Team graph
    @_locked
    def add_interaction(self, run_id: str, task_id: str | None, type_: str, src: str, dst: str,
                        text: str = "", reply: str = "", score_before: float | None = None) -> dict:
        iid = new_id("i")
        self.db.execute("INSERT INTO interactions (id, run_id, task_id, type, src, dst, text, reply, score_before, "
                        "created_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
                        (iid, run_id, task_id, type_, src, dst, text, reply, score_before, time.time()))
        return {"id": iid, "task_id": task_id, "type": type_, "src": src, "dst": dst, "text": text, "reply": reply,
                "score_before": score_before, "score_after": None}

    @_locked
    def update_interaction(self, iid: str, **fields) -> None:
        sets = ", ".join(f"{k}=?" for k in fields)
        self.db.execute(f"UPDATE interactions SET {sets} WHERE id=?", (*fields.values(), iid))

    @_locked
    def interactions(self, run_id: str) -> list[dict]:
        return [dict(r) for r in self.db.execute(
            "SELECT id, task_id, type, src, dst, text, reply, score_before, score_after FROM interactions "
            "WHERE run_id=? ORDER BY created_at", (run_id,))]


def _run_dict(row: sqlite3.Row) -> dict:
    d = dict(row)
    d["mock"] = bool(d["mock"])
    return d


def _task_dict(row: sqlite3.Row) -> dict:
    d = {k: row[k] for k in TASK_FIELDS}
    d["depends_on"] = json.loads(d["depends_on"] or "[]")
    d["routing"] = json.loads(d["routing"]) if d["routing"] else None  # {samples, similar} at dispatch
    return d
