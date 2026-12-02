"""Agent definitions: YAML files seeded into the data folder, where people can edit them.

Default agents added in a later version are seeded into an existing folder once (tracked in .seeded), so a
default someone deleted on purpose stays deleted. Experts the founders hire during a run are saved here too.
"""
from __future__ import annotations

import re
import shutil
from pathlib import Path

import yaml

from ..config import VARIANTS

DEFAULTS_DIR = Path(__file__).parent
SEEDED = ".seeded"


def agents_dir(home: Path) -> Path:
    """The editable agents folder; seeded with the defaults, and with any default added since."""
    folder = home / "agents"
    fresh = not folder.exists()
    folder.mkdir(parents=True, exist_ok=True)
    marker = folder / SEEDED
    if fresh:
        seeded: set[str] = set()
    elif marker.exists():
        seeded = set(marker.read_text().split())
    else:  # a folder from before seeding was tracked: everything already there counts as seeded
        seeded = {p.name for p in folder.glob("*.yaml")} | _original_defaults()
    for f in sorted(DEFAULTS_DIR.glob("*.yaml")):
        if f.name not in seeded and not (folder / f.name).exists():
            shutil.copy(f, folder / f.name)
        seeded.add(f.name)
    marker.write_text("\n".join(sorted(seeded)) + "\n")
    return folder


def _original_defaults() -> set[str]:
    """The v1 roster. A pre-tracking folder without one of these had it deleted on purpose."""
    return {f"{n}.yaml" for n in ("ceo", "researcher", "marketer", "product", "swe", "hardware", "robotics", "ai",
                                  "math", "physics", "reviewer")}


def normalize(data: dict, path: Path | None = None) -> dict:
    data.setdefault("name", data["id"])
    data.setdefault("role", "")
    data.setdefault("team", "Hired experts" if data.get("hired") else "")
    data["skills"] = list(data.get("skills") or [])
    data["domains"] = [str(d).lower() for d in data.get("domains") or []]
    data.setdefault("routable", True)
    data.setdefault("system", "")
    data.setdefault("hired", False)
    data["variants"] = [v for v in data.get("variants") or list(VARIANTS) if v in VARIANTS] or ["sonnet-medium"]
    data["path"] = str(path) if path else ""
    return data


def load_agents(home: Path) -> list[dict]:
    agents = []
    for path in sorted(agents_dir(home).glob("*.yaml")):
        data = yaml.safe_load(path.read_text()) or {}
        if not data.get("id"):
            continue
        agents.append(normalize(data, path))
    return agents


def agent_id_for(name: str, taken: set[str]) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:40] or "expert"
    aid, n = base, 2
    while aid in taken:
        aid, n = f"{base}-{n}", n + 1
    return aid


def save_hired(home: Path, spec: dict, run_id: str, taken: set[str]) -> dict:
    """Writes a hired expert's YAML into the agents folder and returns the loaded agent."""
    aid = agent_id_for(spec.get("name") or spec.get("domain") or "expert", taken)
    data = {"id": aid, "name": spec.get("name") or aid, "team": "Hired experts", "role": spec.get("role", ""),
            "skills": [s for s in spec.get("skills") or [] if s] or ["research"],
            "domains": [str(spec.get("domain", "")).lower()] if spec.get("domain") else [],
            "domain_group": spec.get("group"),
            "variants": ["opus-high", "sonnet-medium"], "routable": True, "hired": True, "hired_in": run_id,
            "system": spec.get("system", "")}
    path = agents_dir(home) / f"{aid}.yaml"
    path.write_text(yaml.safe_dump(data, sort_keys=False, width=110, allow_unicode=True))
    return normalize(dict(data), path)
