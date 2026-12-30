"""Pure command logic: run(text) returns (code, output)."""
import json

from statuswork.report import summarize

_BAD = (2, 'status: bad input\n')


def run(text):
    if type(text) is not str:
        return _BAD
    try:
        value = json.loads(text)
    except (ValueError, RecursionError):
        return _BAD
    try:
        lines = summarize(value)
    except ValueError:
        return _BAD
    return (0, ''.join(line + '\n' for line in lines))
