"""macOS notifications through osascript. Off with `tether config notify off`
or TETHER_NOTIFY=0. Never raises."""

from __future__ import annotations

import os
import subprocess
import sys
import time

from tether import config


def enabled() -> bool:
    if os.environ.get("TETHER_NOTIFY") == "0" or sys.platform != "darwin":
        return False
    return bool(config.load_config().get("notify", True))


def _quiet(key: str, seconds: int = 90) -> bool:
    """True if this kind of notification already fired recently: a burst of saves (an
    import, a long session) shows one banner, not a stack."""
    path = config.home() / f".notified-{key}"
    try:
        if time.time() - path.stat().st_mtime < seconds:
            return True
        path.touch()
    except OSError:
        pass
    return False


def notify(title: str, message: str, throttle: str | None = None) -> None:
    if not enabled() or (throttle and _quiet(throttle)):
        return
    esc = lambda s: s.replace("\\", "\\\\").replace('"', '\\"')[:200]  # noqa: E731
    script = f'display notification "{esc(message)}" with title "{esc(title)}"'
    try:
        subprocess.Popen(["osascript", "-e", script], stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL)
    except OSError:
        pass
