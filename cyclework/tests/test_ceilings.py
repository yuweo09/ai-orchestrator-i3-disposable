import copy
import unittest

from cyclework.ceilings import decide

DAY = '2026-03-10'
OTHER = '2026-03-11'


class DecideTests(unittest.TestCase):
    def test_r2_all_below_allowed(self):
        result = decide({'day': 1, 'hour': 2}, {'day': 5, 'hour': 3}, DAY)
        self.assertEqual(result, (True, 'ok'))

    def test_r1_result_is_tuple(self):
        result = decide({'day': 0}, {'day': 5}, DAY)
        self.assertIsInstance(result, tuple)
        self.assertEqual(len(result), 2)

    def test_r2_zero_count_allowed(self):
        self.assertEqual(decide({'day': 0}, {'day': 1}, DAY), (True, 'ok'))

    def test_r2_count_equal_limit_is_reached(self):
        self.assertEqual(decide({'day': 5}, {'day': 5}, DAY), (False, 'day'))

    def test_r2_count_above_limit_is_reached(self):
        self.assertEqual(decide({'day': 9}, {'day': 5}, DAY), (False, 'day'))

    def test_r3_single_reached_ceiling(self):
        result = decide({'day': 1, 'hour': 3}, {'day': 5, 'hour': 3}, DAY)
        self.assertEqual(result, (False, 'hour'))

    def test_r3_smallest_name_wins(self):
        counts = {'day': 9, 'hour': 9, 'minute': 9}
        ceilings = {'minute': 1, 'hour': 1, 'day': 1}
        self.assertEqual(decide(counts, ceilings, DAY), (False, 'day'))

    def test_r3_smallest_name_wins_regardless_of_order(self):
        counts = {'b': 4, 'a': 4, 'c': 4}
        first = decide(counts, {'c': 1, 'b': 1, 'a': 1}, DAY)
        second = decide(counts, {'a': 1, 'b': 1, 'c': 1}, DAY)
        self.assertEqual(first, (False, 'a'))
        self.assertEqual(second, (False, 'a'))

    def test_r3_only_reached_names_compete(self):
        counts = {'a': 0, 'b': 2, 'c': 2}
        ceilings = {'a': 5, 'b': 2, 'c': 2}
        self.assertEqual(decide(counts, ceilings, DAY), (False, 'b'))

    def test_r4_extension_raises_limit_on_its_day(self):
        result = decide({'day': 5}, {'day': 5}, DAY, {DAY: 8})
        self.assertEqual(result, (True, 'ok'))

    def test_r4_extension_not_applied_on_another_day(self):
        result = decide({'day': 5}, {'day': 5}, OTHER, {DAY: 8})
        self.assertEqual(result, (False, 'day'))

    def test_r4_extension_reached_on_its_day(self):
        result = decide({'day': 8}, {'day': 5}, DAY, {DAY: 8})
        self.assertEqual(result, (False, 'day'))

    def test_r4_extension_equal_to_base_accepted(self):
        result = decide({'day': 2}, {'day': 5}, DAY, {DAY: 5})
        self.assertEqual(result, (True, 'ok'))

    def test_r4_extension_below_base_is_error(self):
        with self.assertRaises(ValueError):
            decide({'day': 0}, {'day': 5}, DAY, {DAY: 4})

    def test_r4_extension_below_base_error_on_other_day(self):
        with self.assertRaises(ValueError):
            decide({'day': 0}, {'day': 5}, OTHER, {DAY: 4})

    def test_r4_extension_without_day_ceiling_is_error(self):
        with self.assertRaises(ValueError):
            decide({'hour': 0}, {'hour': 5}, DAY, {DAY: 9})

    def test_r4_empty_extensions_without_day_ceiling_ok(self):
        self.assertEqual(decide({'hour': 0}, {'hour': 5}, DAY, {}), (True, 'ok'))

    def test_r4_extension_does_not_change_other_ceilings(self):
        result = decide({'day': 0, 'hour': 3}, {'day': 5, 'hour': 3}, DAY, {DAY: 50})
        self.assertEqual(result, (False, 'hour'))

    def test_r4_extension_on_leap_day(self):
        result = decide({'day': 5}, {'day': 5}, '2028-02-29', {'2028-02-29': 6})
        self.assertEqual(result, (True, 'ok'))

    def test_r5_empty_ceilings(self):
        with self.assertRaises(ValueError):
            decide({'day': 0}, {}, DAY)

    def test_r5_ceiling_missing_from_counts(self):
        with self.assertRaises(ValueError):
            decide({'hour': 0}, {'day': 5}, DAY)

    def test_r5_bool_limit(self):
        with self.assertRaises(ValueError):
            decide({'day': 0}, {'day': True}, DAY)

    def test_r5_non_int_limits(self):
        for bad in (2.0, '3', None):
            with self.subTest(limit=bad):
                with self.assertRaises(ValueError):
                    decide({'day': 0}, {'day': bad}, DAY)

    def test_r5_limit_below_one(self):
        for bad in (0, -1):
            with self.subTest(limit=bad):
                with self.assertRaises(ValueError):
                    decide({'day': 0}, {'day': bad}, DAY)

    def test_r5_bool_count(self):
        with self.assertRaises(ValueError):
            decide({'day': False}, {'day': 5}, DAY)

    def test_r5_non_int_counts(self):
        for bad in (1.0, '1', None):
            with self.subTest(count=bad):
                with self.assertRaises(ValueError):
                    decide({'day': bad}, {'day': 5}, DAY)

    def test_r5_negative_count(self):
        with self.assertRaises(ValueError):
            decide({'day': -1}, {'day': 5}, DAY)

    def test_r5_impossible_day(self):
        for bad in ('2026-02-30', '2026-13-01', '2027-02-29', '0000-01-01'):
            with self.subTest(day=bad):
                with self.assertRaises(ValueError):
                    decide({'day': 0}, {'day': 5}, bad)

    def test_r5_malformed_day(self):
        for bad in ('2026-3-10', '20260310', '2026/03/10', '', ' 2026-03-10', '2026-03-10 '):
            with self.subTest(day=bad):
                with self.assertRaises(ValueError):
                    decide({'day': 0}, {'day': 5}, bad)

    def test_r5_non_string_day(self):
        for bad in (None, 20260310, 5.5):
            with self.subTest(day=bad):
                with self.assertRaises(ValueError):
                    decide({'day': 0}, {'day': 5}, bad)

    def test_r5_bad_extension_key(self):
        for bad in ('2026-02-30', '2026-3-10', 'tomorrow', 20260310):
            with self.subTest(key=bad):
                with self.assertRaises(ValueError):
                    decide({'day': 0}, {'day': 5}, DAY, {bad: 9})

    def test_r5_bool_extension_value(self):
        with self.assertRaises(ValueError):
            decide({'day': 0}, {'day': 1}, DAY, {DAY: True})

    def test_r5_non_int_extension_values(self):
        for bad in (9.0, '9', None):
            with self.subTest(value=bad):
                with self.assertRaises(ValueError):
                    decide({'day': 0}, {'day': 5}, DAY, {DAY: bad})

    def test_r5_error_even_when_ceiling_reached(self):
        with self.assertRaises(ValueError):
            decide({'day': 9}, {'day': 5}, DAY, {DAY: 2})

    def test_r5_extra_count_names_ignored(self):
        result = decide({'day': 1, 'other': 999}, {'day': 5}, DAY)
        self.assertEqual(result, (True, 'ok'))

    def test_r5_extra_count_names_not_validated(self):
        result = decide({'day': 1, 'other': -4, 'junk': 'x'}, {'day': 5}, DAY)
        self.assertEqual(result, (True, 'ok'))

    def test_r1_arguments_unchanged(self):
        counts = {'day': 5, 'hour': 1, 'extra': 7}
        ceilings = {'day': 5, 'hour': 3}
        extensions = {DAY: 8, OTHER: 9}
        counts_before = copy.deepcopy(counts)
        ceilings_before = copy.deepcopy(ceilings)
        extensions_before = copy.deepcopy(extensions)
        result = decide(counts, ceilings, DAY, extensions)
        self.assertEqual(result, (True, 'ok'))
        self.assertEqual(counts, counts_before)
        self.assertEqual(ceilings, ceilings_before)
        self.assertEqual(extensions, extensions_before)

    def test_r1_extensions_default_is_none(self):
        self.assertEqual(decide({'day': 5}, {'day': 5}, DAY, None), (False, 'day'))
        self.assertEqual(decide({'day': 5}, {'day': 5}, DAY), (False, 'day'))

    def test_r1_repeated_calls_give_same_result(self):
        args = ({'day': 5}, {'day': 5}, DAY, {DAY: 6})
        self.assertEqual(decide(*args), decide(*args))


if __name__ == '__main__':
    unittest.main()
