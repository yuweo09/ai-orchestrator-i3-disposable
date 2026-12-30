"""Tests for statusfacts.facts, statusfacts.cli and python -m statusfacts."""

import copy
import io
import json
import runpy
import sys
import unittest

from statusfacts.cli import run
from statusfacts.facts import gather

BAD = (2, 'facts: bad input\n')

GOOD_TEXT = '{"rows": [], "ceilings": {}, "stop_present": false, "job_loaded": true, "checks": {}}'
GOOD_OUT = '{"calls": {}, "job_loaded": true, "signins": {}, "stop": false}\n'

EX1_EXPECTED = {
    'stop': True,
    'job_loaded': False,
    'calls': {'I5': [2, 8], 'I4': [0, 40]},
    'signins': {'agent': 'ready', 'assess': 'not-ready', 'critic': 'unknown'},
}


class S(str):
    pass


class L(list):
    pass


def ex1_args():
    return (
        [
            {'stage': 'I5', 'charged': True},
            {'stage': 'I5', 'charged': False},
            {'stage': 'I5', 'charged': True},
        ],
        {'I5': 8, 'I4': 40},
        True,
        False,
        {'agent': {'ready': True}, 'assess': {'ready': False}, 'critic': None},
    )


def ids_of(obj, acc=None):
    if acc is None:
        acc = set()
    if isinstance(obj, (dict, list)):
        acc.add(id(obj))
        children = list(obj.values()) if isinstance(obj, dict) else list(obj)
        for child in children:
            ids_of(child, acc)
    return acc


def result_container_ids(result):
    ids = {id(result), id(result['calls']), id(result['signins'])}
    for pair in result['calls'].values():
        ids.add(id(pair))
    return ids


def text_of(**over):
    d = {
        'rows': [],
        'ceilings': {},
        'stop_present': False,
        'job_loaded': True,
        'checks': {},
    }
    d.update(over)
    return json.dumps(d)


class GatherResults(unittest.TestCase):
    def test_example_one(self):
        self.assertEqual(gather(*ex1_args()), EX1_EXPECTED)

    def test_example_two(self):
        self.assertEqual(
            gather([], {}, False, True, {}),
            {'stop': False, 'job_loaded': True, 'calls': {}, 'signins': {}},
        )

    def test_used_above_ceiling(self):
        rows = [
            {'stage': 'I5', 'charged': True},
            {'stage': 'I5', 'charged': True},
            {'stage': 'I5', 'charged': True},
            {'stage': 'I5', 'charged': False},
        ]
        self.assertEqual(
            gather(rows, {'I5': 2}, False, False, {}),
            {'stop': False, 'job_loaded': False, 'calls': {'I5': [3, 2]}, 'signins': {}},
        )

    def test_mixed_stages(self):
        rows = [
            {'stage': 'A', 'charged': True},
            {'stage': 'B', 'charged': True},
            {'stage': 'A', 'charged': True},
            {'stage': 'B', 'charged': True},
            {'stage': 'A', 'charged': False},
            {'stage': 'B', 'charged': True},
        ]
        result = gather(
            rows,
            {'A': 5, 'B': 4, 'C': 7},
            False,
            True,
            {'agent': {'ready': True}, 'critic': None},
        )
        self.assertEqual(
            result,
            {
                'stop': False,
                'job_loaded': True,
                'calls': {'A': [2, 5], 'B': [3, 4], 'C': [0, 7]},
                'signins': {'agent': 'ready', 'critic': 'unknown'},
            },
        )

    def test_integrity(self):
        for args in (ex1_args(), ([], {}, False, True, {})):
            before = copy.deepcopy(args)
            r1 = gather(*args)
            self.assertEqual(args, before)
            r2 = gather(*args)
            self.assertEqual(args, before)
            arg_ids = ids_of(list(args))
            ids1 = result_container_ids(r1)
            ids2 = result_container_ids(r2)
            self.assertFalse(ids1 & arg_ids)
            self.assertFalse(ids2 & arg_ids)
            self.assertFalse(ids1 & ids2)
            self.assertEqual(r1, r2)


