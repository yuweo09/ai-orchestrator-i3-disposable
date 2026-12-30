"""Pure status report: summarize(facts) returns the report lines."""
import re

_NAME = re.compile(r'[A-Za-z0-9-]{1,40}')
_KEYS = frozenset(('stop', 'job_loaded', 'calls', 'signins'))
_STATES = ('ready', 'not-ready', 'unknown')


def _check_name(name):
    if type(name) is not str or _NAME.fullmatch(name) is None:
        raise ValueError('bad name')


def _check_int(value, low, high):
    if type(value) is not int or value < low or value > high:
        raise ValueError('bad number')


def _validate(facts):
    if type(facts) is not dict:
        raise ValueError('facts must be a dict')
    for key in facts:
        if type(key) is not str:
            raise ValueError('bad key')
    if set(facts.keys()) != _KEYS:
        raise ValueError('bad keys')
    if type(facts['stop']) is not bool:
        raise ValueError('bad stop')
    if type(facts['job_loaded']) is not bool:
        raise ValueError('bad job_loaded')
    calls = facts['calls']
    if type(calls) is not dict:
        raise ValueError('bad calls')
    for name, pair in calls.items():
        _check_name(name)
        if type(pair) is not list or len(pair) != 2:
            raise ValueError('bad pair')
        _check_int(pair[0], 0, 1000000)
        _check_int(pair[1], 1, 1000000)
    signins = facts['signins']
    if type(signins) is not dict:
        raise ValueError('bad signins')
    for name, state in signins.items():
        _check_name(name)
        if type(state) is not str or state not in _STATES:
            raise ValueError('bad state')


def summarize(facts):
    _validate(facts)
    lines = [
        'Safety stop: ON' if facts['stop'] else 'Safety stop: OFF',
        'Runner job: loaded' if facts['job_loaded'] else 'Runner job: not loaded',
    ]
    calls = facts['calls']
    signins = facts['signins']
    empty = []
    for name in sorted(calls):
        used, ceiling = calls[name]
        line = 'Calls %s: %d of %d used' % (name, used, ceiling)
        if used >= ceiling:
            line += ' (none left)'
            empty.append(name)
        lines.append(line)
    not_ready = []
    unknown = []
    for name in sorted(signins):
        state = signins[name]
        lines.append('Sign-in %s: %s' % (name, state))
        if state == 'not-ready':
            not_ready.append(name)
        elif state == 'unknown':
            unknown.append(name)
    parts = []
    if not_ready:
        parts.append('sign-in not ready for ' + ', '.join(not_ready))
    if unknown:
        parts.append('sign-in not checked for ' + ', '.join(unknown))
    if empty:
        parts.append('no calls left in ' + ', '.join(empty))
    lines.append('Needs you: ' + ('; '.join(parts) if parts else 'nothing'))
    return lines
