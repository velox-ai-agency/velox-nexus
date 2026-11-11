"""Nexus dashboard plugin — backend API routes.

Mounted at /api/plugins/nexus/ by the Hermes dashboard plugin system.

Reads the live state of the migrated EvoNexus roster straight off disk:
profiles, their skills, their cron jobs (routines + heartbeats), the
skill-mapping manifest, and the kanban board. Stdlib only.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

from fastapi import APIRouter
from fastapi.responses import FileResponse

router = APIRouter()

# --------------------------------------------------------------------- paths

def _hermes_home() -> Path:
    """Resolve the active Hermes home (profile-safe)."""
    env = os.environ.get("HERMES_HOME")
    if env:
        return Path(env)
    return Path.home() / ".hermes"


def _project() -> Path:
    """Where the migration lives. Overridable for other installs."""
    env = os.environ.get("NEXUS_PROJECT")
    if env:
        return Path(env)
    return Path.home() / "projects" / "velox-hermes-nexus"


def _profiles_dir() -> Path:
    return _hermes_home() / "profiles"


def _manifest_path() -> Path:
    return _project() / "build" / "manifest.json"


# --------------------------------------------------------------------- helpers

def _read_json(path: Path, default: Any = None) -> Any:
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return default


def _manifest() -> dict:
    return _read_json(_manifest_path(), {}) or {}


def _roster() -> list[str]:
    """The 38 migrated agent profile names, from the manifest when present."""
    man = _manifest()
    if man.get("agents"):
        return sorted(man["agents"])
    # fallback: every profile except the ones we know are not Nexus
    skip = {"default", "pixel", "forge", "atlas"}
    try:
        return sorted(
            d.name
            for d in _profiles_dir().iterdir()
            if d.is_dir() and d.name not in skip and not d.name.startswith(".")
        )
    except Exception:
        return []


def _role(profile: str) -> str:
    """Human role line, preferring profile.yaml's description."""
    p = _profiles_dir() / profile
    desc = ""
    try:
        raw = (p / "profile.yaml").read_text(encoding="utf-8")
        m = re.search(r"^description:\s*(.+?)(?=\n[a-z_]+:|\Z)", raw, re.S | re.M)
        if m:
            desc = re.sub(r"\s+", " ", m.group(1)).strip().strip("\"'")
    except Exception:
        pass
    if not desc:
        try:
            first = (p / "SOUL.md").read_text(encoding="utf-8").split("\n")[0]
            desc = first.lstrip("# ").strip()
        except Exception:
            desc = ""
    return desc


def _skills(profile: str) -> list[str]:
    d = _profiles_dir() / profile / "skills"
    try:
        return sorted(x.name for x in d.iterdir() if (x / "SKILL.md").is_file())
    except Exception:
        return []


def _cron(profile: str) -> list[dict]:
    data = _read_json(_profiles_dir() / profile / "cron" / "jobs.json", {}) or {}
    out = []
    for j in data.get("jobs", []):
        out.append({
            "id": j.get("id"),
            "name": j.get("name"),
            "schedule": j.get("schedule_display") or (j.get("schedule") or {}).get("display"),
            "state": j.get("state") or ("active" if j.get("enabled") else "paused"),
            "enabled": bool(j.get("enabled")),
            "skills": j.get("skills") or ([j["skill"]] if j.get("skill") else []),
            "paused_reason": j.get("paused_reason"),
            "next_run_at": j.get("next_run_at"),
            "last_run_at": j.get("last_run_at"),
            "deliver": j.get("deliver"),
        })
    return out


def _kanban() -> dict:
    """Scan every kanban board's DB (sqlite, read-only) and summarize it."""
    import sqlite3

    root = _hermes_home() / "kanban" / "boards"
    boards: list[dict] = []
    total = 0
    counts: dict[str, int] = {}
    tasks: list[dict] = []

    if not root.is_dir():
        return {"available": False, "boards": [], "tasks": [], "counts": {}, "total": 0}

    for board_dir in sorted(root.iterdir()):
        db = board_dir / "kanban.db"
        if not db.is_file():
            continue
        name = board_dir.name
        meta = _read_json(board_dir / "board.json", {}) or {}
        if meta.get("name"):
            name = meta["name"]
        board_counts: dict[str, int] = {}
        board_total = 0
        try:
            con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
            con.row_factory = sqlite3.Row
            cur = con.cursor()
            cur.execute("SELECT status, COUNT(*) c FROM tasks GROUP BY status")
            for r in cur.fetchall():
                board_counts[r["status"]] = r["c"]
                board_total += r["c"]
                counts[r["status"]] = counts.get(r["status"], 0) + r["c"]
            cur.execute(
                "SELECT id, title, status, assignee, priority, "
                "COALESCE(completed_at, started_at, created_at) AS updated_at "
                "FROM tasks ORDER BY created_at DESC LIMIT 20"
            )
            for r in cur.fetchall():
                row = dict(r)
                row["board"] = board_dir.name
                tasks.append(row)
            con.close()
        except Exception as exc:
            boards.append({"slug": board_dir.name, "name": name, "total": 0,
                           "counts": {}, "error": str(exc)})
            continue
        total += board_total
        boards.append({"slug": board_dir.name, "name": name,
                       "total": board_total, "counts": board_counts})

    tasks.sort(key=lambda t: t.get("updated_at") or "", reverse=True)
    return {"available": True, "boards": boards, "tasks": tasks[:50],
            "counts": counts, "total": total}



