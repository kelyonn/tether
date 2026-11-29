"""Claude Code hooks. They must never break or slow a session: every failure is silent."""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import time

from tether import notify
from tether.store import Store


def _payload() -> dict:
    try:
        return json.loads(sys.stdin.read() or "{}")
    except json.JSONDecodeError:
        return {}


def _resp(payload: dict) -> dict:
    r = payload.get("tool_response")
    if isinstance(r, str):
        try:
            r = json.loads(r)
        except json.JSONDecodeError:
            r = {}
    return r if isinstance(r, dict) else {}


def post_tool_use() -> int:
    """Mirror Claude Code's own task list (TaskCreate/TaskUpdate/TodoWrite) into Tether
    as session tasks, but only for folders bound to a project."""
    payload = _payload()
    tool = payload.get("tool_name", "")
    if tool not in ("TaskCreate", "TaskUpdate", "TodoWrite"):
        return 0
    try:
        store = Store()
        row = store.project_for_path(payload.get("cwd") or os.getcwd())
        if not row:
            return 0
        sid = str(payload.get("session_id") or "session")[:12]
        inp = payload.get("tool_input") or {}
        pid = row["id"]
        finished = None
        if tool == "TaskCreate":
            task = _resp(payload).get("task") or {}
            tid = str(task.get("id") or hashlib.sha1(
                (inp.get("subject") or "").encode()).hexdigest()[:6])
            store.sync_session_task(pid, sid, tid, inp.get("subject") or task.get("subject"),
                                    inp.get("description"), "pending")
        elif tool == "TaskUpdate":
            tid = str(inp.get("taskId") or inp.get("task_id") or "")
            if tid:
                t = store.sync_session_task(pid, sid, tid, inp.get("subject"),
                                            inp.get("description"), inp.get("status"))
                if t["status"] == "done":
                    finished = t["title"]
        else:  # TodoWrite sends the whole list every time
            keep = set()
            for item in inp.get("todos") or []:
                text = item.get("content") or item.get("subject") or ""
                if not text:
                    continue
                key = hashlib.sha1(text.encode()).hexdigest()[:8]
                keep.add(key)
                before = store.db.execute("SELECT status FROM tasks WHERE project_id=? AND "
                                          "ext_key=?", (pid, f"{sid}:{key}")).fetchone()
                t = store.sync_session_task(pid, sid, key, text, None, item.get("status"))
                if t["status"] == "done" and (not before or before["status"] != "done"):
                    finished = text
            store.drop_missing_session_tasks(pid, sid, keep)
        if finished:
            notify.notify(f"Code finished ({row['slug']})", finished)
    except Exception:
        return 0
    return 0


EDIT_TOOLS = ("Edit", "Write", "MultiEdit", "NotebookEdit")


def post_edit() -> int:
    """Note that Claude Code edited a file, only in folders bound to a project. Throttled
    inside the store; every failure is silent so a session is never slowed or broken."""
    payload = _payload()
    if payload.get("tool_name", "") not in EDIT_TOOLS:
        return 0
    inp = payload.get("tool_input") or {}
    path = inp.get("file_path") or inp.get("notebook_path") or ""
    if not path:
        return 0
    try:
        store = Store()
        row = store.project_for_path(payload.get("cwd") or os.getcwd())
        if not row:
            return 0
        store.record_code_edit(row["id"], str(payload.get("session_id") or "session")[:12],
                               path, row["root_path"])
    except Exception:
        return 0
    return 0


def stop() -> int:
    """End of every Claude Code turn: log edits still waiting in the throttle buffer, so
    the project's activity is current when you look at it and nothing is lost if the
    session ends. Only in folders bound to a project; every failure is silent."""
    payload = _payload()
    try:
        store = Store()
        row = store.project_for_path(payload.get("cwd") or os.getcwd())
        if row:
            store.flush_code_edits(row["id"], str(payload.get("session_id") or "session")[:12])
    except Exception:
        return 0
    return 0


GIT_CHANGE_RE = re.compile(r"\bgit\b[^;&|\n]*?\b(?:commit|push)\b")
GIT_SYNC_EVERY = 30         # seconds between background GitHub refreshes per project


def post_bash() -> int:
    """After a `git commit` or `git push` in a bound folder, refresh that project's
    GitHub state (branch, unpushed commits) in a detached background process, so the
    status is right now instead of at the next 3-hour sync. Never waits for the network."""
    payload = _payload()
    if payload.get("tool_name") != "Bash":
        return 0
    command = (payload.get("tool_input") or {}).get("command") or ""
    if not GIT_CHANGE_RE.search(command):
        return 0
    try:
        store = Store()
        row = store.project_for_path(payload.get("cwd") or os.getcwd())
        if not row:
            return 0
        key = f"gitsync:{row['id']}"
        last = store.db.execute("SELECT value FROM local_state WHERE key=?", (key,)).fetchone()
        now = time.time()
        if last and now - float(last["value"]) < GIT_SYNC_EVERY:
            return 0
        store.db.execute("INSERT INTO local_state (key, value) VALUES (?, ?) "
                         "ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, str(now)))
        subprocess.Popen([sys.executable, "-m", "tether", "github", "-p", row["slug"]],
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, start_new_session=True)
    except Exception:
        return 0
    return 0
