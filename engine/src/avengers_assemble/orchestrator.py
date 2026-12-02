"""Runs one goal: plan → founders' critique → hire → route → work ⇄ (consult, record facts, spawn tasks)
→ judge → peer critique → revise … → learn → review → … → report."""
from __future__ import annotations

import json
import queue
import re
import shutil
import threading
from pathlib import Path
from typing import Callable

from . import inputs as uploads
from .agents import load_agents, save_hired
from .bandit import Bandits
from .config import (DOMAIN_GROUPS, DOMAINS, JUDGE_VARIANT, KIND_IDS, KINDS, PLANNER_VARIANT, VARIANTS,
                     db_path, home, load_settings)
from .knowledge import Knowledge
from .providers import Provider, ProviderError, Reply
from .similarity import Similarity, task_text
from .store import Store
from .tools import TEAM_TOOL_DEFS, TEAM_TOOL_NAMES, TOOL_DEFS, ToolError, Workspace

MAX_ROUNDS = 3
DELIVERABLE_CHARS = 30_000
MAX_HIRES = 3  # per run
COFOUNDERS = ["cto", "chief-scientist"]  # critique the CEO's plan
WORK_TOOLS = TOOL_DEFS + TEAM_TOOL_DEFS

TASK_ITEM = {
    "type": "object", "additionalProperties": False,
    "required": ["title", "description", "kind", "depends_on"],
    "properties": {
        "title": {"type": "string"},
        "description": {"type": "string"},
        "kind": {"type": "string", "enum": KIND_IDS},
        "domain": {"type": "string"},
        "depends_on": {"type": "array", "items": {"type": "integer"}},
    },
}
TASK_ITEM["required"] = [*TASK_ITEM["required"], "domain"]
PLAN_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["tasks"],
               "properties": {"tasks": {"type": "array", "items": TASK_ITEM}}}
REVIEW_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["done", "reason", "tasks"],
                 "properties": {"done": {"type": "boolean"}, "reason": {"type": "string"},
                                "tasks": {"type": "array", "items": TASK_ITEM}}}
JUDGE_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["score", "rationale", "fixes"],
                "properties": {"score": {"type": "number"}, "rationale": {"type": "string"},
                               "fixes": {"type": "array", "items": {"type": "string"}}}}
CRITIQUE_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["verdict", "issues", "asks"],
                   "properties": {"verdict": {"type": "string"},
                                  "issues": {"type": "array", "items": {"type": "string"}},
                                  "asks": {"type": "array", "items": {"type": "string"}}}}
HIRE_SCHEMA = {"type": "object", "additionalProperties": False,
               "required": ["name", "role", "skills", "group", "system"],
               "properties": {"name": {"type": "string"}, "role": {"type": "string"},
                              "skills": {"type": "array", "items": {"type": "string", "enum": KIND_IDS}},
                              "group": {"type": "string", "enum": DOMAIN_GROUPS},
                              "system": {"type": "string"}}}

WORK_RULES = """
You are one expert in a company of AI agents (founders, engineers, designers, researchers, domain experts
and operators) working toward a shared goal. You have tools: web_search (cite URLs), write_file / read_file /
list_files on the shared workspace, and run_python (sandboxed, no network) to check numbers or test code.
You work as a team: ask_colleague puts a specific question to another expert, record_fact / query_facts use
the company's shared knowledge graph, and propose_task adds necessary follow-up work to the plan.

Rules:
- Put your full deliverable in the workspace with write_file at tasks/{slug}.md (code or data can go in
  additional files; mention them in the deliverable).
- Read inputs/ (the founder's uploads) and other agents' tasks/ files when they are relevant. read_file
  shows uploaded images and PDFs as they are, and Word, Excel and PowerPoint files as text.
- Be concrete and specific to this goal: real numbers with units, named parts, vendors, methods and papers.
  State assumptions. Never invent sources or numbers.
- Build on the knowledge graph: reuse recorded decisions and numbers, and say so if you disagree (record a fact
  that `contradicts` it). Record your own key decisions, numbers, assumptions and risks with record_fact.
- Ask a colleague when the task touches another field instead of guessing.
- When finished, reply with a 2–3 sentence summary of what you produced and the key conclusion.
"""


class BudgetExceeded(Exception):
    pass


class Canceled(Exception):
    pass


def slugify(text: str, seq: int) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:48].strip("-")
    return f"{seq:02d}-{slug or 'task'}"


