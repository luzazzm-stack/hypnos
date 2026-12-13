"""v0.9.12: rules the user OKs. A rule the writer thinks is for every project waits for the user's OK (rules_need_ok),
the agent's own words never become "the user wants" (speaker_check), and a rule already written in the user's rule files
is not copied again (rule_files, read only). Every default keeps the old behaviour."""
import json
import pytest
from hypnos.config import Config
from hypnos.daemon import Service, GLOBAL_SPACE
from hypnos.engine import Memory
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


class ListWriter(FakeWriter):
    """Returns the given extraction for every window."""
    def __init__(self, items):
        super().__init__()
        self.items = items

    def complete(self, prompt, attachments=()):
        if 'facts worth remembering' in prompt:
            return json.dumps(self.items)
        return json.dumps({'topic': 'general', 'new': True, 'desc': 'general'})


def test_defaults_keep_the_old_behaviour():
    c = Config()
    assert not c.rules_need_ok and not c.speaker_check and c.user_names == [] and c.rule_files == []


def test_says_user_said(cfg):
    cfg.user_names = ['Sam']
    m = Memory('p', 'coding', cfg=cfg)
    assert m.says_user_said("Sam's rule: never suggest /clear.")
    assert m.says_user_said('The user wants replies in plain English.')
    assert m.says_user_said('Sam decided to use Haiku for every job.')
    assert not m.says_user_said('The deploy script lives in scripts/deploy.sh.')
    assert not m.says_user_said('The Hypnos service listens on port 7439.')


def _episode(m, rows):
    ids = [m.store.append('s1', role, text, {}, []) for role, text in rows]
    got = m.store.q('SELECT * FROM log WHERE session=? ORDER BY id', ('s1',))
    return [(r, f'[#{r["id"]} {r["role"]}] {r["content"]}') for r in got], ids


def test_speaker_check_drops_user_rules_from_the_agents_words(cfg, monkeypatch):
    items = [{'claim': "Sam's rule: never suggest /clear.", 'kind': 'convention',
              'quote': 'never suggest /clear', 'entities': ['clear'], 'everywhere': False},
             {'claim': 'The Hypnos service listens on port 7439.', 'kind': 'gotcha',
              'quote': 'listens on port 7439', 'entities': ['hypnos'], 'everywhere': False}]
    for on, expect in ((False, 2), (True, 1)):
        cfg.speaker_check, cfg.user_names = on, ['Sam']
        cfg.home = cfg.home / ('on' if on else 'off')
        cfg.spaces_dir.mkdir(parents=True, exist_ok=True)
        m = Memory('p', 'generic', cfg=cfg, writer=ListWriter(items))
        win, _ = _episode(m, [('agent', 'Old rule to switch off: never suggest /clear. The service listens on port 7439.')])
        kept, _ = m._consolidate_episode('s1', win)
        assert kept == expect


def test_speaker_check_keeps_the_users_own_words(cfg):
    cfg.speaker_check, cfg.user_names = True, ['Sam']
    items = [{'claim': 'Sam wants replies in short numbered points.', 'kind': 'preference',
              'quote': 'short numbered points', 'entities': ['replies'], 'everywhere': True}]
    m = Memory('p', 'generic', cfg=cfg, writer=ListWriter(items))
    win, _ = _episode(m, [('user', 'from now on I want short numbered points')])
    kept, _ = m._consolidate_episode('s1', win)
    assert kept == 1


def test_rules_wait_for_ok_and_approve_pins_them(cfg, monkeypatch):
    monkeypatch.setattr('hypnos.engine.make_writer', lambda c: FakeWriter())
    cfg.rules_need_ok = True
    svc = Service(cfg)
    assert svc.share('Sam wants every message to Alex written in English.') is None
    assert svc.share('Sam wants every message to Alex written in English!') is None   # same rule: listed once
    items = svc.pending_act('list')['pending']
    assert [x['id'] for x in items] == ['pr_1']
    assert svc.mem(GLOBAL_SPACE).pins() == []
    out = svc.pending_act('approve', ['pr_1'])
    assert out['approved'] == ['pr_1'] and len(out['pinned']) == 1
    assert svc.mem(GLOBAL_SPACE).pins() == ['Sam wants every message to Alex written in English.']
    assert svc.pending_act('list')['pending'] == []


