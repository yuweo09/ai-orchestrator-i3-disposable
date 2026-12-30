"""Pure text interface of statusfacts."""

import json

from statusfacts.facts import gather

_KEYS = frozenset(('rows', 'ceilings', 'stop_present', 'job_loaded', 'checks'))


def _bad():
    return (2, 'facts: bad input\n')


def run(text):
    """Return (code, output) for the JSON text."""
    if type(text) is not str:
        return _bad()
    try:
        value = json.loads(text)
    except (ValueError, RecursionError):
        return _bad()
    if type(value) is not dict:
        return _bad()
    if len(value) != len(_KEYS) or set(value) != _KEYS:
        return _bad()
    try:
        result = gather(
            value['rows'],
            value['ceilings'],
            value['stop_present'],
            value['job_loaded'],
            value['checks'],
        )
    except ValueError:
        return _bad()
    return (0, json.dumps(result, sort_keys=True) + '\n')