class Orchestrator:
    def __init__(self, provider: Provider, emit: Callable[[dict], None], store: Store | None = None,
                 settings: dict | None = None, avengers_home: Path | None = None, rng=None, skill_priors: bool = True):
        self.home = avengers_home or home()
        self.home.mkdir(parents=True, exist_ok=True)
        self.provider = provider
        self.settings = settings or load_settings()
        self.store = store or Store(db_path(self.home))
        self.agents = {a["id"]: a for a in load_agents(self.home)}
        self.emit_cb = emit
        self.rng = rng
        self.skill_priors = skill_priors
        self.spent = 0.0
        self.tasks_started = 0  # dispatched to a worker; the task cap counts these
        self.tasks_done = 0
        self.canceled = False
        # Guards spend, the store, the counters and the event stream, which worker threads share.
        self.lock = threading.RLock()
        self.run_id = ""
        self.events_file = None
        self.input_digest = "none"
        self.hires = 0
        self.knowledge: Knowledge | None = None

    # --- plumbing -------------------------------------------------------------------
    def emit(self, event: dict) -> None:
        with self.lock:
            if self.events_file:
                self.events_file.write(json.dumps(event) + "\n")
                self.events_file.flush()
            self.emit_cb(event)

    def call(self, variant_id: str, system: str, messages: list[dict], **kw) -> tuple[Reply, float]:
        with self.lock:
            if self.canceled:
                raise Canceled()
            if self.spent >= self.settings["max_cost_usd"]:
                raise BudgetExceeded()
        variant = VARIANTS[variant_id]
        reply = self.provider.create(variant, system, messages, **kw)  # outside the lock: calls run concurrently
        cost = reply.usage.cost(variant)
        with self.lock:
            self.spent += cost
            self.store.update_run(self.run_id, spent_usd=self.spent)
        return reply, cost

    def call_json(self, variant_id: str, system: str, prompt: str, schema: dict, purpose: str,
                  meta: dict) -> tuple[dict, float]:
        reply, cost = self.call(variant_id, system, [{"role": "user", "content": prompt}],
                                purpose=purpose, json_schema=schema, meta=meta)
        if reply.stop_reason == "refusal":
            raise ProviderError(f"The model declined the {purpose} step.")
        text = reply.text
        match = re.search(r"\{.*\}", text, re.S)
        try:
            return json.loads(match.group(0) if match else text), cost
        except json.JSONDecodeError as e:
            raise ProviderError(f"The {purpose} step returned malformed JSON.") from e

    def bandits(self) -> Bandits:
        return Bandits(list(self.agents.values()), rng=self.rng, skill_priors=self.skill_priors,
                       text_weight=float(self.settings.get("text_weight", 0.0))).fit(
            self.store.scored_tasks(), self.settings["user_rating_weight"], self.settings["cost_penalty_per_usd"])

    def budget_event(self) -> None:
        with self.lock:
            self.emit({"type": "budget", "spent_usd": round(self.spent, 4),
                       "max_cost_usd": self.settings["max_cost_usd"], "tasks_done": self.tasks_done,
                       "max_tasks": self.settings["max_tasks"]})

    # --- the run --------------------------------------------------------------------
    def run(self, goal: str, inputs: list[Path] | None = None) -> str:
        mock = self.provider.name == "mock"
        self.run_id = self.store.create_run(goal, mock)
        self.knowledge = Knowledge(self.store, self.run_id)
        run_dir = self.home / "runs" / self.run_id
        ws = Workspace(run_dir / "workspace")
        for src in inputs or []:
            dest = ws.root / "inputs" / src.name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(src, dest)
        self.events_file = open(run_dir / "events.jsonl", "a")
        self.emit({"type": "run_started", "run_id": self.run_id, "goal": goal, "mock": mock,
                   "max_cost_usd": self.settings["max_cost_usd"], "max_tasks": self.settings["max_tasks"]})
        if inputs:
            manifests = uploads.prepare_all(ws.root)
            self.input_digest = uploads.digest(manifests)
            self.emit({"type": "inputs", "files": [
                {k: m.get(k) for k in ("name", "kind", "bytes", "pages", "width", "height", "error")}
                for m in manifests]})
        status = "done"
        try:
            self.plan(goal, ws)
            for round_ in range(1, MAX_ROUNDS + 1):
                self.execute_ready(goal, ws)
                if round_ == MAX_ROUNDS or not self.review(goal, round_ + 1):
                    break
        except BudgetExceeded:
            status = "budget"
        except (Canceled, KeyboardInterrupt):
            status = "canceled"
        except ProviderError as e:
            status = "error"
            self.emit({"type": "error", "message": str(e)})
        with self.lock:
            if status == "canceled":
                self.canceled = True  # workers still in flight stop at their next call and record nothing
            for t in self.store.tasks(self.run_id):
                if t["status"] in ("pending", "running"):
                    self.store.update_task(t["id"], status="skipped")
        report_path = run_dir / "report.md"
        report_path.write_text(self.report(goal, ws, allow_llm=status == "done"))
        self.store.update_run(self.run_id, status=status, spent_usd=self.spent)
        self.budget_event()
        self.emit({"type": "run_finished", "run_id": self.run_id, "status": status,
                   "report_path": str(report_path), "spent_usd": round(self.spent, 4)})
        self.events_file.close()
        return self.run_id

    def routable(self) -> list[dict]:
        return [a for a in self.agents.values() if a.get("routable", True)]

    def team_text(self) -> str:
        lines = []
        for a in self.routable():
            dom = f"; domains: {', '.join(a['domains'])}" if a.get("domains") else ""
            lines.append(f"- {a['name']} [{a.get('team') or 'Team'}]: {a['role']} (skills: {', '.join(a['skills'])}{dom})")
        return "\n".join(lines)

    def domains_covered(self) -> set[str]:
        return {d for a in self.routable() for d in a.get("domains", [])}

    def add_tasks(self, items: list[dict], round_: int, spawned_by: dict | None = None) -> list[dict]:
        existing = {t["seq"]: t["id"] for t in self.store.tasks(self.run_id)}
        added = []
        for item in items:
            if item.get("kind") not in KIND_IDS:
                item["kind"] = "strategy"
            domain = str(item.get("domain") or "").strip().lower()[:40] or None
            deps = [existing[s] for s in item.get("depends_on", []) if s in existing]
            if spawned_by:
                deps = [spawned_by["id"]]
            task = self.store.add_task(self.run_id, round_, item["title"], item["description"], item["kind"], deps,
                                       domain=domain, spawned_by=spawned_by["id"] if spawned_by else None)
            existing[task["seq"]] = task["id"]
            added.append(task)
        event = {"type": "plan", "round": round_, "tasks": added}
        if spawned_by:
            event["spawned_by"] = spawned_by["id"]
        self.emit(event)
        return added

    def plan_prompt(self, goal: str) -> str:
        known = sorted(self.domains_covered() | {d["id"] for d in DOMAINS})
        return (f"Company goal: {goal}\n\nFiles the founder uploaded (agents can open them in full):\n"
                f"{self.input_digest}\n\nYour team:\n{self.team_text()}\n\n"
                f"Task kinds: {', '.join(KIND_IDS)}\nKnown domains: {', '.join(known)}\n\n"
                "Break the goal into 6–12 concrete, specific tasks, numbered 1..N in the order given. Each task needs "
                "a short title, a description of the exact deliverable (with the numbers, decisions or artefacts it "
                "must contain), the kind that best fits it, its domain (the specialist field it needs, e.g. "
                "neuroscience, or \"\" when it is general business or engineering work; name a new domain if the "
                "goal needs expertise nobody on the team has, and the founders will hire for it), and depends_on: "
                "the numbers of earlier tasks whose results it needs. Don't name who does it; routing is decided "
                "separately.")

    def plan(self, goal: str, ws: Workspace) -> None:
        ceo = self.agents["ceo"]
        prompt = self.plan_prompt(goal)
        data, _ = self.call_json(PLANNER_VARIANT, ceo["system"], prompt, PLAN_SCHEMA, "plan",
                                 {"goal": goal, "inputs": self.input_digest})
        tasks = data.get("tasks", [])[:12]
        if self.settings.get("founder_review", True) and tasks:
            tasks = self.founders_review(goal, prompt, tasks) or tasks
        self.hire_for([t.get("domain") for t in tasks], goal)
        self.add_tasks(tasks, 1)

    def founders_review(self, goal: str, prompt: str, draft: list[dict]) -> list[dict] | None:
        """The co-founders critique the CEO's draft plan, then the CEO revises it once."""
        ceo = self.agents["ceo"]
        plan_text = "\n".join(f"{i}. [{t.get('kind')}{'/' + t['domain'] if t.get('domain') else ''}] "
                              f"{t.get('title')}: {t.get('description')} (after {t.get('depends_on') or 'none'})"
                              for i, t in enumerate(draft, 1))
        critiques = []
        for fid in COFOUNDERS:
            founder = self.agents.get(fid)
            if not founder:
                continue
            ask = (f"Company goal: {goal}\n\nThe CEO's draft plan:\n{plan_text}\n\nAs {founder['name']}, critique "
                   "this plan from your side of the company. What is missing, wrong, vague or mis-sequenced? Which "
                   "tasks need to be more specific, and how? Which domain expertise does it need? Give a one-line "
                   "verdict, the issues, and concrete asks for the CEO.")
            try:
                data, _ = self.call_json(JUDGE_VARIANT, founder["system"], ask, CRITIQUE_SCHEMA, "critique",
                                         {"stage": "plan", "critic": fid, "goal": goal})
            except ProviderError:
                continue
            c = {"verdict": str(data.get("verdict", "")), "issues": [str(x) for x in data.get("issues") or []],
                 "asks": [str(x) for x in data.get("asks") or []]}
            text = _critique_text(c)
            self.store.add_interaction(self.run_id, None, "plan_critique", fid, "ceo", text)
            self.emit({"type": "critique", "stage": "plan", "task_id": None, "from": fid, "to": "ceo", **c})
            critiques.append(f"From {founder['name']}:\n{text}")
        if not critiques:
            return None
        revise = (f"{prompt}\n\nYour draft plan:\n{plan_text}\n\nYour co-founders' critiques:\n\n"
                  + "\n\n".join(critiques) + "\n\nRevise the plan: address every critique you agree with, make each "
                  "task more specific, and return the full revised plan in the same format.")
        data, _ = self.call_json(PLANNER_VARIANT, ceo["system"], revise, PLAN_SCHEMA, "plan",
                                 {"goal": goal, "inputs": self.input_digest, "revision": True})
        return data.get("tasks", [])[:12] or None

    def hire_for(self, domains: list[str | None], goal: str) -> None:
        """Hire a domain expert for every domain in the plan that nobody on the team covers."""
        if not self.settings.get("hire_experts", True):
            return
        ceo = self.agents["ceo"]
        needed = []
        for d in domains:
            d = str(d or "").strip().lower()[:40]
            if d and d not in self.domains_covered() and d not in needed:
                needed.append(d)
        for domain in needed:
            if self.hires >= MAX_HIRES:
                return
            prompt = (f"Company goal: {goal}\n\nThe plan needs {domain} expertise and nobody on the team has it. "
                      "Write the job spec of the world-class domain expert you would hire: a job title as a person "
                      "would say it (e.g. \"Marine Biologist\"), a one-line role, their skills (task kinds they do, "
                      f"primary first; from {', '.join(KIND_IDS)}), the field group (life, physical or formal "
                      "sciences), and their system prompt in the second person (\"You are a world-class …\"), "
                      "describing the depth, methods and standards they bring.")
            try:
                spec, _ = self.call_json(PLANNER_VARIANT, ceo["system"], prompt, HIRE_SCHEMA, "hire",
                                         {"domain": domain, "goal": goal})
            except ProviderError:
                continue
            spec["skills"] = [s for s in spec.get("skills") or [] if s in KIND_IDS] or ["research"]
            spec["domain"] = domain
            with self.lock:
                agent = save_hired(self.home, spec, self.run_id, set(self.agents))
                self.agents[agent["id"]] = agent
                self.hires += 1
            self.store.add_interaction(self.run_id, None, "hire", "ceo", agent["id"], domain)
            self.emit({"type": "agent_hired", "domain": domain, "by": "ceo",
                       "agent": {k: agent.get(k) for k in ("id", "name", "role", "team", "skills", "domains",
                                                           "domain_group", "variants", "routable", "hired")}})

    def review(self, goal: str, next_round: int) -> bool:
        """CEO looks at the results so far and adds follow-up tasks. Returns True if it added any."""
        ceo = self.agents["ceo"]
        tasks = self.store.tasks(self.run_id)
        room = self.settings["max_tasks"] - len(tasks)
        if room <= 0:
            return False
        lines = "\n".join(f"{t['seq']}. [{t['kind']}] {t['title']} ({t['status']}, score {t['judge_score']}, "
                          f"{t['revisions']} revisions): {t['summary'] or ''}" for t in tasks)
        conflicts = self.knowledge.contradictions() if self.knowledge else []
        open_conflicts = "\n".join(f"- {a['agent']} says \"{a['subject']}: {a['claim']}\" but {b['agent']} said "
                                   f"\"{b['subject']}: {b['claim']}\"" for a, b in conflicts) or "none"
        prompt = (f"Company goal: {goal}\n\nWork so far:\n{lines}\n\nContradictions agents flagged in the knowledge "
                  f"graph:\n{open_conflicts}\n\nIs the goal adequately and specifically covered? If not, add up to "
                  f"{min(5, room)} follow-up tasks (number them from {len(tasks) + 1}; depends_on may reference any "
                  "task number; give each a domain or \"\"). Resolve each contradiction that matters with a task. If "
                  "it is covered, return done=true and no tasks.")
        data, _ = self.call_json(PLANNER_VARIANT, ceo["system"], prompt, REVIEW_SCHEMA, "review",
                                 {"goal": goal, "round": next_round, "contradictions": len(conflicts)})
        new = [] if data.get("done") else data.get("tasks", [])[:min(5, room)]
        if new:
            self.hire_for([t.get("domain") for t in new], goal)
            self.add_tasks(new, next_round)
        return bool(new)

    def execute_ready(self, goal: str, ws: Workspace) -> None:
        """Run every task whose dependencies are finished, up to max_parallel_tasks at a time.

        Routing happens here on the main thread, one task at a time, so bandit decisions stay serialized.
        Tasks dispatched together don't see each other's rewards (batched Thompson sampling).
        """
        limit = max(1, int(self.settings.get("max_parallel_tasks", 1)))
        results: queue.Queue = queue.Queue()
        running: set[str] = set()
        failure: BaseException | None = None
        while True:
            if failure is None:
                tasks = self.store.tasks(self.run_id)
                finished = {t["id"] for t in tasks if t["status"] in ("done", "failed", "skipped")}
                ready = [t for t in tasks if t["status"] == "pending"
                         and all(d in finished for d in t["depends_on"])]
                while ready and len(running) < limit and self.tasks_started < self.settings["max_tasks"]:
                    task = ready.pop(0)
                    agent_id, variant_id = self.dispatch(task)
                    running.add(task["id"])
                    threading.Thread(target=self._worker, args=(results, goal, task, agent_id, variant_id, ws),
                                     name=f"task-{task['seq']}", daemon=True).start()
                if not running:
                    if ready:  # work is left but the task cap is reached
                        raise BudgetExceeded()
                    return
            elif not running:
                raise failure
            try:
                task_id, error = results.get(timeout=0.25)
            except queue.Empty:
                continue
            running.discard(task_id)
            if error is not None and failure is None:
                failure = error  # stop dispatching; let the tasks in flight finish, then raise

    def _worker(self, results: queue.Queue, goal, task, agent_id, variant_id, ws) -> None:
        try:
            self.work(goal, task, agent_id, variant_id, ws)
            results.put((task["id"], None))
        except BaseException as e:  # reported to the scheduler on the main thread
            results.put((task["id"], e))

    def dispatch(self, task: dict) -> tuple[str, str]:
        bandits = self.bandits()
        text = task_text(task)
        agent_id, samples = bandits.choose_agent(task["kind"], text, task.get("domain"))
        variant_id, _ = bandits.choose_variant(agent_id, text)
        routing = {"samples": {k: round(v, 4) for k, v in samples.items()}, "similar": bandits.similar(text)}
        with self.lock:
            self.tasks_started += 1
            self.store.update_task(task["id"], status="running", agent=agent_id, variant=variant_id,
                                   routing=json.dumps(routing))
        self.emit({"type": "task_assigned", "task_id": task["id"], "kind": task["kind"], "domain": task.get("domain"),
                   "agent": agent_id, "variant": variant_id, **routing})
        return agent_id, variant_id

    def colleagues_text(self, exclude: str) -> str:
        return ", ".join(f"{a['name']}" + (f" ({'/'.join(a['domains'])})" if a.get("domains") else "")
                         for a in self.routable() if a["id"] != exclude)

    def work(self, goal: str, task: dict, agent_id: str, variant_id: str, ws: Workspace) -> None:
        agent = self.agents[agent_id]
        slug = slugify(task["title"], task["seq"])
        all_tasks = {t["id"]: t for t in self.store.tasks(self.run_id)}
        deps = "\n".join(f"- {all_tasks[d]['title']}: {all_tasks[d]['summary'] or '(no summary)'} "
                         f"→ {all_tasks[d]['output_path'] or ''}" for d in task["depends_on"]) or "none"
        facts = self.knowledge.format(self.knowledge.search(task_text(task)))
        domain = f" · domain: {task['domain']}" if task.get("domain") else ""
        prompt = (f"Company goal: {goal}\n\nYour task ({task['kind']}{domain}): {task['title']}\n{task['description']}"
                  f"\n\nResults you depend on:\n{deps}\n\nRelevant facts in the knowledge graph:\n{facts}\n\n"
                  f"Colleagues you can ask: {self.colleagues_text(agent_id)}\n\nFiles in the workspace:\n"
                  + ("\n".join(ws.files()) or "(none)"))
        system = agent["system"].strip() + "\n" + WORK_RULES.format(slug=slug)
        meta = {"kind": task["kind"], "title": task["title"], "description": task["description"], "slug": slug,
                "agent": agent_id, "domain": task.get("domain")}
        messages: list[dict] = [{"role": "user", "content": prompt}]
        state = {"cost": 0.0, "consults": 0, "spawned": 0}
        summary, status = self.agent_loop(task, agent_id, variant_id, system, messages, meta, ws, state)

        output = f"tasks/{slug}.md"
        output_path = f"workspace/{output}" if (ws.root / output).exists() else None
        with self.lock:
            if self.canceled:
                raise Canceled()
            self.tasks_done += 1
            self.store.update_task(task["id"], status=status, summary=summary, output_path=output_path,
                                   cost_usd=state["cost"])
        self.emit({"type": "task_finished", "task_id": task["id"], "status": status, "summary": summary,
                   "output_path": output_path, "cost_usd": round(state["cost"], 4)})
        if status == "done":
            score, fixes = self.judge(goal, task, agent, variant_id, summary, ws, output)
            self.improve(goal, task, agent, variant_id, system, messages, meta, ws, state, output, score, fixes)
        self.budget_event()

    def agent_loop(self, task, agent_id, variant_id, system, messages, meta, ws, state) -> tuple[str, str]:
        """The tool loop: runs until the agent replies without tool calls, or the step limit."""
        summary, status = "", "done"
        try:
            for _ in range(self.settings["max_agent_steps"]):
                reply, c = self.call(variant_id, system, messages, purpose="work", tools=WORK_TOOLS, meta=meta)
                state["cost"] += c
                messages.append({"role": "assistant", "content": reply.content})
                for b in reply.content:
                    if b.get("type") == "server_tool_use":
                        self.emit({"type": "tool_call", "task_id": task["id"], "tool": b.get("name", "web_search"),
                                   "summary": f"web search: {(b.get('input') or {}).get('query', '')}"[:120]})
                if reply.stop_reason == "refusal":
                    return "The model declined this task.", "failed"
                if reply.stop_reason == "pause_turn":  # server-side web search paused a long turn; resume it
                    continue
                uses = [b for b in reply.content if b.get("type") == "tool_use"]
                if not uses:
                    return reply.text, "done"
                if reply.text:
                    self.emit({"type": "agent_text", "task_id": task["id"], "text": reply.text[:300]})
                results = []
                for use in uses:
                    args = use.get("input") or {}
                    self.emit({"type": "tool_call", "task_id": task["id"], "tool": use["name"],
                               "summary": _tool_summary(use["name"], args)})
                    try:
                        if use["name"] in TEAM_TOOL_NAMES:
                            out, err = self.team_tool(task, agent_id, use["name"], args, state), False
                        else:
                            out, err = ws.run(use["name"], args), False
                    except (ToolError, KeyError, OSError) as e:
                        out, err = f"Error: {e}", True
                    results.append({"type": "tool_result", "tool_use_id": use["id"], "content": out, "is_error": err})
                messages.append({"role": "user", "content": results})
            summary = summary or "Stopped at the step limit."
        except ProviderError as e:
            summary, status = f"Failed: {e}", "failed"
        return summary, status

    # --- the team: colleagues, the knowledge graph, new tasks ----------------------------
    def team_tool(self, task: dict, agent_id: str, name: str, args: dict, state: dict) -> str:
        if name == "ask_colleague":
            return self.consult(task, agent_id, args, state)
        if name == "record_fact":
            with self.lock:
                fact, links = self.knowledge.record(task["id"], agent_id, args)
            self.emit({"type": "fact", "task_id": task["id"], "fact": fact, "links": links})
            return f"Recorded {fact['id']}." + (f" Linked: {', '.join(l['relation'] + ' ' + l['dst'] for l in links)}."
                                               if links else "")
        if name == "query_facts":
            return self.knowledge.format(self.knowledge.search(str(args.get("query", "")), n=12))
        if name == "propose_task":
            with self.lock:
                if state["spawned"] >= int(self.settings.get("max_spawned", 2)):
                    raise ToolError("You have proposed as many follow-up tasks as one task may.")
                if len(self.store.tasks(self.run_id)) >= self.settings["max_tasks"]:
                    raise ToolError("The run is at its task cap; put this in your deliverable as a next step.")
                item = {"title": str(args.get("title", ""))[:120], "description":
                        f"{args.get('description', '')}\n\nWhy (from {self.agents[agent_id]['name']}): "
                        f"{args.get('reason', '')}", "kind": args.get("kind"), "domain": args.get("domain")}
                if not item["title"]:
                    raise ToolError("title is required")
                state["spawned"] += 1
                added = self.add_tasks([item], task["round"], spawned_by=task)
            return f"Added task {added[0]['seq']}: {added[0]['title']}. It starts when your task is finished."
        raise ToolError(f"Unknown tool {name}")

    def pick_colleague(self, task: dict, asker: str, expertise: str, question: str) -> str:
        """The colleague best suited to a question: the agents whose profile matches the expertise asked for,
        then a Thompson draw among them on this task's kind and the question's wording."""
        others = [a for a in self.routable() if a["id"] != asker]
        profiles = [f"{a['name']} {a['role']} {' '.join(a['skills'])} {' '.join(a.get('domains', []))} "
                    f"{a.get('team', '')}" for a in others]
        sim = Similarity(profiles + [expertise])
        q = sim.vector(f"{expertise} {expertise} {question}")
        scored = sorted(((Similarity.cosine(q, sim.vector(p)), a["id"]) for a, p in zip(others, profiles)), reverse=True)
        shortlist = {aid for cos, aid in scored[:4] if cos > 0} or {a["id"] for a in others}
        domain = expertise.strip().lower() if expertise.strip().lower() in self.domains_covered() else None
        with self.lock:
            bandits = self.bandits()
            pick, _ = bandits.choose_agent(task["kind"], question, domain,
                                           exclude={a["id"] for a in others if a["id"] not in shortlist} | {asker})
        return pick

    def consult(self, task: dict, asker: str, args: dict, state: dict) -> str:
        if state["consults"] >= int(self.settings.get("max_consults", 3)):
            raise ToolError("You have used every consultation for this task; decide with what you have.")
        question, expertise = str(args.get("question", "")).strip(), str(args.get("expertise", "")).strip()
        if not question:
            raise ToolError("question is required")
        state["consults"] += 1
        who = self.pick_colleague(task, asker, expertise, question)
        colleague, me = self.agents[who], self.agents[asker]
        with self.lock:
            variant, _ = self.bandits().choose_variant(who, question)
        facts = self.knowledge.format(self.knowledge.search(question, n=5))
        prompt = (f"{me['name']} ({me['role']}) is working on \"{task['title']}\" and asks you, as the team's "
                  f"{colleague['name']}:\n\n{question}\n\nRelevant facts in the knowledge graph:\n{facts}\n\n"
                  "Answer specifically and concisely (under 300 words): numbers with units, named parts, methods or "
                  "papers, and your confidence. If it is outside your expertise, say so and say who would know.")
        reply, cost = self.call(variant, colleague["system"], [{"role": "user", "content": prompt}],
                                purpose="consult", meta={"from": asker, "to": who, "question": question,
                                                         "kind": task["kind"]})
        state["cost"] += cost
        answer = reply.text if reply.stop_reason != "refusal" else "(declined to answer)"
        self.store.add_interaction(self.run_id, task["id"], "consult", asker, who, question, answer)
        self.emit({"type": "consult", "task_id": task["id"], "from": asker, "to": who, "variant": variant,
                   "question": question, "answer": answer[:2000]})
        return f"Answer from {colleague['name']} ({colleague['role']}):\n{answer}"

    # --- judging, critique and revision ---------------------------------------------------
    def judge(self, goal, task, agent, variant_id, summary, ws: Workspace, output: str,
              revision: int = 0) -> tuple[float, list[str]]:
        reviewer = self.agents.get("reviewer", {"system": "You are a fair reviewer."})
        path = ws.root / output
        deliverable = path.read_text(errors="replace")[:DELIVERABLE_CHARS] if path.exists() else "(no deliverable file)"
        prompt = (f"Company goal: {goal}\n\nTask ({task['kind']}): {task['title']}\n{task['description']}\n\n"
                  f"Agent's summary: {summary}\n\nDeliverable:\n<<<\n{deliverable}\n>>>\n\n"
                  "Score from 0.0 (useless) to 1.0 (excellent, would act on it as-is), give a one-sentence rationale, "
                  "and list the specific fixes that would raise the score (empty if none).")
        meta = {"kind": task["kind"], "skills": agent["skills"], "variant": variant_id, "agent": agent["id"],
                "text": task_text(task), "domain": task.get("domain"), "domains": agent.get("domains", []),
                "revision": revision}
        data, cost = self.call_json(JUDGE_VARIANT, reviewer["system"], prompt, JUDGE_SCHEMA, "judge", meta)
        score = min(1.0, max(0.0, float(data.get("score", 0))))
        fixes = [str(f) for f in data.get("fixes") or []][:8]
        with self.lock:
            if self.canceled:
                raise Canceled()
            current = self.store.task(task["id"])
            self.store.update_task(task["id"], judge_score=score, judge_rationale=data.get("rationale", ""),
                                   cost_usd=(current["cost_usd"] or 0) + cost)
        self.emit({"type": "task_scored", "task_id": task["id"], "score": round(score, 3),
                   "rationale": data.get("rationale", ""), "fixes": fixes, "revision": revision})
        return score, fixes

    def improve(self, goal, task, agent, variant_id, system, messages, meta, ws, state, output, score, fixes):
        """Critique → revise loop: while the score is under the bar, a peer expert (routed by the bandit, never
        the author) critiques the deliverable and the author revises it in the same conversation."""
        bar, rounds = float(self.settings.get("revise_below", 0.8)), int(self.settings.get("max_revisions", 2))
        stored = state["cost"]  # agent-side cost already on the task row (judge costs are added by judge())
        for revision in range(1, rounds + 1):
            if score >= bar:
                return
            path = ws.root / output
            deliverable = path.read_text(errors="replace")[:DELIVERABLE_CHARS] if path.exists() else "(none)"
            with self.lock:
                critic_id, _ = self.bandits().choose_agent(task["kind"], task_text(task), task.get("domain"),
                                                           exclude={agent["id"]})
                critic_variant, _ = self.bandits().choose_variant(critic_id, task_text(task))
            critic = self.agents[critic_id]
            ask = (f"Company goal: {goal}\n\nA colleague, {agent['name']}, delivered this for the task "
                   f"\"{task['title']}\" ({task['description']}). The reviewer scored it {score:.2f}.\nReviewer's "
                   "fixes:\n" + ("\n".join(f"- {f}" for f in fixes) or "- (none listed)") +
                   f"\n\nDeliverable:\n<<<\n{deliverable}\n>>>\n\nAs the team's {critic['name']}, critique it from "
                   "your expertise: what is wrong, vague, missing or unsupported? Ask for specifics: exact numbers, "
                   "parts, methods, sources, decisions. One-line verdict, the issues, and concrete asks.")
            data, cost = self.call_json(critic_variant, critic["system"], ask, CRITIQUE_SCHEMA, "critique",
                                        {"stage": "task", "critic": critic_id, "kind": task["kind"]})
            state["cost"] += cost
            c = {"verdict": str(data.get("verdict", "")), "issues": [str(x) for x in data.get("issues") or []],
                 "asks": [str(x) for x in data.get("asks") or []]}
            text = _critique_text(c)
            inter = self.store.add_interaction(self.run_id, task["id"], "critique", critic_id, agent["id"], text,
                                               score_before=score)
            self.emit({"type": "critique", "stage": "task", "task_id": task["id"], "from": critic_id,
                       "to": agent["id"], "score_before": round(score, 3), **c})
            request = (f"Revision request {revision}: the reviewer scored your deliverable {score:.2f} (the bar is "
                       f"{bar:.2f}).\nReviewer's fixes:\n" + ("\n".join(f"- {f}" for f in fixes) or "- (none)") +
                       f"\n\nCritique from {critic['name']}:\n{text}\n\nRevise tasks/{meta['slug']}.md in place: "
                       "address every point you agree with, make it more specific, and say briefly where you "
                       "disagree. Then reply with an updated 2–3 sentence summary.")
            _append_user_text(messages, request)
            summary, status = self.agent_loop(task, agent["id"], variant_id, system, messages,
                                              {**meta, "revision": revision}, ws, state)
            with self.lock:
                if self.canceled:
                    raise Canceled()
                row_cost = (self.store.task(task["id"])["cost_usd"] or 0) + state["cost"] - stored
                stored = state["cost"]
                self.store.update_task(task["id"], revisions=revision, cost_usd=row_cost,
                                       **({"summary": summary} if status == "done" else {}))
            if status != "done":
                return
            before = score
            score, fixes = self.judge(goal, task, agent, variant_id, summary, ws, output, revision)
            self.store.update_interaction(inter["id"], score_after=score)
            self.emit({"type": "task_revised", "task_id": task["id"], "revision": revision, "by": critic_id,
                       "summary": summary, "score_before": round(before, 3), "score_after": round(score, 3),
                       "cost_usd": round(state["cost"], 4)})

    def report(self, goal: str, ws: Workspace, allow_llm: bool) -> str:
        tasks = self.store.tasks(self.run_id)
        names = {a["id"]: a["name"] for a in self.agents.values()}
        rows = [{"title": t["title"], "agent": names.get(t["agent"], t["agent"]), "judge_score": t["judge_score"],
                 "summary": t["summary"], "output_path": t["output_path"]} for t in tasks if t["status"] == "done"]
        if allow_llm:
            excerpts = []
            for t in tasks:
                if t["output_path"]:
                    text = (ws.root.parent / t["output_path"]).read_text(errors="replace")[:4000]
                    excerpts.append(f"## {t['title']} ({names.get(t['agent'])})\n{text}")
            facts = self.knowledge.format(self.store.facts(self.run_id)[-60:]) if self.knowledge else "(none)"
            prompt = (f"Company goal: {goal}\n\nYour team's deliverables (excerpts):\n\n" + "\n\n".join(excerpts) +
                      f"\n\nThe company's knowledge graph (decisions, numbers, assumptions, findings, risks):\n{facts}"
                      "\n\nWrite the final report in Markdown for the founder: an executive summary, the decisions "
                      "made, the plan, the key numbers, the open risks and unresolved contradictions, and the next "
                      "three actions. Be specific: use the exact numbers and names. Link each section to its "
                      "deliverable file path (e.g. workspace/tasks/01-…md).")
            try:
                reply, _ = self.call(PLANNER_VARIANT, self.agents["ceo"]["system"],
                                     [{"role": "user", "content": prompt}], purpose="report",
                                     meta={"goal": goal, "tasks": rows})
                if reply.text and reply.stop_reason != "refusal":
                    return reply.text + "\n"
            except (BudgetExceeded, Canceled, ProviderError):
                pass
        lines = [f"# {goal}", "", "*Report assembled without the CEO (the run stopped early).*", ""]
        for r in rows:
            lines.append(f"- **{r['title']}** — {r['agent']}, score {r['judge_score']}: {r['summary']} "
                         f"({r['output_path'] or 'no file'})")
        return "\n".join(lines) + "\n"


