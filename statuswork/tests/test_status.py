"""Tests for statuswork: summarize, run and the command."""
import copy
import io
import runpy
import sys
import unittest

from statuswork.cli import run
from statuswork.report import summarize

BAD = (2, 'status: bad input\n')

S4R3_JSON = ('{"stop": true, "job_loaded": false, '
             '"calls": {"I5": [8, 8], "I4": [36, 40]}, '
             '"signins": {"assess": "not-ready", "agent": "ready"}}')

S4R3_LINES = [
    'Safety stop: ON',
    'Runner job: not loaded',
    'Calls I4: 36 of 40 used',
    'Calls I5: 8 of 8 used (none left)',
    'Sign-in agent: ready',
    'Sign-in assess: not-ready',
    'Needs you: sign-in not ready for assess; no calls left in I5',
]

OK_JSON = '{"stop": false, "job_loaded": true, "calls": {}, "signins": {}}'
OK_OUT = 'Safety stop: OFF\nRunner job: loaded\nNeeds you: nothing\n'


class SDict(dict):
    pass


class SStr(str):
    pass


class SList(list):
    pass


def facts(**over):
    base = {'stop': False, 'job_loaded': True, 'calls': {}, 'signins': {}}
    base.update(over)
    return base


def example():
    return {
        'stop': True,
        'job_loaded': False,
        'calls': {'I5': [8, 8], 'I4': [36, 40]},
        'signins': {'assess': 'not-ready', 'agent': 'ready'},
    }


def run_command(text):
    old_in, old_out = sys.stdin, sys.stdout
    out = io.StringIO()
    sys.stdin = io.StringIO(text)
    sys.stdout = out
    status = 'no exit'
    try:
        runpy.run_module('statuswork', run_name='__main__')
    except SystemExit as exc:
        status = exc.code
    finally:
        sys.stdin, sys.stdout = old_in, old_out
    return status, out.getvalue()


class SummarizeResultTests(unittest.TestCase):
    def test_example_s4r3_s4r4_whole_list(self):
        result = summarize(example())
        self.assertEqual(len(result), 7)
        self.assertEqual(result, S4R3_LINES)
        self.assertEqual(
            result[-1],
            'Needs you: sign-in not ready for assess; no calls left in I5')

    def test_empty_calls_and_signins_three_lines(self):
        self.assertEqual(
            summarize(facts()),
            ['Safety stop: OFF', 'Runner job: loaded', 'Needs you: nothing'])

    def test_last_line_with_all_three_parts_two_names_each(self):
        f = facts(
            calls={'y': [5, 5], 'x': [6, 5]},
            signins={'b': 'not-ready', 'a': 'not-ready',
                     'd': 'unknown', 'c': 'unknown'})
        self.assertEqual(summarize(f), [
            'Safety stop: OFF',
            'Runner job: loaded',
            'Calls x: 6 of 5 used (none left)',
            'Calls y: 5 of 5 used (none left)',
            'Sign-in a: not-ready',
            'Sign-in b: not-ready',
            'Sign-in c: unknown',
            'Sign-in d: unknown',
            'Needs you: sign-in not ready for a, b; '
            'sign-in not checked for c, d; no calls left in x, y',
        ])

    def test_used_above_ceiling_adds_none_left(self):
        self.assertEqual(summarize(facts(calls={'s': [11, 10]})), [
            'Safety stop: OFF',
            'Runner job: loaded',
            'Calls s: 11 of 10 used (none left)',
            'Needs you: no calls left in s',
        ])

    def test_argument_unchanged_and_new_list_each_call(self):
        f = example()
        before = copy.deepcopy(f)
        first = summarize(f)
        self.assertEqual(f, before)
        second = summarize(f)
        self.assertEqual(first, second)
        self.assertIsNot(first, second)
        self.assertIs(type(first), list)
        for line in first:
            self.assertIs(type(line), str)
            self.assertNotIn('\n', line)