def test_drop_removes_without_pinning(cfg, monkeypatch):
    monkeypatch.setattr('hypnos.engine.make_writer', lambda c: FakeWriter())
    cfg.rules_need_ok = True
    svc = Service(cfg)
    svc.share('Sam wants status reports to list only the jobs still left.')
    svc.pending_act('drop', ['pr_1'])
    assert svc.pending_act('list')['pending'] == [] and svc.mem(GLOBAL_SPACE).pins() == []


def test_old_behaviour_pins_at_once(cfg, monkeypatch):
    monkeypatch.setattr('hypnos.engine.make_writer', lambda c: FakeWriter())
    svc = Service(cfg)
    assert svc.share('Sam wants status reports to list only the jobs still left.')
    assert len(svc.mem(GLOBAL_SPACE).pins()) == 1 and svc.pending() == []


def test_a_rule_already_in_the_rule_files_is_not_copied(cfg, monkeypatch, tmp_path):
    monkeypatch.setattr('hypnos.engine.make_writer', lambda c: FakeWriter())
    rules = tmp_path / 'CLAUDE.md'
    rules.write_text('## Never\n- Open extra terminals or Claude windows unless asked.\n', encoding='utf-8')
    before = rules.read_text(encoding='utf-8')
    cfg.rule_files = [str(rules)]
    svc = Service(cfg)
    assert svc.in_rule_files('Never open extra terminals or Claude windows unless asked.') == 'CLAUDE.md'
    assert svc.share('Never open extra terminals or Claude windows unless asked.') is None
    assert svc.mem(GLOBAL_SPACE).pins() == [] and svc.pending() == []
    assert svc.share('Sam wants status reports to list only the jobs still left.')      # a new rule still goes in
    assert rules.read_text(encoding='utf-8') == before                                    # read only


# ---- code-review fixes (12 Dec 2026)
def test_says_user_said_needs_the_user_as_subject(cfg):
    cfg.user_names = ['Sam']
    m = Memory('p', 'coding', cfg=cfg)
    assert m.says_user_said('Sam also said the bot must answer in English.')
    assert m.says_user_said('The user has decided to use Haiku.')
    assert m.says_user_said('On 12 Dec Sam does not want any new hard rules.')
    assert not m.says_user_said('The deploy script the user ran says permission denied on /var/www.')
    assert not m.says_user_said("The user's request required a DB migration, which the agent ran.")


def test_a_plain_string_list_setting_is_a_list_of_one(tmp_path, monkeypatch):
    from hypnos import config as C
    (tmp_path / 'config.toml').write_text('user_names = "Sam"\nrule_files = "~/x.md"\n', encoding='utf-8')
    monkeypatch.setattr(C.Config, 'home', tmp_path, raising=False)
    monkeypatch.setenv('HYPNOS_HOME', str(tmp_path))
    c = C.load_config()
    assert c.user_names == ['Sam'] and c.rule_files == ['~/x.md']


def test_approve_twice_pins_once_and_skips_a_saved_rule(cfg, monkeypatch):
    monkeypatch.setattr('hypnos.engine.make_writer', lambda c: FakeWriter())
    cfg.rules_need_ok = True
    svc = Service(cfg)
    svc.share('Sam wants every message to Alex written in English.')
    svc.pending_act('approve', ['pr_1'])
    assert svc.pending_act('approve', ['pr_1'])['pinned'] == []
    svc.pending_add('Sam wants every message to Alex written in English.')
    assert svc.pending_act('approve', ['pr_1'])['pinned'] == []          # already a rule: no second pin
    assert len(svc.mem(GLOBAL_SPACE).pins()) == 1


def test_the_opposite_of_a_rule_file_line_is_not_a_copy(cfg, monkeypatch, tmp_path):
    monkeypatch.setattr('hypnos.engine.make_writer', lambda c: FakeWriter())
    rules = tmp_path / 'CLAUDE.md'
    rules.write_text('- Never use SendKeys for typing into windows.\n', encoding='utf-8')
    cfg.rule_files = [str(rules)]
    svc = Service(cfg)
    assert svc.in_rule_files('Use SendKeys for typing into windows on the Lenovo.') == ''
    assert svc.in_rule_files('Never use SendKeys for typing into windows.') == 'CLAUDE.md'


def test_wake_pins_zero_shows_none(cfg):
    m = Memory('p', 'coding', cfg=cfg)
    m.pin('Sam wants short replies.', 's1')
    assert m.pins(0) == [] and m.pins(5) == ['Sam wants short replies.']
