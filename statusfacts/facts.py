"""Pure computation of status facts."""

import string

_MAX_ROWS = 1000000
_MAX_CEILING = 1000000
_MAX_NAME = 40
_NAME_CHARS = frozenset(string.ascii_letters + string.digits + '-')


def _check_name(name):
    if type(name) is not str:
        raise ValueError('name must be a str')
    if not 1 <= len(name) <= _MAX_NAME:
        raise ValueError('bad name length')
    for ch in name:
        if ch not in _NAME_CHARS:
            raise ValueError('bad character in name')


def _check_exact_keys(d, keys):
    for k in d:
        if type(k) is not str:
            raise ValueError('key must be a str')
    if len(d) != len(keys) or set(d) != set(keys):
        raise ValueError('wrong keys')


def _check_ceilings(ceilings):
    if type(ceilings) is not dict:
        raise ValueError('ceilings must be a dict')
    for name, value in ceilings.items():
        _check_name(name)
        if type(value) is not int:
            raise ValueError('ceiling must be an int')
        if not 1 <= value <= _MAX_CEILING:
            raise ValueError('ceiling out of range')


def _check_rows(rows, ceilings):
    if type(rows) is not list:
        raise ValueError('rows must be a list')
    if len(rows) > _MAX_ROWS:
        raise ValueError('too many rows')
    for row in rows:
        if type(row) is not dict:
            raise ValueError('row must be a dict')
        _check_exact_keys(row, ('stage', 'charged'))
        if type(row['charged']) is not bool:
            raise ValueError('charged must be a bool')
        _check_name(row['stage'])
        if row['stage'] not in ceilings:
            raise ValueError('stage not in ceilings')


def _check_checks(checks):
    if type(checks) is not dict:
        raise ValueError('checks must be a dict')
    for name, value in checks.items():
        _check_name(name)
        if value is None:
            continue
        if type(value) is not dict:
            raise ValueError('check must be None or a dict')
        _check_exact_keys(value, ('ready',))
        if type(value['ready']) is not bool:
            raise ValueError('ready must be a bool')


def gather(rows, ceilings, stop_present, job_loaded, checks):
    """Return the status facts; raise ValueError on any bad input."""
    _check_ceilings(ceilings)
    _check_rows(rows, ceilings)
    if type(stop_present) is not bool:
        raise ValueError('stop_present must be a bool')
    if type(job_loaded) is not bool:
        raise ValueError('job_loaded must be a bool')
    _check_checks(checks)

    used = {}
    for row in rows:
        if row['charged']:
            stage = row['stage']
            used[stage] = used.get(stage, 0) + 1

    calls = {}
    for stage, ceiling in ceilings.items():
        calls[stage] = [used.get(stage, 0), ceiling]

    signins = {}
    for role, value in checks.items():
        if value is None:
            signins[role] = 'unknown'
        elif value['ready']:
            signins[role] = 'ready'
        else:
            signins[role] = 'not-ready'

    return {
        'stop': stop_present,
        'job_loaded': job_loaded,
        'calls': calls,
        'signins': signins,
    }
