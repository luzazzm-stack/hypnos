"""v0.9.14: a memory call made through the MCP server carries the calling chat's own id (CLAUDE_CODE_SESSION_ID), and an
MCP call with no id ('mcp') is never counted as an open chat."""
from hypnos.config import Config
from hypnos.daemon import Service


def _svc(tmp_path):
    c = Config(home=tmp_path, writer='fake', jev=False, vectors=False)
    c.spaces_dir.mkdir(parents=True, exist_ok=True)
    return Service(c)


def test_mcp_without_id_is_not_an_open_chat(tmp_path):
    s = _svc(tmp_path)
    s.touch('code-x', 'mcp')
    s.touch('code-x', 'chat-1')
    assert s.live_sessions('code-x') == {'chat-1'}


def test_own_chat_is_not_counted_as_other(tmp_path):
    s = _svc(tmp_path)
    s.touch('code-x', 'chat-1')
    s.touch('code-x', 'mcp')
    assert s.others_now(None, 'code-x', 'chat-1') == []
    s.touch('code-x', 'chat-2')
    assert s.others_now(None, 'code-x', 'chat-1') == ['1 other chat is open in this project; its task is not yours.']


def test_mcp_server_uses_the_chat_id(monkeypatch):
    import inspect
    from hypnos import mcp_server
    src = inspect.getsource(mcp_server.main)
    assert "CLAUDE_CODE_SESSION_ID" in src and "HYPNOS_SESSION" in src