# --------------------------------------------------------------------- routes

@router.get("/overview")
async def overview() -> dict:
    """Headline numbers for the Nexus roster."""
    roster = _roster()
    man = _manifest()
    all_skills: set[str] = set()
    placements = 0
    cron_total = 0
    cron_active = 0
    for p in roster:
        sk = _skills(p)
        placements += len(sk)
        all_skills.update(sk)
        jobs = _cron(p)
        cron_total += len(jobs)
        cron_active += sum(1 for j in jobs if j["enabled"])

    return {
        "agents": len(roster),
        "skills_unique": len(all_skills),
        "skills_placements": placements,
        "skills_declared": (man.get("counts") or {}).get("skills"),
        "cron_total": cron_total,
        "cron_active": cron_active,
        "cron_paused": cron_total - cron_active,
        "coverage": man.get("counts"),
        "source": man.get("source"),
        "kanban": _kanban(),
    }


@router.get("/agents")
async def agents() -> dict:
    """The full roster with role, skills, cron jobs and status."""
    man = _manifest()
    out = []
    for p in _roster():
        declared = (man.get("agents") or {}).get(p, {})
        jobs = _cron(p)
        out.append({
            "name": p,
            "label": p.replace("-", " ").title(),
            "role": _role(p),
            "skills": _skills(p),
            "skills_declared": declared.get("skill_count"),
            "cron": jobs,
            "cron_count": len(jobs),
            "has_soul": (_profiles_dir() / p / "SOUL.md").is_file(),
            "has_rules": (_profiles_dir() / p / "rules").is_dir(),
            "healthy": (
                (_profiles_dir() / p / "SOUL.md").is_file()
                and len(_skills(p)) >= (declared.get("skill_count") or 0)
            ),
        })
    return {"agents": out, "total": len(out)}


@router.get("/routines")
async def routines() -> dict:
    """Every cron job across the roster, grouped by agent."""
    groups = []
    for p in _roster():
        jobs = _cron(p)
        if jobs:
            groups.append({"agent": p, "jobs": jobs})
    flat = [{"agent": g["agent"], **j} for g in groups for j in g["jobs"]]
    return {
        "groups": groups,
        "jobs": flat,
        "total": len(flat),
        "active": sum(1 for j in flat if j["enabled"]),
    }


@router.get("/kanban")
async def kanban() -> dict:
    return _kanban()


@router.get("/health")
async def health() -> dict:
    """Fidelity signal: is every agent still whole?"""
    man = _manifest()
    roster = _roster()
    problems = []
    for p in roster:
        declared = ((man.get("agents") or {}).get(p, {}) or {}).get("skill_count") or 0
        have = len(_skills(p))
        soul = (_profiles_dir() / p / "SOUL.md").is_file()
        if not soul:
            problems.append({"agent": p, "issue": "SOUL.md missing"})
        elif have < declared:
            problems.append({"agent": p, "issue": f"skills {have}/{declared}"})
    return {
        "agents": len(roster),
        "healthy": len(roster) - len(problems),
        "problems": problems,
        "source_present": _manifest_path().is_file(),
        "project": str(_project()),
    }


def _avatar_dir() -> Path:
    """Avatar directory in the installed nexus home."""
    return _hermes_home() / "nexus" / "dashboard-plugin" / "avatar"


@router.get("/avatar/{agent}")
async def avatar(agent: str) -> FileResponse:
    """Serve agent avatar image (JPG)."""
    avatar_path = _avatar_dir() / f"{agent}.jpg"
    if avatar_path.is_file():
        return FileResponse(avatar_path, media_type="image/jpeg")
    # Fallback: return 404 with empty response
    from fastapi import HTTPException
    raise HTTPException(status_code=404, detail="Avatar not found")


@router.get("/avatars")
async def avatars_index() -> dict:
    """List all available avatars."""
    av_dir = _avatar_dir()
    if not av_dir.is_dir():
        return {"avatars": [], "total": 0}
    files = [f.stem for f in av_dir.iterdir() if f.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}]
    return {"avatars": sorted(files), "total": len(files)}
