import json

from tether import config, inboxfmt


def _cfg(monkeypatch, **kw):
    monkeypatch.setattr(config, "load_config", lambda: kw)


def test_auto_import_pulls_and_moves_files(store, tmp_path, monkeypatch):
    inbox = tmp_path / "Tether Inbox"
    inbox.mkdir()
    (inbox / "idea.md").write_text("---\ntitle: Reading app\nkind: idea\n---\nSwipe to save quotes")
    _cfg(monkeypatch, drive_dir=str(inbox))
    out = inboxfmt.auto_import(store)
    assert len(out) == 1 and "Reading app" in out[0]
    assert not (inbox / "idea.md").exists() and (inbox / "imported" / "idea.md").exists()
    assert inboxfmt.auto_import(store) == []  # nothing left to import


def test_auto_import_is_silent_without_a_folder(store, tmp_path, monkeypatch):
    _cfg(monkeypatch, drive_dir=str(tmp_path / "missing"))
    assert inboxfmt.auto_import(store) == []
    monkeypatch.setenv("HOME", str(tmp_path))
    _cfg(monkeypatch)
    assert inboxfmt.find_drive_inbox() is None


def test_finds_google_drive_for_desktop_mount(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    _cfg(monkeypatch)
    inbox = tmp_path / "Library/CloudStorage/GoogleDrive-a@b.c/My Drive/Tether Inbox"
    inbox.mkdir(parents=True)
    assert inboxfmt.find_drive_inbox() == inbox


def test_session_start_hook_reports_imports(store, project, tmp_path, monkeypatch, capsys):
    import io
    import sys

    from tether import cli
    inbox = tmp_path / "Tether Inbox"
    inbox.mkdir()
    (inbox / "x.md").write_text("---\ntitle: Fresh idea\n---\nbody")
    _cfg(monkeypatch, drive_dir=str(inbox))
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps({"cwd": str(tmp_path)})))
    monkeypatch.setattr("tether.cli.Store", lambda: store)
    monkeypatch.setattr(store, "project_for_path", lambda _p: project)
    cli._session_start_hook()
    ctx = json.loads(capsys.readouterr().out)["hookSpecificOutput"]["additionalContext"]
    assert "just imported" in ctx and "Fresh idea" in ctx
