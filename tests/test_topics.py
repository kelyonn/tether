from tether import inboxfmt
from tether.store import Store


def test_topic_groups_and_survives_inbox_merge(tmp_path, monkeypatch):
    monkeypatch.setenv("TETHER_HOME", str(tmp_path))
    st = Store(tmp_path / "t.db") if "db_path" not in Store.__init__.__code__.co_varnames else Store(db_path=tmp_path / "t.db")
    a = st.add_memory("Crosscheck spec", "claim checks", "hiring", "chat", None, "spec", "", "Crosscheck!")
    assert a["topic"] == "crosscheck"
    item = inboxfmt.parse("---\ntitle: Crosscheck competitor research\nkind: research\ntopic: crosscheck\n---\nMetaview, Checkr\n")
    assert item["topic"] == "crosscheck"
    inboxfmt.save(st, item)
    mates = st.topic_mates(st.memory(a["id"]))
    assert [m["title"] for m in mates] == ["Crosscheck competitor research"]