def _critique_text(c: dict) -> str:
    lines = [c.get("verdict", "")] + [f"- Issue: {x}" for x in c.get("issues", [])] + \
            [f"- Ask: {x}" for x in c.get("asks", [])]
    return "\n".join(l for l in lines if l)


def _append_user_text(messages: list[dict], text: str) -> None:
    """Adds a user turn, or joins the last one if it is already the user's (e.g. tool results at the step limit)."""
    if messages and messages[-1]["role"] == "user":
        last = messages[-1]
        content = last["content"] if isinstance(last["content"], list) else [{"type": "text", "text": last["content"]}]
        last["content"] = [*content, {"type": "text", "text": text}]
    else:
        messages.append({"role": "user", "content": text})


def _tool_summary(name: str, args: dict) -> str:
    if name == "ask_colleague":
        return f"ask {args.get('expertise', 'a colleague')}: {args.get('question', '')}"[:120]
    if name == "record_fact":
        return f"record {args.get('type', 'fact')}: {args.get('subject', '')}"[:120]
    if name == "query_facts":
        return f"search facts: {args.get('query', '')}"[:120]
    if name == "propose_task":
        return f"propose task: {args.get('title', '')}"[:120]
    if name in ("write_file", "read_file"):
        return f"{name.replace('_', ' ')} {args.get('path', '')}"
    if name == "run_python":
        first = (args.get("code") or "").strip().splitlines()[:1]
        return f"run python: {first[0][:80] if first else ''}"
    return name.replace("_", " ")


def kinds() -> list[dict]:
    return KINDS
