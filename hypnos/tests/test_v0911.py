"""v0.9.11: facts-only mode. share_rules / inject_rules keep rules out of the shared space and out of the context,
and the injection knobs (short prompts skipped, fewer facts, pinned-facts-only start) are config switches.
Every default keeps the v0.9.10 behaviour."""
import pytest
from hypnos.config import Config, load_config
from hypnos.daemon import Service, GLOBAL_SPACE, SHARED_HEAD, GLOBAL_HEAD
from hypnos.engine import trivial_prompt, WAKE_MAX_CHARS
from hypnos.llm import FakeWriter, ChainWriter


@pytest.fixture
def cfg(tmp_path):
    c = Config(home=tmp_path, writer='fake', jev=False, vectors=False)
    c.spaces_dir.mkdir(parents=True, exist_ok=True)
    ChainWriter.down.clear()
    ChainWriter.offline_until = 0.0
    yield c
    ChainWriter.down.clear()
    ChainWriter.offline_until = 0.0


def service(cfg, monkeypatch):
    monkeypatch.setattr('hypnos.engine.make_writer', lambda c: FakeWriter())
    svc = Service(cfg)
    g = svc.mem(GLOBAL_SPACE)
    for i in range(5):
        g.pin(f'Rule {i}: the user wants replies in plain English, number {i}')
    m = svc.mem('proj', 'coding')
    for i in range(8):
        m.pin(f'Pinned fact {i}: the staging server number {i} listens on port {9000 + i}')
    m.store.upsert_topic('t1', name='topic_one', desc='d', small='A summary sentence about this topic. ' * 4)
    m.store.note('wake_note', '- unfinished item with some detail')
    return svc


def test_new_settings_default_to_the_old_behaviour():
    c = Config()
    assert c.share_rules and c.inject_rules and not c.short_header and not c.wake_pins_only
    assert c.min_prompt_words == 0 and c.recall_max_facts == 12 and c.recall_backup and c.wake_pins == 15
    assert c.topic_line_min_probability == 0.3


def test_settings_are_read_from_config_toml(tmp_path, monkeypatch):
    monkeypatch.setenv('HYPNOS_HOME', str(tmp_path))
    (tmp_path / 'config.toml').write_text('share_rules = false\ninject_rules = false\nmin_prompt_words = 5\n'
                                          'recall_max_facts = 6\nwake_pins = 5\nwake_pins_only = true\n', encoding='utf-8')
    c = load_config()
    assert c.share_rules is False and c.inject_rules is False and c.min_prompt_words == 5
    assert c.recall_max_facts == 6 and c.wake_pins == 5 and c.wake_pins_only is True


def test_wake_default_still_has_rules_topics_and_how(cfg, monkeypatch):
    ctx = service(cfg, monkeypatch).handle('/wake', {'space': 'proj', 'source': 'startup'})['context']
    assert GLOBAL_HEAD in ctx and '[how your memory works' in ctx and '[memory topics]' in ctx


def test_facts_only_start_has_pins_and_nothing_else(cfg, monkeypatch):
    cfg.inject_rules, cfg.wake_pins_only, cfg.wake_pins = False, True, 5
    ctx = service(cfg, monkeypatch).handle('/wake', {'space': 'proj', 'source': 'startup'})['context']
    assert len(ctx) <= WAKE_MAX_CHARS
    assert GLOBAL_HEAD not in ctx and "rules from every project" not in ctx and 'Rule 0' not in ctx
    assert '[how your memory works' not in ctx and '[memory topics]' not in ctx and 'unfinished item' not in ctx
    assert ctx.count('Pinned fact') == 5 and 'Pinned fact 7' in ctx and 'Pinned fact 2' not in ctx   # the 5 newest


def test_facts_only_start_keeps_the_compact_pack(cfg, monkeypatch):
    cfg.inject_rules, cfg.wake_pins_only = False, True
    svc = service(cfg, monkeypatch)
    svc.handle('/log', {'space': 'proj', 'role': 'agent', 'session': 'c1', 'content': 'The deploy key lives on the Lenovo host'})
    svc.handle('/compacted', {'space': 'proj', 'session': 'c1', 'wait': True})
    ctx = svc.handle('/wake', {'space': 'proj', 'session': 'c1', 'source': 'compact'})['context']
    assert 'trust the newer one that has evidence' in ctx and GLOBAL_HEAD not in ctx


