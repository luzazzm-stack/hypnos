"""v0.9.13 recall fixes: relative dates worked out in code (resolve_dates), messages shown with the one they answer and
the messages around found facts (recall_neighbours), short conversation stretches when the evidence does not answer
(raw_windows). All off by default."""
import pytest
from hypnos.config import Config
from hypnos.dates import resolve
from hypnos.engine import Memory


@pytest.fixture
def cfg(tmp_path):
    c = Config(home=tmp_path, writer='fake', jev=False, vectors=False)
    c.spaces_dir.mkdir(parents=True, exist_ok=True)
    return c


def test_defaults_off():
    c = Config()
    assert not c.resolve_dates and not c.recall_neighbours and c.raw_windows == 0 and c.date_timezone == 'local'


def test_resolve_dates():
    assert '"last Friday" = 2023-10-20 (Friday)' in resolve('2023-10-22', 'passed the interview last Friday')
    assert '2023-02-21' in resolve('2023-02-22T10:00:00Z', 'great night out last night')
    assert '2023-08-16' in resolve('2023-08-19', 'I did it 3 days ago')
    assert resolve('2023-10-22', 'nothing relative here') == '' and resolve('', 'yesterday') == ''


def test_longest_phrase_wins():
    note = resolve('2023-10-22', 'I saw her the day before yesterday')
    assert '"the day before yesterday" = 2023-10-20' in note and '"yesterday"' not in note


def test_huge_numbers_never_crash():
    assert resolve('2023-10-22', 'it was 1000000 days ago, or 999999 weeks ago') == ''


def test_local_day_and_utc_switch(cfg):
    m = Memory('p', 'chat', cfg=cfg)
    assert m._local_day('2023-10-22') == '2023-10-22'
    cfg.date_timezone = 'UTC'
    assert m._local_day('2026-12-12T20:15:00Z') == '2026-12-12'


def test_when_is_off_by_default(cfg):
    m = Memory('p', 'chat', cfg=cfg)
    assert m._when('2023-10-22', 'last Friday') == ''
    cfg.resolve_dates, cfg.date_timezone = True, 'UTC'
    assert '2023-10-20' in m._when('2023-10-22T09:00:00Z', 'last Friday')


def test_neighbours_stay_in_their_session(cfg):
    m = Memory('p', 'chat', cfg=cfg)
    a1 = m.store.append('A', 'user', 'What did you call the new puppy?', {}, [])
    m.store.append('B', 'user', 'unrelated message from another chat', {}, [])
    a2 = m.store.append('A', 'user', 'Her name is Shadow!', {}, [])
    found = m.store.q('SELECT * FROM log WHERE id=?', (a1,))
    logs, prev_of = m._with_neighbours([], found, frozenset())
    ids = [r['id'] for r in logs]
    assert a2 in ids and all(r['session'] == 'A' for r in logs)
    assert prev_of[a2] == 'What did you call the new puppy?'


def test_excerpts_are_not_sent_twice(cfg):
    m = Memory('p', 'chat', cfg=cfg)
    ctx = '[conversation excerpts]\n[2023-10-22 log:5] Her name is Shadow!\n[2023-10-22 log:6] So cute!'
    assert 'Shadow' in m.only_new('s1', ctx)
    again = m.only_new('s1', '[conversation excerpts]\n[2023-10-22 log:5] Her name is Shadow!\n[2023-10-22 log:7] New line')
    assert 'Shadow' not in again and 'New line' in again