class SummarizeValidationTests(unittest.TestCase):
    def assertRejected(self, value):
        with self.assertRaises(ValueError):
            summarize(value)

    def test_outer_dict_errors(self):
        missing = facts()
        del missing['calls']
        extra = facts()
        extra['more'] = 1
        subclass_key = {SStr('stop'): False, 'job_loaded': True,
                        'calls': {}, 'signins': {}}
        cases = {
            'not a dict': [],
            'dict subclass': SDict(facts()),
            'missing key': missing,
            'extra key': extra,
            'str subclass key': subclass_key,
            'stop as 1': facts(stop=1),
            'job_loaded as 1': facts(job_loaded=1),
        }
        for label, value in cases.items():
            with self.subTest(label):
                self.assertRejected(value)

    def test_calls_errors(self):
        cases = {
            'calls as list': [],
            'pair as tuple': {'a': (1, 2)},
            'pair as list subclass': {'a': SList([1, 2])},
            'three values': {'a': [1, 2, 3]},
            'bool used': {'a': [True, 2]},
            'bool ceiling': {'a': [1, True]},
            'float used': {'a': [1.0, 2]},
            'used -1': {'a': [-1, 2]},
            'used 1000001': {'a': [1000001, 1000000]},
            'ceiling 0': {'a': [0, 0]},
            'ceiling 1000001': {'a': [0, 1000001]},
            'bad pair after good': {'a': [1, 2], 'b': [1, 0]},
        }
        for label, calls in cases.items():
            with self.subTest(label):
                self.assertRejected(facts(calls=calls))

    def test_calls_accepted_bounds(self):
        self.assertEqual(summarize(facts(calls={'a': [0, 5]}))[2],
                         'Calls a: 0 of 5 used')
        self.assertEqual(summarize(facts(calls={'a': [1000000, 1000000]}))[2],
                         'Calls a: 1000000 of 1000000 used (none left)')
        self.assertEqual(summarize(facts(calls={'a': [3, 1]}))[2],
                         'Calls a: 3 of 1 used (none left)')
        self.assertEqual(summarize(facts(calls={'a': [0, 1000000]}))[2],
                         'Calls a: 0 of 1000000 used')

    def test_signins_errors(self):
        cases = {
            'signins as list': [],
            'unknown state': {'a': 'bogus'},
            'state str subclass': {'a': SStr('ready')},
            'bad state after good': {'a': 'ready', 'b': 'bogus'},
        }
        for label, signins in cases.items():
            with self.subTest(label):
                self.assertRejected(facts(signins=signins))

    def test_names_accepted_for_stages_and_roles(self):
        for name in ('a', 'x' * 40, 'AbZ-09-z'):
            with self.subTest(name):
                self.assertEqual(
                    summarize(facts(calls={name: [1, 2]}))[2],
                    'Calls %s: 1 of 2 used' % name)
                self.assertEqual(
                    summarize(facts(signins={name: 'ready'}))[2],
                    'Sign-in %s: ready' % name)

    def test_names_rejected_for_stages_and_roles(self):
        bad = ('', 'x' * 41, 'caf\u00e9', 'a b', 'a_b', 'abc\n')
        for name in bad:
            with self.subTest(name):
                self.assertRejected(facts(calls={name: [1, 2]}))
                self.assertRejected(facts(signins={name: 'ready'}))


class RunTests(unittest.TestCase):
    def test_run_s4r5_examples(self):
        self.assertEqual(run(OK_JSON), (0, OK_OUT))
        self.assertEqual(run('{"stop": 0}'), BAD)
        self.assertEqual(run('not json'), BAD)

    def test_run_s4r3_example_as_json_text(self):
        self.assertEqual(run(S4R3_JSON), (0, ''.join(l + '\n' for l in S4R3_LINES)))

    def test_run_bad_input_cases(self):
        cases = {
            'bytes': OK_JSON.encode('utf-8'),
            'str subclass': SStr(OK_JSON),
            'json list': '[]',
            'missing key': '{"stop": false, "job_loaded": true, "calls": {}}',
            'extra key': ('{"stop": false, "job_loaded": true, "calls": {}, '
                          '"signins": {}, "more": 1}'),
            'bad value in calls': ('{"stop": false, "job_loaded": true, '
                                   '"calls": {"a": [1, 0]}, "signins": {}}'),
            'used as 1.0': ('{"stop": false, "job_loaded": true, '
                            '"calls": {"a": [1.0, 2]}, "signins": {}}'),
            'repeated name last bad': ('{"stop": false, "job_loaded": true, '
                                       '"calls": {}, "signins": {}, "stop": 1}'),
            'deep nesting': '[' * 100000,
        }
        for label, text in cases.items():
            with self.subTest(label):
                self.assertEqual(run(text), BAD)

    def test_run_repeated_name_last_value_good(self):
        text = ('{"stop": 1, "job_loaded": true, "calls": {}, '
                '"signins": {}, "stop": true}')
        self.assertEqual(
            run(text),
            (0, 'Safety stop: ON\nRunner job: loaded\nNeeds you: nothing\n'))


class CommandTests(unittest.TestCase):
    def test_command_good_input_status_0(self):
        expected = run(OK_JSON)
        self.assertEqual(expected, (0, OK_OUT))
        self.assertEqual(run_command(OK_JSON), expected)

    def test_command_not_json_status_2(self):
        expected = run('not json')
        self.assertEqual(expected, BAD)
        self.assertEqual(run_command('not json'), expected)