def test_rules_block_is_off_per_message(cfg, monkeypatch):
    svc = service(cfg, monkeypatch)
    assert SHARED_HEAD in svc.shared_for('replies in plain English')
    cfg.inject_rules = False
    assert svc.shared_for('replies in plain English') == ''
    r = svc.handle('/recall', {'space': 'brand-new', 'session': 's', 'query': 'replies in plain English please'})
    assert SHARED_HEAD not in r['context']


def test_share_rules_off_writes_nothing_to_global(cfg, monkeypatch):
    cfg.share_rules = False
    svc = service(cfg, monkeypatch)
    before = svc.mem(GLOBAL_SPACE).store.q("SELECT count(*) c FROM facts")[0]['c']
    assert svc.share('Always answer in French') is None                        # the writer's auto-copy path
    assert svc.mem('proj').on_shared is None                                   # not even hooked up
    out = svc.handle('/pin', {'space': 'proj', 'claim': 'Everywhere rule from the user', 'everywhere': True})
    assert out.get('space') != GLOBAL_SPACE                                    # stored in the project instead
    assert svc.mem(GLOBAL_SPACE).store.q("SELECT count(*) c FROM facts")[0]['c'] == before
    assert any('Everywhere rule' in p for p in svc.mem('proj').pins())


def test_share_rules_on_still_copies_to_global(cfg, monkeypatch):
    svc = service(cfg, monkeypatch)
    assert svc.mem('proj').on_shared is not None
    assert svc.handle('/pin', {'space': 'proj', 'claim': 'Everywhere rule from the user', 'everywhere': True})['space'] == GLOBAL_SPACE


def test_short_prompts_get_no_memory(cfg, monkeypatch):
    cfg.min_prompt_words = 5
    svc = service(cfg, monkeypatch)
    svc.handle('/log', {'space': 'proj', 'session': 'old', 'content': 'The staging server listens on port 9000'})
    for q in ('what', 'ok', 'yes', 'where is it ?', '1 ok 2 ok 3 yes 4 sure'):
        r = svc.handle('/recall', {'space': 'proj', 'session': 's', 'query': q, 'gate': True, 'fresh_only': True})
        assert r['level'] == 'skipped' and r['context'] == '', q
    r = svc.handle('/recall', {'space': 'proj', 'session': 's', 'query': 'which port does the staging server use now',
                               'gate': True, 'fresh_only': True})
    assert r['level'] != 'skipped'


def test_short_prompt_skip_is_off_by_default(cfg, monkeypatch):
    svc = service(cfg, monkeypatch)
    svc.handle('/log', {'space': 'proj', 'session': 'old', 'content': 'The staging server listens on port 9000'})
    r = svc.handle('/recall', {'space': 'proj', 'session': 's', 'query': 'staging server port number now', 'gate': True, 'fresh_only': True})
    assert r['level'] != 'skipped'


def test_trivial_prompt():
    assert trivial_prompt('what') and trivial_prompt('ok') and trivial_prompt('yes') and trivial_prompt('stupid not in whatsapp')
    assert trivial_prompt('1 ok 2 ok 3 sure 4 yes') and not trivial_prompt('which port does the staging server use')
    assert not trivial_prompt('what', 0)                                       # 0 = switched off


def test_short_header_is_passed_to_the_hook(cfg, monkeypatch):
    from hypnos import hooks
    monkeypatch.setattr(hooks, 'ensure_running', lambda wait=0: True)
    seen = []
    reply = {'context': '[facts]\n- (2026-12-10) the port is 9000', 'short_header': True}
    monkeypatch.setattr(hooks, 'call', lambda path, d, timeout=0: reply if path == '/recall' else {})
    hooks.run('prompt', {'session_id': 's', 'cwd': '.', 'prompt': 'which port does the staging server use'}, seen.append)
    assert seen[0].startswith('Memory (hypnos)') and 'STALE' not in seen[0] and len(seen[0].split('\n\n')[0]) < 130
    reply['short_header'] = False
    seen.clear()
    hooks.run('prompt', {'session_id': 's', 'cwd': '.', 'prompt': 'which port does the staging server use'}, seen.append)
    assert seen[0].startswith('Relevant long-term memory (hypnos)')
