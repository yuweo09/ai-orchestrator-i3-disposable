import datetime
import re

_DATE_RE = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}')


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _check_date(value, what):
    if not isinstance(value, str) or _DATE_RE.fullmatch(value) is None:
        raise ValueError(what + ' must be a date written as YYYY-MM-DD')
    try:
        datetime.date(int(value[0:4]), int(value[5:7]), int(value[8:10]))
    except ValueError:
        raise ValueError(what + ' is not a real calendar date') from None


def decide(counts, ceilings, day, extensions=None):
    '''Return (allowed, reason) for a new call. Pure; never mutates arguments.'''
    if not ceilings:
        raise ValueError('ceilings must not be empty')

    for name, limit in ceilings.items():
        if not isinstance(name, str):
            raise ValueError('ceiling names must be strings')
        if not _is_int(limit):
            raise ValueError('limit must be an int')
        if limit < 1:
            raise ValueError('limit must be at least 1')

    for name in ceilings:
        if name not in counts:
            raise ValueError('no count for ceiling ' + name)
        count = counts[name]
        if not _is_int(count):
            raise ValueError('count must be an int')
        if count < 0:
            raise ValueError('count must not be negative')

    _check_date(day, 'day')

    if extensions is None:
        extensions = {}
    for key, value in extensions.items():
        _check_date(key, 'extension key')
        if not _is_int(value):
            raise ValueError('extension must be an int')
    if len(extensions) > 0:
        if 'day' not in ceilings:
            raise ValueError('extensions need a day ceiling')
        for value in extensions.values():
            if value < ceilings['day']:
                raise ValueError('extension must not be below the day limit')

    reached = []
    for name in ceilings:
        limit = ceilings[name]
        if name == 'day' and day in extensions:
            limit = extensions[day]
        if counts[name] >= limit:
            reached.append(name)

    if not reached:
        return (True, 'ok')
    return (False, min(reached))
