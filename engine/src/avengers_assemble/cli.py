"""The `avengers-assemble` command line. The Mac app drives the engine through these commands."""
from __future__ import annotations

import argparse
import json
import signal
import sys
from pathlib import Path

from .agents import agents_dir, load_agents
from .bandit import Bandits
from .config import DOMAINS, KIND_IDS, KINDS, db_path, home, load_settings
from .orchestrator import Canceled, Orchestrator
from .providers import make_provider
from .store import Store

ICONS = {"run_started": "▶", "plan": "🗺", "task_assigned": "→", "tool_call": "  ·", "agent_text": "  …",
         "task_finished": "✓", "task_scored": "  ★", "run_finished": "■", "error": "✗", "critique": "  ✎",
         "consult": "  ⇄", "fact": "  ◆", "task_revised": "  ↻", "agent_hired": "＋"}


def pretty(event: dict) -> str | None:
    t = event["type"]
    icon = ICONS.get(t, " ")
    if t == "run_started":
        return f"{icon} Run {event['run_id']}{' (offline mock)' if event['mock'] else ''}: {event['goal']}"
    if t == "plan" and event.get("spawned_by"):
        return "\n".join(f"  + added task {x['seq']}: [{x['kind']}] {x['title']}" for x in event["tasks"])
    if t == "plan":
        return f"{icon} Round {event['round']} plan:\n" + "\n".join(
            f"   {x['seq']:>2}. [{x['kind']}] {x['title']}" for x in event["tasks"])
    if t == "task_assigned":
        domain = f" in {event['domain']}" if event.get("domain") else ""
        return f"{icon} {event['agent']} ({event['variant']}) takes a {event['kind']} task{domain}"
    if t == "critique":
        where = "the plan" if event["stage"] == "plan" else f"{event['to']}'s work"
        return f"{icon} {event['from']} critiques {where}: {event['verdict'][:110]}"
    if t == "consult":
        return f"{icon} {event['from']} asks {event['to']}: {event['question'][:100]}"
    if t == "fact":
        f = event["fact"]
        rel = "; ".join(f"{l['relation']} {l['dst']}" for l in event.get("links") or [])
        return f"{icon} {f['type']} {f['id']}: {f['subject']}" + (f" ({rel})" if rel else "")
    if t == "task_revised":
        return f"{icon} revision {event['revision']}: {event['score_before']:.2f} → {event['score_after']:.2f}"
    if t == "agent_hired":
        a = event["agent"]
        return f"{icon} Hired {a['name']} for {event['domain']}"
    if t in ("tool_call",):
        return f"{icon} {event['summary']}"
    if t == "agent_text":
        return f"{icon} {event['text'][:120]}"
    if t == "task_finished":
        return f"{icon} {event['status']}: {event['summary'][:160]}  (${event['cost_usd']:.3f})"
    if t == "task_scored":
        return f"{icon} judge {event['score']:.2f}: {event['rationale'][:120]}"
    if t == "run_finished":
        return f"{icon} {event['status']} · spent ${event['spent_usd']:.3f} · report: {event['report_path']}"
    if t == "error":
        return f"{icon} {event['message']}"
    return None


def out(data) -> None:
    print(json.dumps(data, indent=None), flush=True)


def cmd_run(args) -> int:
    settings = load_settings()
    if args.mock:
        settings["mock"] = True
    if args.max_cost is not None:
        settings["max_cost_usd"] = args.max_cost
    if args.max_tasks is not None:
        settings["max_tasks"] = args.max_tasks
    if args.parallel is not None:
        settings["max_parallel_tasks"] = max(1, args.parallel)

    def emit(event: dict) -> None:
        if args.json:
            out(event)
        else:
            line = pretty(event)
            if line:
                print(line, flush=True)

    orch = Orchestrator(make_provider(settings["mock"]), emit, settings=settings)

    def stop(signum, frame):
        orch.canceled = True
        raise Canceled()

    signal.signal(signal.SIGTERM, stop)
    inputs = [Path(p).expanduser().resolve() for p in args.input or []]
    missing = [str(p) for p in inputs if not p.is_file()]
    if missing:
        print(f"Input file not found: {', '.join(missing)}", file=sys.stderr)
        return 2
    orch.run(args.goal, inputs)
    return 0


def cmd_runs(args) -> int:
    runs = Store(db_path(home())).runs()
    if args.json:
        out(runs)
    else:
        for r in runs:
            print(f"{r['id']}  {r['status']:<8} ${r['spent_usd']:.3f}  {r['task_count']:>2} tasks  {r['goal'][:70]}")
    return 0


