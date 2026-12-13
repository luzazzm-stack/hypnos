"""v0.9.13: turn relative times in a fact or message ("yesterday", "last Friday", "3 weeks ago") into the dates they mean,
worked out in code from the date the message was written. Recall adds them next to the line, so the answering model does
not have to do the date maths (LoCoMo, 13 Dec 2026: temporal questions lost mostly to off-by-one and off-by-week answers).
Nothing is rewritten or stored: the note is added only when a context is put together."""
from __future__ import annotations
import re
from datetime import date, timedelta

WD = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']
MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November',
          'December']
NUM = {'a': 1, 'an': 1, 'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5, 'six': 6, 'seven': 7, 'eight': 8, 'nine': 9,
       'ten': 10, 'a couple of': 2, 'couple of': 2, 'a few': 3, 'few': 3, 'several': 3}
_CHAT = r'(?:this|the|that) (?:chat|conversation|message)'
_W = '|'.join(WD)


def _day(d):
    return f'{d.isoformat()} ({WD[d.weekday()].capitalize()})'


def _month_shift(d, n):
    m = d.month - 1 + n
    return date(d.year + m // 12, m % 12 + 1, 1)


def _ago(d, n, unit):
    if unit == 'day':
        return _day(d - timedelta(days=n))
    if unit == 'week':
        a = d - timedelta(weeks=n)
        return f'the week of {a.isoformat()}'
    if unit == 'month':
        m = _month_shift(d, -n)
        return f'{MONTHS[m.month - 1]} {m.year}'
    return str(d.year - n)


RULES = [
    (rf"\b(?:yesterday|last night|the (?:day|night|evening) before {_CHAT}|the previous (?:day|night|evening))\b",
     lambda d, m: _day(d - timedelta(days=1))),
    (r"\b(?:the day before yesterday)\b", lambda d, m: _day(d - timedelta(days=2))),
    (r"\b(?:earlier today|this morning|this afternoon|this evening|tonight)\b", lambda d, m: _day(d)),
    (r"\btomorrow\b", lambda d, m: _day(d + timedelta(days=1))),
    (rf"\b(?:last ({_W})|(?:the )?({_W}) before {_CHAT}|this past ({_W}))\b",
     lambda d, m: _day(d - timedelta(days=(d.weekday() - WD.index((m.group(1) or m.group(2) or m.group(3)).lower())) % 7 or 7))),
    (rf"\bnext ({_W})\b",
     lambda d, m: _day(d + timedelta(days=(WD.index(m.group(1).lower()) - d.weekday()) % 7 or 7))),
    (rf"\b(?:last weekend|the weekend before {_CHAT}|this past weekend)\b",
     lambda d, m: 'the weekend of ' + (d - timedelta(days=(d.weekday() - 5) % 7 or 7)).isoformat()),
    (rf"\b(?:last week|the (?:previous )?week before {_CHAT}|the previous week|a week ago)\b",
     lambda d, m: f'the week before {d.isoformat()} (about {(d - timedelta(days=7)).isoformat()})'),
    (r"\bnext week\b", lambda d, m: f'the week after {d.isoformat()}'),
    (rf"\b(?:last month|the month before {_CHAT}|the previous month|a month ago)\b",
     lambda d, m: (lambda x: f'{MONTHS[x.month - 1]} {x.year}')(_month_shift(d, -1))),
    (r"\bnext month\b", lambda d, m: (lambda x: f'{MONTHS[x.month - 1]} {x.year}')(_month_shift(d, 1))),
    (rf"\b(?:last year|the year before {_CHAT}|a year ago)\b", lambda d, m: str(d.year - 1)),
    (r"\bnext year\b", lambda d, m: str(d.year + 1)),
    (r"\b(\d+|a couple of|couple of|a few|few|several|one|two|three|four|five|six|seven|eight|nine|ten)\s+(day|week|month|year)s?\s+(?:ago|before " + _CHAT + r")\b",
     lambda d, m: ('about ' if m.group(1).lower() in ('a few', 'few', 'several') else '')
     + _ago(d, int(m.group(1)) if m.group(1).isdigit() else NUM[m.group(1).lower()], m.group(2).lower())),
]
RULES = [(re.compile(p, re.I), f) for p, f in RULES]


def resolve(when, *texts: str, cap: int = 3) -> str:
    """' [when: "last Friday" = 2023-10-20 (Friday)]' for the relative times in `texts`, or ''. `when` = the line's day
    (an ISO text whose first 10 characters are the date)."""
    try:
        d = date.fromisoformat(str(when or '')[:10])
    except ValueError:
        return ''
    out, seen = [], set()
    for text in texts:
        # every match of every rule, left to right, the longest first where two start together; a match inside one
        # already taken is skipped ("yesterday" inside "the day before yesterday")
        found = sorted(((m, fn) for rx, fn in RULES for m in rx.finditer(text or '')),
                       key=lambda x: (x[0].start(), x[0].start() - x[0].end()))
        end = -1
        for m, fn in found:
            if m.start() < end:
                continue
            end = m.end()
            phrase = m.group(0).strip()
            if phrase.lower() in seen:
                continue
            try:
                val = fn(d, m)
            except (ValueError, KeyError, IndexError, OverflowError):   # "1000000 days ago": no note, never a crash
                continue
            seen.add(phrase.lower())
            if val in seen:                                      # "last week" and "the week before this chat": say it once
                continue
            seen.add(val)
            out.append(f'"{phrase}" = {val}')
            if len(out) >= cap:
                return ' [when: ' + '; '.join(out) + ']'
    return ' [when: ' + '; '.join(out) + ']' if out else ''
