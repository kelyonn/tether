"""Measure the context pack against the full history it replaces.

Seeds a synthetic three-month project in a throwaway store: daily notes,
decisions that get superseded, tasks that get opened and closed, and
handoffs between surfaces. Then compares two things a fresh session could
be given:

  full history   every record the project ever produced, as plain text
  context pack   what `tether context` returns (render.context_pack)

Tokens are estimated at 4 characters per token, the same rule the pack's
own budget uses (render.DEFAULT_BUDGET_TOKENS), so the two numbers are
comparable with each other, not exact for any one tokenizer.

    uv run python scripts/measure_context.py
"""

from __future__ import annotations

import random
import tempfile
from pathlib import Path

from tether import render
from tether.store import Store

DAYS = 90
SURFACES = ["code", "chat", "desktop", "cowork", "design"]
AREAS = ["auth", "billing", "search", "onboarding", "sync", "export", "settings", "api", "dashboard"]
VERBS = ["Add", "Fix", "Refactor", "Document", "Test", "Speed up", "Remove", "Rename"]


def _sentence(rng: random.Random, words: int) -> str:
    vocab = ["the", "request", "path", "caches", "results", "per", "user", "so", "the", "second", "call", "is", "cheap", "but", "invalidation", "has", "to", "follow", "every", "write", "and", "the", "edge", "case", "is", "a", "deleted", "account", "whose", "rows", "linger", "until", "the", "nightly", "sweep", "which", "we", "chose", "over", "a", "trigger", "because", "triggers", "hide", "work"]
    return " ".join(rng.choice(vocab) for _ in range(words)).capitalize() + "."


def seed(store: Store, rng: random.Random) -> int:
    pid = store.create_project("Synthetic", goal="Ship a small SaaS app in one quarter")["id"]
    open_tasks: list[int] = []
    decisions: list[int] = []
    for day in range(DAYS):
        area = rng.choice(AREAS)
        store.note(pid, f"Day {day + 1}: {_sentence(rng, 28)}", surface=rng.choice(SURFACES))
        for _ in range(rng.randint(1, 3)):
            t = store.add_task(pid, f"{rng.choice(VERBS)} {area} {rng.randint(1, 99)}",
                               detail=_sentence(rng, 30), for_surface=rng.choice(SURFACES))
            open_tasks.append(t["id"])
        while len(open_tasks) > 12:  # most work gets finished
            tid = open_tasks.pop(rng.randrange(len(open_tasks)))
            store.update_task(tid, status="done", note=_sentence(rng, 16))
        if day % 3 == 0:
            sup = decisions.pop(0) if decisions and rng.random() < 0.4 else None
            d = store.add_decision(pid, f"Use {area} approach {day}", why=_sentence(rng, 26),
                                   supersedes=sup)
            decisions.append(d["id"])
        if day % 6 == 0:
            h = store.add_handoff(pid, rng.choice(SURFACES), f"Continue {area}", body=_sentence(rng, 60))
            if day < DAYS - 12:
                store.update_handoff(h["id"], "done", note=_sentence(rng, 10))
        if day % 7 == 0:
            store.update_project(pid, status=f"Week {day // 7 + 1}: {_sentence(rng, 14)}")
    return pid


def full_history(store: Store, pid: int) -> str:
    """Everything a session would read if there were no pack: every record."""
    out: list[str] = []
    db = store.db
    for table in ("events", "decisions", "tasks", "handoffs"):
        for row in db.execute(f"SELECT * FROM {table} WHERE project_id = ?", (pid,)):
            out.append(" | ".join(str(v) for v in dict(row).values() if v not in (None, "")))
    return "\n".join(out)


def main() -> None:
    rng = random.Random(7)
    with tempfile.TemporaryDirectory() as d:
        store = Store(Path(d) / "tether.db")
        pid = seed(store, rng)
        history = full_history(store, pid)
        pack = render.context_pack(store, pid, surface="code", mark_seen=False)
        store.close()
    h, p = len(history) // 4, len(pack) // 4
    print(f"full history : {h:>6,} tokens ({len(history):,} chars)")
    print(f"context pack : {p:>6,} tokens ({len(pack):,} chars)")
    print(f"ratio        : {h / p:.1f}x smaller")


if __name__ == "__main__":
    main()