def cmd_show(args) -> int:
    store = Store(db_path(home()))
    run = store.run(args.run_id)
    if not run:
        print(f"No run {args.run_id}", file=sys.stderr)
        return 1
    run_dir = home() / "runs" / run["id"]
    report = run_dir / "report.md"
    run["report"] = report.read_text() if report.exists() else None
    run["workspace"] = str(run_dir / "workspace")
    tasks = store.tasks(run["id"])
    graph = {"facts": store.facts(run["id"]), "links": store.fact_links(run["id"]),
             "interactions": store.interactions(run["id"])}
    if args.json:
        out({"run": run, "tasks": tasks, **graph})
    else:
        print(f"{run['goal']}  [{run['status']}, ${run['spent_usd']:.3f}]")
        for t in tasks:
            score = "" if t["judge_score"] is None else f"{t['judge_score']:.2f}"
            print(f" {t['seq']:>2}. [{t['kind']}] {t['title']}  — {t['agent']}/{t['variant']}  {t['status']} {score}")
        if graph["interactions"]:
            print("\nTeam graph:")
            for i in graph["interactions"]:
                print(f"  {i['src']} —{i['type']}→ {i['dst']}")
        if graph["facts"]:
            print(f"\nKnowledge graph: {len(graph['facts'])} facts, {len(graph['links'])} links")
        if run["report"]:
            print("\n" + run["report"])
    return 0


def cmd_rate(args) -> int:
    store = Store(db_path(home()))
    if not store.task(args.task_id):
        print(f"No task {args.task_id}", file=sys.stderr)
        return 1
    rating = {"up": 1, "down": 0, "clear": None}[args.rating]
    store.update_task(args.task_id, user_rating=rating)
    if args.json:
        out({"ok": True, "task_id": args.task_id, "rating": rating})
    else:
        print(f"Rated {args.task_id}: {args.rating}")
    return 0


def cmd_agents(args) -> int:
    agents = load_agents(home())
    if args.json:
        out([{k: a.get(k) for k in ("id", "name", "role", "team", "skills", "domains", "domain_group", "variants",
                                     "routable", "hired", "path")} for a in agents])
    else:
        print(f"Agents folder: {agents_dir(home())}")
        for a in agents:
            dom = f" [{', '.join(a['domains'])}]" if a["domains"] else ""
            print(f" {a.get('team') or '':<16} {a['name']:<36} {', '.join(a['skills']):<28}{dom}")
    return 0


def cmd_bandit(args) -> int:
    s = load_settings()
    b = Bandits(load_agents(home())).fit(Store(db_path(home())).scored_tasks(),
                                          s["user_rating_weight"], s["cost_penalty_per_usd"])
    snap = b.snapshot(KIND_IDS)
    if args.json:
        out(snap)
    else:
        agents = sorted({r["agent"] for r in snap["routing"]})
        print("Routing posterior means (rows: kinds, cols: agents)")
        print(" " * 10 + "".join(f"{a[:9]:>10}" for a in agents))
        for kind in snap["kinds"]:
            cells = {r["agent"]: r for r in snap["routing"] if r["kind"] == kind}
            print(f"{kind:<10}" + "".join(f"{cells[a]['mean']:>10.2f}" for a in agents))
    return 0


def cmd_domains(args) -> int:
    known = {d["id"]: dict(d) for d in DOMAINS}
    for a in load_agents(home()):
        for d in a["domains"]:
            known.setdefault(d, {"id": d, "name": d.title(), "group": a.get("domain_group") or "other"})
    if args.json:
        out(list(known.values()))
    else:
        for d in known.values():
            print(f"{d['name']:<20} {d['group']}")
    return 0


def cmd_kinds(args) -> int:
    if args.json:
        out(KINDS)
    else:
        for k in KINDS:
            print(f"{k['name']:<10} {k['family']}")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="avengers-assemble", description="Avengers Assemble: a company of agents routed by bandits.")
    sub = p.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("run", help="Run a goal with the whole team")
    r.add_argument("goal")
    r.add_argument("--input", action="append", help="A file to give the team (repeatable)")
    r.add_argument("--mock", action="store_true", help="Use the offline mock instead of the Claude API")
    r.add_argument("--max-cost", type=float, help="Budget cap in US dollars for this run")
    r.add_argument("--max-tasks", type=int, help="Cap on tasks executed in this run")
    r.add_argument("--parallel", type=int, help="How many independent tasks may run at once (1 = one at a time)")
    r.set_defaults(fn=cmd_run)

    for name, fn, help_ in [("runs", cmd_runs, "List runs"), ("agents", cmd_agents, "List agents"),
                            ("bandit", cmd_bandit, "Show what the bandits have learned"),
                            ("kinds", cmd_kinds, "List task kinds"),
                            ("domains", cmd_domains, "List domains the team covers")]:
        sp = sub.add_parser(name, help=help_)
        sp.set_defaults(fn=fn)
    s = sub.add_parser("show", help="Show one run")
    s.add_argument("run_id")
    s.set_defaults(fn=cmd_show)
    rt = sub.add_parser("rate", help="Rate a task's result: up, down or clear")
    rt.add_argument("task_id")
    rt.add_argument("rating", choices=["up", "down", "clear"])
    rt.set_defaults(fn=cmd_rate)

    for sp in sub.choices.values():
        sp.add_argument("--json", action="store_true", help="Machine-readable output")
    args = p.parse_args(argv)
    try:
        return args.fn(args)
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())
