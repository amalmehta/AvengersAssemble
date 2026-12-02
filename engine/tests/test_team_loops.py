"""The 30-person team and the feedback loops between agents: founders' plan review, hiring, peer critique →
revision, consulting a colleague, agents adding tasks, and the shared knowledge graph."""
import json
import random
import sqlite3
from collections import Counter

import pytest
import yaml

from avengers_assemble.agents import DEFAULTS_DIR, agents_dir, load_agents
from avengers_assemble.bandit import Bandits
from avengers_assemble.cli import main
from avengers_assemble.config import DEFAULT_SETTINGS
from avengers_assemble.orchestrator import Orchestrator, _append_user_text
from avengers_assemble.providers import MockProvider
from avengers_assemble.store import Store

GOAL = "Launch a company selling a home robot that folds laundry"


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("AVENGERS_HOME", str(tmp_path))
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    return tmp_path


def run(home, goal=GOAL, provider=None, **settings):
    events = []
    orch = Orchestrator(provider or MockProvider(seed=2), events.append, avengers_home=home, rng=random.Random(2),
                        settings={**DEFAULT_SETTINGS, "max_parallel_tasks": 1, **settings})
    run_id = orch.run(goal)
    return orch, run_id, events


def of(events, type_):
    return [e for e in events if e["type"] == type_]


# --- the roster ------------------------------------------------------------------------

def test_roster_is_a_small_company_of_world_class_experts(home):
    agents = load_agents(home)
    routable = [a for a in agents if a["routable"]]
    assert 25 <= len(routable) <= 50
    assert {"Founders", "Go-to-market", "Design", "Engineering", "Research", "Domain experts", "Operations"} \
        <= {a["team"] for a in agents}
    assert {"ceo", "cto", "chief-scientist", "electrical", "robotics", "swe", "neuroscientist", "physics",
            "operator", "product-designer"} <= {a["id"] for a in agents}
    assert all("world-class" in a["system"] for a in agents)
    experts = [a for a in agents if a["team"] == "Domain experts"]
    assert len(experts) >= 6 and all(a["domains"] for a in experts)


def test_new_defaults_are_seeded_into_an_existing_folder_once(home):
    folder = home / "agents"
    folder.mkdir()
    for name in ("ceo", "swe", "reviewer"):  # a v1 folder where the person deleted the other v1 agents
        (folder / f"{name}.yaml").write_text((DEFAULTS_DIR / f"{name}.yaml").read_text())
    agents_dir(home)
    names = {p.stem for p in folder.glob("*.yaml")}
    assert {"cto", "neuroscientist", "electrical"} <= names  # added since v1: seeded
    assert "marketer" not in names  # a v1 agent the person deleted stays deleted
    (folder / "cto.yaml").unlink()
    agents_dir(home)
    assert not (folder / "cto.yaml").exists()  # and so does a new one, once seeded


# --- domain-aware routing -------------------------------------------------------------

def test_domain_expert_leads_in_its_domain_and_steps_back_elsewhere(home):
    b = Bandits(load_agents(home), rng=random.Random(0))
    picks = Counter(b.choose_agent("research", domain="neuroscience")[0] for _ in range(300))
    assert picks.most_common(1)[0][0] == "neuroscientist" and picks["neuroscientist"] > 200
    general = Counter(b.choose_agent("research")[0] for _ in range(300))
    assert general["neuroscientist"] < general["researcher"]
    assert all(b.choose_agent("research", exclude={"researcher"})[0] != "researcher" for _ in range(50))


def test_kind_implies_domain_for_physics(home):
    b = Bandits(load_agents(home), rng=random.Random(1))
    picks = Counter(b.choose_agent("physics")[0] for _ in range(300))
    assert picks.most_common(1)[0][0] == "physics"


# --- the founders ----------------------------------------------------------------------

def test_cofounders_critique_the_plan_before_work_starts(home):
    orch, run_id, events = run(home)
    types = [e["type"] for e in events]
    first_plan = types.index("plan")
    plan_critiques = [e for e in of(events, "critique") if e["stage"] == "plan"]
    assert {e["from"] for e in plan_critiques} == {"cto", "chief-scientist"}
    assert all(types.index("critique") < first_plan for _ in plan_critiques)
    assert any(t["kind"] == "design" for t in of(events, "plan")[0]["tasks"])  # the CEO acted on the critique
    assert {i["type"] for i in orch.store.interactions(run_id)} >= {"plan_critique"}


def test_founder_review_can_be_turned_off(home):
    _, _, events = run(home, founder_review=False)
    assert not [e for e in of(events, "critique") if e["stage"] == "plan"]


def test_founders_hire_an_expert_for_an_uncovered_domain(home):
    orch, run_id, events = run(home, "Start an ocean plastic cleanup robot company")
    hired = of(events, "agent_hired")
    assert len(hired) == 1 and hired[0]["domain"] == "marine biology"
    agent = hired[0]["agent"]
    path = home / "agents" / f"{agent['id']}.yaml"
    data = yaml.safe_load(path.read_text())
    assert data["hired"] and data["domains"] == ["marine biology"] and data["team"] == "Hired experts"
    assert agent["id"] in {a["id"] for a in load_agents(home)}  # stays on the team for later runs
    assert any(i["type"] == "hire" and i["dst"] == agent["id"] for i in orch.store.interactions(run_id))
    _, _, again = run(home, "Start an ocean plastic cleanup robot company")
    assert not of(again, "agent_hired")  # now covered


# --- critique → revise ------------------------------------------------------------------

