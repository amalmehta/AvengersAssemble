"""Paths, settings, task kinds, model variants and prices."""
from __future__ import annotations

import json
import os
import shutil
from dataclasses import dataclass
from pathlib import Path

DEFAULT_SETTINGS = {
    "mock": False,
    "max_cost_usd": 5.0,
    "max_tasks": 60,
    "user_rating_weight": 3.0,
    "cost_penalty_per_usd": 0.2,
    "max_agent_steps": 10,
    "max_parallel_tasks": 3,
    "text_weight": 0.5,  # 0 = route on task kind only; 1 = on task wording only
    # Feedback loops between agents
    "founder_review": True,      # the CTO and Chief Scientist critique the CEO's plan before work starts
    "hire_experts": True,        # founders hire a domain expert when a task's domain has none on the team
    "revise_below": 0.8,         # a deliverable scored under this gets a peer critique and a revision
    "max_revisions": 2,          # critique → revise rounds per task
    "max_consults": 3,           # ask_colleague calls per task
    "max_spawned": 2,            # follow-up tasks one agent may add to the task graph
}

# Task kinds, grouped into families. The app colours each family with one hue range.
KINDS = [
    {"id": "strategy", "name": "Strategy", "family": "business"},
    {"id": "marketing", "name": "Marketing", "family": "business"},
    {"id": "product", "name": "Product", "family": "business"},
    {"id": "operations", "name": "Operations", "family": "operations"},
    {"id": "design", "name": "Design", "family": "design"},
    {"id": "software", "name": "Software", "family": "engineering"},
    {"id": "hardware", "name": "Hardware", "family": "engineering"},
    {"id": "robotics", "name": "Robotics", "family": "engineering"},
    {"id": "research", "name": "Research", "family": "science"},
    {"id": "ai", "name": "AI", "family": "science"},
    {"id": "math", "name": "Math", "family": "science"},
    {"id": "physics", "name": "Physics", "family": "science"},
]
KIND_IDS = [k["id"] for k in KINDS]

# Fields a task can belong to, beyond its kind. Domain experts carry them in `domains`; the founders hire an
# expert for a domain nobody covers. Groups are colour families in the app (hired domains pick one too).
DOMAIN_GROUPS = ["life", "physical", "formal"]
DOMAINS = [
    {"id": "neuroscience", "name": "Neuroscience", "group": "life"},
    {"id": "biology", "name": "Biology", "group": "life"},
    {"id": "medicine", "name": "Medicine", "group": "life"},
    {"id": "physics", "name": "Physics", "group": "physical"},
    {"id": "chemistry", "name": "Chemistry", "group": "physical"},
    {"id": "materials", "name": "Materials", "group": "physical"},
    {"id": "energy", "name": "Energy", "group": "physical"},
    {"id": "mathematics", "name": "Mathematics", "group": "formal"},
    {"id": "ai", "name": "AI", "group": "formal"},
]


@dataclass(frozen=True)
class Variant:
    id: str
    model: str
    effort: str | None  # None = model does not take an effort setting
    input_per_mtok: float
    output_per_mtok: float
    web_search_tool: str


VARIANTS = {
    "opus-high": Variant("opus-high", "claude-opus-5-5", "high", 4.0, 20.0, "web_search_20260209"),
    "sonnet-medium": Variant("sonnet-medium", "claude-sonnet-5-5", "medium", 2.0, 10.0, "web_search_20260209"),
    "haiku": Variant("haiku", "claude-haiku-4-5", None, 1.0, 5.0, "web_search_20250305"),
}
WEB_SEARCH_USD = 0.01  # $10 per 1,000 searches

# Fixed models for the two roles that are not bandit-routed.
PLANNER_VARIANT = "opus-high"
JUDGE_VARIANT = "sonnet-medium"


APP_NAME = "Avengers Assemble"
LEGACY_APP_NAME = "Suite of Agents"  # the data folder's name before the rename
DB_NAME = "avengers_assemble.db"
LEGACY_DB_NAME = "suite.db"  # the database's name before the rename


def home() -> Path:
    env = os.environ.get("AVENGERS_HOME")
    path = Path(env) if env else migrate_legacy_home(Path.home() / "Library" / "Application Support")
    path.mkdir(parents=True, exist_ok=True)
    return path


def migrate_legacy_home(support: Path) -> Path:
    """Moves the data folder from its old name the first time; the Mac app does the same.
    The Python environment inside is deleted, since it holds absolute paths. If both exist, nothing moves."""
    current, legacy = support / APP_NAME, support / LEGACY_APP_NAME
    if not current.exists() and legacy.is_dir():
        try:
            legacy.rename(current)
            shutil.rmtree(current / "venv", ignore_errors=True)
        except OSError:
            return legacy if not current.exists() else current
    return current


def db_path(data: Path) -> Path:
    """The run database in a data folder, renamed from its old name the first time.
    SQLite's side files move first, so the database is never left without them. If both exist, nothing moves."""
    current, legacy = data / DB_NAME, data / LEGACY_DB_NAME
    if not current.exists() and legacy.exists():
        try:
            for suffix in ("-wal", "-shm", "-journal", ""):
                side = data / (LEGACY_DB_NAME + suffix)
                if side.exists():
                    side.rename(data / (DB_NAME + suffix))
        except OSError:
            return legacy if not current.exists() else current
    return current


def load_settings() -> dict:
    settings = dict(DEFAULT_SETTINGS)
    path = home() / "settings.json"
    if path.exists():
        try:
            settings.update({k: v for k, v in json.loads(path.read_text()).items() if k in DEFAULT_SETTINGS})
        except (json.JSONDecodeError, OSError):
            pass
    return settings