class GatherBadInput(unittest.TestCase):
    def assert_bad(self, *args):
        with self.assertRaises(ValueError):
            gather(*args)

    def test_rows(self):
        good = {'stage': 'I5', 'charged': True}
        cases = {
            'tuple': (good,),
            'list subclass': L([good]),
            'row not dict': ['x'],
            'no charged': [{'stage': 'I5'}],
            'extra key': [{'stage': 'I5', 'charged': True, 'x': 1}],
            'str subclass key': [{S('stage'): 'I5', 'charged': True}],
            'stage not in ceilings': [{'stage': 'I9', 'charged': True}],
            'charged 1': [{'stage': 'I5', 'charged': 1}],
            'bad after good': [good, {'stage': 'I5', 'charged': 1}],
            'too many': [good] * 1000001,
        }
        for label, rows in cases.items():
            with self.subTest(label):
                self.assert_bad(rows, {'I5': 8}, False, False, {})
        result = gather([good] * 1000000, {'I5': 8}, False, False, {})
        self.assertEqual(result['calls'], {'I5': [1000000, 8]})

    def test_other_arguments(self):
        ceilings_cases = {
            'list': [],
            'zero': {'A': 0},
            'too big': {'A': 1000001},
            'bool': {'A': True},
            'float': {'A': 8.0},
            'bad after good': {'A': 1, 'B': 0},
        }
        for label, ceilings in ceilings_cases.items():
            with self.subTest('ceilings ' + label):
                self.assert_bad([], ceilings, False, False, {})
        self.assert_bad([], {}, 1, False, {})
        self.assert_bad([], {}, False, 1, {})
        checks_cases = {
            'list': [],
            'neither none nor dict': {'a': 'x'},
            'empty dict': {'a': {}},
            'extra key': {'a': {'ready': True, 'x': 1}},
            'str subclass key': {'a': {S('ready'): True}},
            'ready 1': {'a': {'ready': 1}},
            'bad after good': {'a': None, 'b': {'ready': 1}},
        }
        for label, checks in checks_cases.items():
            with self.subTest('checks ' + label):
                self.assert_bad([], {}, False, False, checks)
        self.assertEqual(gather([], {'A': 1}, False, False, {})['calls'], {'A': [0, 1]})
        self.assertEqual(
            gather([], {'A': 1000000}, False, False, {})['calls'], {'A': [0, 1000000]}
        )

    def test_names(self):
        good = ['a', 'x' * 40, 'Ab-9z']
        bad = ['', 'x' * 41, '\u00e9', 'a b', 'a_b', 'abc\n']
        for name in good:
            with self.subTest('good ' + repr(name)):
                result = gather(
                    [{'stage': name, 'charged': True}],
                    {name: 1},
                    False,
                    False,
                    {name: None},
                )
                self.assertEqual(result['calls'], {name: [1, 1]})
                self.assertEqual(result['signins'], {name: 'unknown'})
        for name in bad:
            with self.subTest('bad stage ' + repr(name)):
                self.assert_bad([], {name: 1}, False, False, {})
            with self.subTest('bad row stage ' + repr(name)):
                self.assert_bad(
                    [{'stage': name, 'charged': True}], {'ok': 1}, False, False, {}
                )
            with self.subTest('bad role ' + repr(name)):
                self.assert_bad([], {}, False, False, {name: None})


class RunTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(run(GOOD_TEXT), (0, GOOD_OUT))
        self.assertEqual(run('{"rows": []}'), BAD)
        self.assertEqual(run('not json'), BAD)

    def test_output_for_first_gather_example(self):
        rows, ceilings, stop, job, checks = ex1_args()
        text = json.dumps(
            {
                'rows': rows,
                'ceilings': ceilings,
                'stop_present': stop,
                'job_loaded': job,
                'checks': checks,
            }
        )
        self.assertEqual(
            run(text), (0, json.dumps(EX1_EXPECTED, sort_keys=True) + '\n')
        )

    def test_bad_inputs(self):
        rest = '"ceilings": {}, "stop_present": false, "job_loaded": true, "checks": {}}'
        missing = json.dumps(
            {'rows': [], 'ceilings': {}, 'stop_present': False, 'job_loaded': True}
        )
        cases = {
            'bytes': GOOD_TEXT.encode('utf-8'),
            'str subclass': S(GOOD_TEXT),
            'list json': '[]',
            'missing key': missing,
            'extra key': text_of(extra=1),
            'bad row': text_of(
                rows=[{'stage': 'I5', 'charged': 1}], ceilings={'I5': 8}
            ),
            'float ceiling': text_of(ceilings={'I5': 8.0}),
            'repeated name last bad': '{"rows": [], "rows": 5, ' + rest,
            'deep nesting': '[' * 100000,
        }
        for label, text in cases.items():
            with self.subTest(label):
                self.assertEqual(run(text), BAD)

    def test_repeated_name_last_good(self):
        rest = '"ceilings": {}, "stop_present": false, "job_loaded": true, "checks": {}}'
        text = '{"rows": 5, "rows": [], ' + rest
        code, output = run(text)
        self.assertEqual(code, 0)
        self.assertEqual((code, output), run(GOOD_TEXT))
        self.assertEqual((code, output), (0, GOOD_OUT))


class CommandTests(unittest.TestCase):
    def run_command(self, text):
        old_in, old_out = sys.stdin, sys.stdout
        sys.stdin = io.StringIO(text)
        sys.stdout = io.StringIO()
        try:
            with self.assertRaises(SystemExit) as cm:
                runpy.run_module('statusfacts', run_name='__main__')
            written = sys.stdout.getvalue()
        finally:
            sys.stdin = old_in
            sys.stdout = old_out
        return cm.exception.code, written

    def test_command(self):
        for text, want_code in ((GOOD_TEXT, 0), ('not json', 2)):
            with self.subTest(text):
                code, output = run(text)
                self.assertEqual(code, want_code)
                status, written = self.run_command(text)
                self.assertEqual(written, output)
                self.assertEqual(status, code)


if __name__ == '__main__':
    unittest.main()