def test_low_scores_get_a_peer_critique_and_a_revision(home):
    orch, run_id, events = run(home, revise_below=0.99, max_revisions=2)
    revised = of(events, "task_revised")
    assert revised
    task_critiques = [e for e in of(events, "critique") if e["stage"] == "task"]
    assert all(e["from"] != e["to"] for e in task_critiques)  # nobody critiques their own work
    for e in revised:
        assert e["score_after"] > e["score_before"] - 0.25
    tasks = orch.store.tasks(run_id)
    assert max(t["revisions"] for t in tasks) == 2
    assert all(t["revisions"] <= 2 for t in tasks)
    critiques = [i for i in orch.store.interactions(run_id) if i["type"] == "critique"]
    assert critiques and all(i["score_after"] is not None for i in critiques)
    # The revision continues the agent's own conversation and rewrites its deliverable.
    out = next(t for t in tasks if t["revisions"])["output_path"]
    assert "## Revision" in (home / "runs" / run_id / out).read_text()


def test_no_revisions_when_bar_is_zero(home):
    orch, run_id, events = run(home, revise_below=0.0)
    assert not of(events, "task_revised") and all(t["revisions"] == 0 for t in orch.store.tasks(run_id))


# --- consulting, new tasks, the knowledge graph -------------------------------------------

def test_agents_consult_colleagues(home):
    orch, run_id, events = run(home)
    consults = of(events, "consult")
    assert consults and all(e["from"] != e["to"] and e["answer"] for e in consults)
    assert any(i["type"] == "consult" and i["reply"] for i in orch.store.interactions(run_id))


def test_consult_limit(home):
    _, _, events = run(home, max_consults=0)
    assert not of(events, "consult")
    assert any(e["type"] == "tool_call" and e["tool"] == "ask_colleague" for e in events)


def test_agents_add_tasks_to_the_graph_and_they_run_after_their_parent(home):
    orch, run_id, events = run(home)
    tasks = {t["id"]: t for t in orch.store.tasks(run_id)}
    spawned = [t for t in tasks.values() if t["spawned_by"]]
    assert spawned and all(t["depends_on"] == [t["spawned_by"]] and t["status"] == "done" for t in spawned)
    position = {(e["type"], e["task_id"]): i for i, e in enumerate(events) if "task_id" in e}
    for t in spawned:
        assert position[("task_finished", t["spawned_by"])] < position[("task_assigned", t["id"])]


def test_spawn_limit(home):
    orch, run_id, _ = run(home, max_spawned=0)
    assert not [t for t in orch.store.tasks(run_id) if t["spawned_by"]]


def test_knowledge_graph_facts_links_and_contradictions_reach_the_founders(home):
    seen = {}

    class Spy(MockProvider):
        def create(self, variant, system, messages, *, purpose, **kw):
            if purpose == "review":
                seen.setdefault("review", []).append(messages[0]["content"])
            if purpose == "work":
                seen.setdefault("work", []).append(messages[0]["content"])
            return super().create(variant, system, messages, purpose=purpose, **kw)

    orch, run_id, events = run(home, provider=Spy(seed=2))
    facts, links = orch.store.facts(run_id), orch.store.fact_links(run_id)
    assert len(facts) >= 5 and links
    assert any(l["relation"] == "contradicts" for l in links)
    assert any("contradicts" in [l["relation"] for l in e["links"]] for e in of(events, "fact"))
    assert any(f_id in w for w in seen["work"][1:] for f_id in (f["id"] for f in facts))  # later tasks see facts
    assert any("Contradictions agents flagged" in r and "none" not in r.split("graph:")[1][:8] for r in seen["review"])


def test_show_returns_the_run_graph(home, capsys):
    assert main(["run", GOAL, "--mock", "--json"]) == 0
    run_id = json.loads(capsys.readouterr().out.splitlines()[0])["run_id"]
    main(["show", run_id, "--json"])
    shown = json.loads(capsys.readouterr().out)
    assert shown["facts"] and shown["interactions"] and "links" in shown
    assert {"domain", "revisions", "spawned_by"} <= set(shown["tasks"][0])
    main(["domains", "--json"])
    assert {"neuroscience", "physics"} <= {d["id"] for d in json.loads(capsys.readouterr().out)}
    main(["agents", "--json"])
    agents = json.loads(capsys.readouterr().out)
    assert all("team" in a and "domains" in a for a in agents)


# --- plumbing -------------------------------------------------------------------------------

def test_append_user_text_keeps_turns_alternating():
    msgs = [{"role": "user", "content": "go"}, {"role": "assistant", "content": []},
            {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "x", "content": "ok"}]}]
    _append_user_text(msgs, "revise")
    assert len(msgs) == 3 and msgs[-1]["content"][-1] == {"type": "text", "text": "revise"}
    msgs.append({"role": "assistant", "content": []})
    _append_user_text(msgs, "again")
    assert msgs[-1] == {"role": "user", "content": "again"}


def test_old_databases_gain_the_new_columns(tmp_path):
    db = sqlite3.connect(tmp_path / "avengers_assemble.db")
    db.executescript("CREATE TABLE tasks (id TEXT PRIMARY KEY, run_id TEXT, seq INTEGER, round INTEGER, title TEXT, "
                     "description TEXT, kind TEXT, depends_on TEXT, status TEXT, agent TEXT, variant TEXT, "
                     "summary TEXT, output_path TEXT, judge_score REAL, judge_rationale TEXT, user_rating INTEGER, "
                     "cost_usd REAL)")
    db.close()
    store = Store(tmp_path / "avengers_assemble.db")
    cols = {r["name"] for r in store.db.execute("PRAGMA table_info(tasks)")}
    assert {"routing", "domain", "revisions", "spawned_by"} <= cols
