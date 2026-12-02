"""The run's shared knowledge graph: facts agents record (decisions, numbers, assumptions, findings, risks)
and the links between them (supports, contradicts, refines, depends_on).

It is how agents build on each other's specifics instead of re-deriving them: each task's prompt starts with
the facts most relevant to it, agents search it with query_facts, and contradictions go back to the founders.
"""
from __future__ import annotations

from .similarity import Similarity
from .store import Store
from .tools import FACT_RELATIONS, FACT_TYPES, ToolError

MAX_CLAIM = 600


def fact_text(f: dict) -> str:
    return f"{f['subject']} {f['claim']}"


class Knowledge:
    def __init__(self, store: Store, run_id: str):
        self.store, self.run_id = store, run_id

    def record(self, task_id: str | None, agent: str, args: dict) -> tuple[dict, list[dict]]:
        """Stores a fact and its links. Returns the fact and the links that were made."""
        type_ = args.get("type", "finding")
        if type_ not in FACT_TYPES:
            raise ToolError(f"type must be one of {', '.join(FACT_TYPES)}")
        subject, claim = str(args.get("subject", "")).strip()[:80], str(args.get("claim", "")).strip()[:MAX_CLAIM]
        if not subject or not claim:
            raise ToolError("subject and claim are required")
        known = {f["id"] for f in self.store.facts(self.run_id)}
        fact = self.store.add_fact(self.run_id, task_id, agent, type_, subject, claim, args.get("source"))
        links = []
        for link in args.get("links") or []:
            dst, rel = link.get("fact_id"), link.get("relation")
            if dst in known and rel in FACT_RELATIONS:
                self.store.link_facts(self.run_id, fact["id"], dst, rel)
                links.append({"src": fact["id"], "dst": dst, "relation": rel})
        return fact, links

    def search(self, text: str, n: int = 8, floor: float = 0.05) -> list[dict]:
        facts = self.store.facts(self.run_id)
        if not facts:
            return []
        sim = Similarity([fact_text(f) for f in facts] + [text])
        q = sim.vector(text)
        scored = sorted(((Similarity.cosine(q, sim.vector(fact_text(f))), f) for f in facts), key=lambda x: -x[0])
        return [f for s, f in scored if s >= floor][:n]

    def contradictions(self) -> list[tuple[dict, dict]]:
        facts = {f["id"]: f for f in self.store.facts(self.run_id)}
        return [(facts[l["src"]], facts[l["dst"]]) for l in self.store.fact_links(self.run_id)
                if l["relation"] == "contradicts" and l["src"] in facts and l["dst"] in facts]

    def format(self, facts: list[dict]) -> str:
        if not facts:
            return "(none yet)"
        links = self.store.fact_links(self.run_id)
        lines = []
        for f in facts:
            rel = [f"{l['relation']} {l['dst']}" for l in links if l["src"] == f["id"]]
            src = f" [source: {f['source']}]" if f.get("source") else ""
            lines.append(f"- {f['id']} ({f['type']}, {f['agent']}) {f['subject']}: {f['claim']}{src}"
                         + (f" — {'; '.join(rel)}" if rel else ""))
        return "\n".join(lines)
